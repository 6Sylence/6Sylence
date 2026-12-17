"""Tests de la capa de IA (sin red: base de datos en memoria y proveedor heurístico/falso).

Ejecutar:  pip install mongomock-motor pytest httpx && pytest tests/test_ai_agents.py
"""
import asyncio
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

os.environ.setdefault("MONGO_URL", "mongodb://localhost:27017")
os.environ.setdefault("DB_NAME", "test_ai_marketplace")
os.environ["AI_PROVIDER"] = "heuristic"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from fastapi.testclient import TestClient  # noqa: E402
from mongomock_motor import AsyncMongoMockClient  # noqa: E402

import server  # noqa: E402
import ai_agents  # noqa: E402


@pytest.fixture()
def api():
    mock_db = AsyncMongoMockClient()["test"]
    server.db = mock_db
    server.ai.db = mock_db
    server.ai.provider = "heuristic"
    loop = asyncio.new_event_loop()
    now = datetime.now(timezone.utc)

    async def setup():
        for cat in server.DEFAULT_CATEGORIES:
            await mock_db.categories.insert_one(cat.copy())
        for uid, role in (("u_seller", "seller"), ("u_buyer", "buyer")):
            await mock_db.users.insert_one({"user_id": uid, "email": f"{uid}@x.com", "name": uid,
                                            "role": role, "created_at": now})
            await mock_db.user_sessions.insert_one({"session_id": uid, "user_id": uid, "session_token": f"tok_{uid}",
                                                    "expires_at": now + timedelta(days=1), "created_at": now})
        for i, price in enumerate([20, 25, 30, 35, 40]):
            await mock_db.products.insert_one({
                "product_id": f"p{i}", "seller_id": "u_other", "seller_name": "Otro", "title": f"Zapatillas running {i}",
                "description": "Zapatillas ligeras para correr", "price": float(price), "category_id": "cat_deportes",
                "category_name": "Deportes", "images": [], "stock": 10, "rating": 4.0, "review_count": 3})
    loop.run_until_complete(setup())
    loop.close()
    return TestClient(server.app)


SELLER = {"Authorization": "Bearer tok_u_seller"}
BUYER = {"Authorization": "Bearer tok_u_buyer"}


def test_status(api):
    assert api.get("/api/ai/status").json()["provider"] == "heuristic"


def test_prohibited_listing_is_rejected_and_hidden(api):
    r = api.post("/api/products", headers=SELLER, json={
        "title": "Pistola réplica", "description": "Réplica exacta de pistola, muy realista", "price": 50,
        "category_id": "cat_deportes", "stock": 1})
    assert r.status_code == 200
    body = r.json()
    assert body["moderation_status"] == "rejected"
    public_ids = [p["product_id"] for p in api.get("/api/products").json()["products"]]
    assert body["product_id"] not in public_ids
    assert api.get(f"/api/products/{body['product_id']}").status_code == 404


def test_clean_listing_is_published(api):
    r = api.post("/api/products", headers=SELLER, json={
        "title": "Zapatillas trail", "description": "Zapatillas de trail talla 42, usadas dos veces", "price": 45,
        "category_id": "cat_deportes", "stock": 1, "ai_generated": True})
    body = r.json()
    assert body["moderation_status"] == "approved" and body["ai_generated"] is True
    assert api.get(f"/api/products/{body['product_id']}").status_code == 200


def test_generate_listing_requires_seller(api):
    assert api.post("/api/ai/listing/generate", headers=BUYER, json={"brief": "algo"}).status_code == 403
    r = api.post("/api/ai/listing/generate", headers=SELLER,
                 json={"brief": "Zapatillas de running Asics talla 43 en buen estado por 35 €"})
    d = r.json()
    assert d["suggested_price"] == 35.0 and d["condition"] == "buen_estado" and d["ai_generated"]
    assert d["moderation_preview"]["decision"] in ("approved", "needs_review")


def test_pricing_uses_comparables(api):
    pid = api.post("/api/products", headers=SELLER, json={
        "title": "Zapatillas running X", "description": "Zapatillas para correr, nuevas", "price": 99,
        "category_id": "cat_deportes", "stock": 3}).json()["product_id"]
    rec = api.post(f"/api/ai/pricing/{pid}", headers=SELLER).json()
    assert rec["min_price"] <= rec["recommended_price"] <= rec["max_price"]
    assert rec["recommended_price"] == 30.0  # mediana de los comparables


def test_shopping_assistant_finds_products(api):
    r = api.post("/api/ai/assistant/chat", json={"message": "busco zapatillas running"}).json()
    assert r["products"] and r["conversation_id"].startswith("conv_")


def test_support_escalates_to_human(api):
    assert api.post("/api/ai/support/chat", json={"message": "hola"}).status_code == 401
    r = api.post("/api/ai/support/chat", headers=BUYER,
                 json={"message": "Quiero poner una reclamación, hablar con una persona"}).json()
    assert r["actions"][0]["tool"] == "escalate_to_human"
    decisions = api.get("/api/ai/decisions", headers=BUYER).json()
    assert any(d["agent"] == "support" for d in decisions)


# ---------- Bucle de herramientas con un cliente Claude simulado ----------

class _Block(SimpleNamespace):
    def model_dump(self, **_):
        return {k: v for k, v in vars(self).items()}


class FakeMessages:
    def __init__(self):
        self.calls = []

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        if len(self.calls) == 1:
            return SimpleNamespace(stop_reason="tool_use", content=[
                _Block(type="tool_use", id="tu_1", name="search_products",
                       input={"query": "zapatillas", "max_price": 30, "category_id": None})])
        return SimpleNamespace(stop_reason="end_turn", content=[_Block(type="text", text="Te recomiendo Zapatillas running 0.")])


def test_tool_loop_with_fake_claude(api):
    fake = FakeMessages()
    server.ai.provider = "anthropic"
    server.ai._client = SimpleNamespace(beta=SimpleNamespace(messages=fake))
    try:
        r = api.post("/api/ai/assistant/chat", json={"message": "zapatillas baratas"}).json()
    finally:
        server.ai.provider = "heuristic"
    assert r["reply"].startswith("Te recomiendo")
    assert "p0" in r["products"]
    second = fake.calls[1]["messages"]
    assert second[2]["role"] == "user" and second[2]["content"][0]["type"] == "tool_result"
    assert fake.calls[0]["fallbacks"] == "default"
    assert all(t["strict"] for t in fake.calls[0]["tools"])


def test_heuristic_moderation_unit():
    assert ai_agents.heuristic_moderation("Crema milagro", "Cura todo en una semana garantizado", 10).decision == "needs_review"
    assert ai_agents.heuristic_moderation("Libro", "Novela de bolsillo en buen estado", 5).decision == "approved"
