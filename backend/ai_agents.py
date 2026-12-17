"""
IA Marketplace — capa de agentes de IA.

Cinco agentes gestionan el marketplace de punta a punta:

  1. ListingAgent     → convierte una descripción libre (y opcionalmente una foto)
                        en una ficha de producto completa.
  2. ModerationAgent  → revisa cada ficha antes de publicarla (productos prohibidos,
                        afirmaciones engañosas, datos obligatorios).
  3. PricingAgent     → recomienda precio a partir de los comparables del catálogo.
  4. ShoppingAgent    → asistente conversacional que busca, compara y añade al carrito.
  5. SupportAgent     → atención postventa: pedidos, devoluciones, escalado a humano.

Cada decisión queda registrada en la colección `ai_decisions` (trazabilidad para
el AI Act / DSA y para auditar al propio sistema).

Proveedores:
  * "anthropic"  → Claude vía SDK oficial (`anthropic`). Se activa si hay
                   ANTHROPIC_API_KEY / ANTHROPIC_AUTH_TOKEN o AI_PROVIDER=anthropic.
  * "heuristic"  → reglas deterministas sin red. Permite desarrollar y testear sin
                   credenciales y sirve de degradación si la API falla.
"""
from __future__ import annotations

import json
import logging
import os
import re
import statistics
import uuid
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Dict, List, Literal, Optional

from pydantic import BaseModel, Field

logger = logging.getLogger("ai_agents")

AI_MODEL = os.environ.get("AI_MODEL", "claude-opus-5-5")
MAX_TOOL_ITERATIONS = 8
FALLBACK_BETA = "server-side-fallback-2026-07-01"


def _detect_provider() -> str:
    explicit = os.environ.get("AI_PROVIDER", "").strip().lower()
    if explicit in ("anthropic", "heuristic"):
        return explicit
    if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"):
        return "anthropic"
    return "heuristic"


# ==================== SCHEMAS (salida estructurada) ====================

class ListingDraft(BaseModel):
    title: str = Field(description="Título comercial, máx. 80 caracteres, sin mayúsculas abusivas")
    description: str = Field(description="Descripción de 60-150 palabras, honesta, sin afirmaciones no verificables")
    category_id: str = Field(description="Uno de los category_id proporcionados")
    suggested_price: float = Field(description="Precio sugerido en EUR")
    tags: List[str] = Field(description="3-8 etiquetas de búsqueda en minúsculas")
    attributes: Dict[str, str] = Field(description="Atributos clave: marca, estado, material, talla, etc.")
    condition: Literal["nuevo", "como_nuevo", "buen_estado", "usado", "para_piezas"]
    missing_info: List[str] = Field(description="Datos que el vendedor debería aportar")


class ModerationVerdict(BaseModel):
    decision: Literal["approved", "needs_review", "rejected"]
    risk_score: float = Field(description="0 (sin riesgo) a 1 (riesgo máximo)")
    reasons: List[str]
    policy_tags: List[str] = Field(description="p.ej. prohibited_item, misleading_claim, counterfeit_risk, missing_data")


class PriceRecommendation(BaseModel):
    recommended_price: float
    min_price: float
    max_price: float
    confidence: Literal["low", "medium", "high"]
    rationale: str


# ==================== HEURÍSTICAS (modo sin red) ====================

PROHIBITED_TERMS = {
    "arma", "pistola", "munición", "municion", "droga", "cocaína", "cocaina", "marihuana",
    "medicamento con receta", "réplica", "replica", "falsificación", "falsificacion",
    "imitación", "imitacion", "explosivo", "tabaco", "vaper", "animal vivo",
}
MISLEADING_TERMS = {"cura", "milagro", "100% garantizado", "sin efectos secundarios", "hazte rico"}


def _slug_words(text: str) -> List[str]:
    return [w for w in re.findall(r"[a-záéíóúñü0-9]+", text.lower()) if len(w) > 2]


def heuristic_listing(brief: str, categories: List[dict], comparables: List[dict]) -> ListingDraft:
    words = _slug_words(brief)
    best_cat, best_score = categories[0] if categories else {"category_id": "", "name": ""}, -1
    for cat in categories:
        score = sum(1 for w in _slug_words(cat.get("name", "")) if w in words)
        if score > best_score:
            best_cat, best_score = cat, score
    price_match = re.search(r"(\d+(?:[.,]\d{1,2})?)\s*(?:€|eur|euros)", brief.lower())
    if price_match:
        price = float(price_match.group(1).replace(",", "."))
    else:
        prices = [p["price"] for p in comparables if p.get("category_id") == best_cat.get("category_id")]
        price = round(statistics.median(prices), 2) if prices else 19.99
    title = brief.strip().split(".")[0][:80].strip().capitalize() or "Producto"
    lower = brief.lower()
    condition = "nuevo"
    for key, val in (("para piezas", "para_piezas"), ("como nuevo", "como_nuevo"),
                     ("buen estado", "buen_estado"), ("usado", "usado"), ("segunda mano", "usado")):
        if key in lower:
            condition = val
            break
    missing = []
    if len(words) < 8:
        missing.append("Describe estado, medidas o especificaciones")
    if not price_match:
        missing.append("Indica tu precio deseado")
    return ListingDraft(
        title=title,
        description=brief.strip(),
        category_id=best_cat.get("category_id", ""),
        suggested_price=price,
        tags=list(dict.fromkeys(words))[:6],
        attributes={},
        condition=condition,
        missing_info=missing,
    )


def heuristic_moderation(title: str, description: str, price: float) -> ModerationVerdict:
    text = f"{title} {description}".lower()
    reasons, tags = [], []
    if any(t in text for t in PROHIBITED_TERMS):
        reasons.append("Contiene términos asociados a productos prohibidos o falsificaciones")
        tags.append("prohibited_item")
    if any(t in text for t in MISLEADING_TERMS):
        reasons.append("Incluye afirmaciones potencialmente engañosas")
        tags.append("misleading_claim")
    if price <= 0:
        reasons.append("Precio no válido")
        tags.append("missing_data")
    if len(description.strip()) < 20:
        reasons.append("Descripción demasiado corta")
        tags.append("missing_data")
    if "prohibited_item" in tags:
        return ModerationVerdict(decision="rejected", risk_score=0.9, reasons=reasons, policy_tags=tags)
    if tags:
        return ModerationVerdict(decision="needs_review", risk_score=0.5, reasons=reasons, policy_tags=tags)
    return ModerationVerdict(decision="approved", risk_score=0.05, reasons=["Sin incidencias"], policy_tags=[])


def heuristic_pricing(product: dict, comparables: List[dict]) -> PriceRecommendation:
    prices = sorted(p["price"] for p in comparables if p.get("price", 0) > 0)
    current = float(product.get("price", 0) or 0)
    if len(prices) < 3:
        base = current or (statistics.median(prices) if prices else 19.99)
        return PriceRecommendation(
            recommended_price=round(base, 2), min_price=round(base * 0.85, 2), max_price=round(base * 1.15, 2),
            confidence="low", rationale="Pocos comparables en la categoría; se mantiene el precio actual ±15%.")
    q1, med, q3 = statistics.quantiles(prices, n=4)
    rating = float(product.get("rating", 0) or 0)
    target = med * (1.05 if rating >= 4.5 else 0.97 if 0 < rating < 3.5 else 1.0)
    return PriceRecommendation(
        recommended_price=round(target, 2), min_price=round(q1, 2), max_price=round(q3, 2),
        confidence="medium" if len(prices) < 10 else "high",
        rationale=f"Mediana de {len(prices)} comparables: {med:.2f} €; rango intercuartílico {q1:.2f}–{q3:.2f} €.")


# ==================== MOTOR ====================

ToolHandler = Callable[[Dict[str, Any]], Awaitable[Any]]


class AIEngine:
    """Punto único de acceso a los agentes. Se instancia una vez por proceso."""

    def __init__(self, db):
        self.db = db
        self.provider = _detect_provider()
        self.model = AI_MODEL
        self._client = None
        if self.provider == "anthropic":
            try:
                import anthropic  # noqa: WPS433
                self._client = anthropic.AsyncAnthropic()
            except Exception as exc:  # SDK ausente o sin credenciales
                logger.warning("Anthropic no disponible (%s); se usa modo heurístico", exc)
                self.provider = "heuristic"

    # ---------- utilidades ----------

    async def log_decision(self, agent: str, subject_id: str, actor_id: Optional[str],
                           input_summary: str, output: dict) -> str:
        decision_id = f"aid_{uuid.uuid4().hex[:12]}"
        await self.db.ai_decisions.insert_one({
            "decision_id": decision_id,
            "agent": agent,
            "subject_id": subject_id,
            "actor_id": actor_id,
            "provider": self.provider,
            "model": self.model if self.provider == "anthropic" else "heuristic-v1",
            "input_summary": input_summary[:500],
            "output": output,
            "created_at": datetime.now(timezone.utc),
        })
        return decision_id

    async def _structured(self, system: str, user_content: Any, schema: type[BaseModel],
                          effort: str = "medium") -> Optional[BaseModel]:
        """Llamada única con salida estructurada validada por Pydantic. None si falla."""
        import anthropic
        try:
            response = await self._client.beta.messages.parse(
                model=self.model,
                max_tokens=16000,
                system=system,
                messages=[{"role": "user", "content": user_content}],
                output_format=schema,
                output_config={"effort": effort},
                betas=[FALLBACK_BETA],
                fallbacks="default",
            )
        except anthropic.APIConnectionError as exc:
            logger.error("Sin conexión con la API de IA: %s", exc)
            return None
        except anthropic.RateLimitError:
            logger.error("Límite de peticiones de IA alcanzado")
            return None
        except anthropic.APIStatusError as exc:
            logger.error("Error de la API de IA (%s): %s", exc.status_code, exc.message)
            return None
        if response.stop_reason == "refusal":
            logger.warning("La IA rechazó la petición: %s", response.stop_details)
            return None
        return response.parsed_output

    # ---------- 1. Fichas de producto ----------

    async def generate_listing(self, brief: str, seller_id: str, image_b64: Optional[str] = None,
                               image_media_type: str = "image/jpeg") -> dict:
        categories = await self.db.categories.find({}, {"_id": 0, "category_id": 1, "name": 1}).to_list(100)
        comparables = await self.db.products.find(
            {}, {"_id": 0, "title": 1, "price": 1, "category_id": 1}).limit(200).to_list(200)
        draft: Optional[ListingDraft] = None
        if self.provider == "anthropic":
            content: List[dict] = []
            if image_b64:
                content.append({"type": "image", "source": {
                    "type": "base64", "media_type": image_media_type,
                    "data": image_b64.split(",", 1)[-1]}})
            content.append({"type": "text", "text": (
                f"<categorias>{json.dumps(categories, ensure_ascii=False)}</categorias>\n"
                f"<comparables>{json.dumps(comparables[:60], ensure_ascii=False)}</comparables>\n"
                f"<descripcion_vendedor>{brief}</descripcion_vendedor>")})
            draft = await self._structured(
                system=("Eres el agente de catálogo de IA Marketplace, un marketplace europeo gestionado "
                        "por IA. Redactas fichas de producto en español, claras y veraces. Nunca inventes "
                        "especificaciones, garantías ni certificaciones que el vendedor no haya indicado: "
                        "si faltan, añádelas a missing_info. Elige category_id solo entre los dados. "
                        "Sugiere un precio coherente con los comparables y el estado del artículo."),
                user_content=content, schema=ListingDraft, effort="medium")
            if draft and draft.category_id not in {c["category_id"] for c in categories}:
                draft.category_id = categories[0]["category_id"] if categories else ""
        if draft is None:
            draft = heuristic_listing(brief, categories, comparables)
        result = draft.model_dump()
        result["ai_generated"] = True
        result["decision_id"] = await self.log_decision("listing", "draft", seller_id, brief, result)
        return result

    # ---------- 2. Moderación ----------

    async def moderate_listing(self, product: dict, actor_id: Optional[str] = None) -> dict:
        verdict: Optional[ModerationVerdict] = None
        if self.provider == "anthropic":
            verdict = await self._structured(
                system=("Eres el agente de moderación de IA Marketplace (UE). Evalúa la ficha según: "
                        "productos ilegales o prohibidos en la UE (armas, drogas, medicamentos con receta, "
                        "falsificaciones, animales vivos, tabaco), afirmaciones engañosas o de salud no "
                        "verificables, precio irreal, datos obligatorios ausentes. 'rejected' solo ante "
                        "infracción clara; ante la duda usa 'needs_review' para que lo revise una persona."),
                user_content=json.dumps({k: product.get(k) for k in (
                    "title", "description", "price", "category_name", "condition", "attributes")},
                    ensure_ascii=False, default=str),
                schema=ModerationVerdict, effort="low")
        if verdict is None:
            verdict = heuristic_moderation(product.get("title", ""), product.get("description", ""),
                                           float(product.get("price", 0) or 0))
        result = verdict.model_dump()
        result["decision_id"] = await self.log_decision(
            "moderation", product.get("product_id", "draft"), actor_id, product.get("title", ""), result)
        return result

    # ---------- 3. Precios ----------

    async def recommend_price(self, product: dict, actor_id: Optional[str] = None) -> dict:
        comparables = await self.db.products.find(
            {"category_id": product.get("category_id"), "product_id": {"$ne": product.get("product_id")}},
            {"_id": 0, "title": 1, "price": 1, "rating": 1, "review_count": 1, "stock": 1},
        ).limit(100).to_list(100)
        rec: Optional[PriceRecommendation] = None
        if self.provider == "anthropic" and len(comparables) >= 3:
            rec = await self._structured(
                system=("Eres el agente de precios de IA Marketplace. Recomienda un precio en EUR que "
                        "maximice la probabilidad de venta sin destruir margen, basándote solo en los "
                        "comparables dados, la valoración y el stock. Explica el razonamiento en 1-2 frases."),
                user_content=json.dumps({"producto": {k: product.get(k) for k in (
                    "title", "price", "rating", "review_count", "stock")}, "comparables": comparables},
                    ensure_ascii=False, default=str),
                schema=PriceRecommendation, effort="low")
            if rec and not (rec.min_price <= rec.recommended_price <= rec.max_price):
                rec = None  # salida incoherente → heurística
        if rec is None:
            rec = heuristic_pricing(product, comparables)
        result = rec.model_dump()
        result["current_price"] = product.get("price")
        result["decision_id"] = await self.log_decision(
            "pricing", product.get("product_id", ""), actor_id, product.get("title", ""), result)
        return result

    # ---------- 4 y 5. Agentes conversacionales con herramientas ----------

    async def chat(self, agent: Literal["shopping", "support"], user_id: Optional[str],
                   message: str, conversation_id: Optional[str],
                   tools: List[dict], handlers: Dict[str, ToolHandler]) -> dict:
        conv = None
        if conversation_id:
            conv = await self.db.ai_conversations.find_one(
                {"conversation_id": conversation_id, "user_id": user_id, "agent": agent}, {"_id": 0})
        if conv is None:
            conv = {"conversation_id": f"conv_{uuid.uuid4().hex[:12]}", "agent": agent,
                    "user_id": user_id, "messages": [], "created_at": datetime.now(timezone.utc)}
        history: List[dict] = conv["messages"]
        history.append({"role": "user", "content": message})
        touched_products: List[str] = []
        actions: List[dict] = []

        if self.provider == "anthropic":
            reply = await self._tool_loop(SYSTEM_PROMPTS[agent], history, tools, handlers,
                                          touched_products, actions)
        else:
            reply = await self._heuristic_chat(agent, message, handlers, touched_products, actions)
            history.append({"role": "assistant", "content": reply})

        await self.db.ai_conversations.update_one(
            {"conversation_id": conv["conversation_id"]},
            {"$set": {**conv, "messages": history, "updated_at": datetime.now(timezone.utc)}},
            upsert=True)
        if actions:
            await self.log_decision(agent, conv["conversation_id"], user_id, message, {"actions": actions})
        return {"conversation_id": conv["conversation_id"], "reply": reply,
                "products": list(dict.fromkeys(touched_products)), "actions": actions,
                "provider": self.provider}

    async def _tool_loop(self, system: str, history: List[dict], tools: List[dict],
                         handlers: Dict[str, ToolHandler], touched: List[str], actions: List[dict]) -> str:
        import anthropic
        turn_start = len(history) - 1  # índice del mensaje de usuario de este turno
        for _ in range(MAX_TOOL_ITERATIONS):
            try:
                response = await self._client.beta.messages.create(
                    model=self.model,
                    max_tokens=16000,
                    system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
                    tools=tools,
                    messages=history,
                    output_config={"effort": "low"},
                    betas=[FALLBACK_BETA],
                    fallbacks="default",
                )
            except anthropic.APIStatusError as exc:
                logger.error("Error de la API de IA (%s): %s", exc.status_code, exc.message)
                del history[turn_start:]  # no guardar un turno a medias
                return "Ahora mismo no puedo responder. Inténtalo de nuevo en unos minutos."
            except anthropic.APIConnectionError:
                del history[turn_start:]
                return "Ahora mismo no puedo responder. Inténtalo de nuevo en unos minutos."

            # Se guarda el contenido completo (incluidos bloques de razonamiento) sin modificar.
            history.append({"role": "assistant",
                            "content": [b.model_dump(mode="json", exclude_none=True) for b in response.content]})

            if response.stop_reason == "refusal":
                return "No puedo ayudarte con esa petición. Si necesitas algo más, dímelo."
            if response.stop_reason != "tool_use":
                return "\n".join(b.text for b in response.content if b.type == "text").strip()

            results = []
            for block in response.content:
                if block.type != "tool_use":
                    continue
                handler = handlers.get(block.name)
                try:
                    if handler is None:
                        raise ValueError(f"Herramienta desconocida: {block.name}")
                    output = await handler(dict(block.input))
                    _collect_products(output, touched)
                    if block.name in MUTATING_TOOLS:
                        actions.append({"tool": block.name, "input": dict(block.input)})
                    results.append({"type": "tool_result", "tool_use_id": block.id,
                                    "content": json.dumps(output, ensure_ascii=False, default=str)})
                except Exception as exc:  # el error vuelve al modelo para que se recupere
                    results.append({"type": "tool_result", "tool_use_id": block.id,
                                    "content": f"Error: {exc}", "is_error": True})
            history.append({"role": "user", "content": results})
        return "He necesitado demasiados pasos para resolverlo. ¿Puedes concretar un poco más?"

    async def _heuristic_chat(self, agent: str, message: str, handlers: Dict[str, ToolHandler],
                              touched: List[str], actions: List[dict]) -> str:
        if agent == "support":
            if any(w in message.lower() for w in ("humano", "persona", "reclamación", "reclamacion", "queja")):
                ticket = await handlers["escalate_to_human"]({"reason": message, "order_id": ""})
                actions.append({"tool": "escalate_to_human", "input": {"reason": message}})
                return f"He abierto la incidencia {ticket['ticket_id']}. Una persona del equipo te contestará en menos de 24 h."
            if "get_my_orders" in handlers:
                orders = await handlers["get_my_orders"]({})
                if orders:
                    lines = [f"• {o['order_id']}: {o['status']} ({o['total']:.2f} €)" for o in orders[:5]]
                    return "Estos son tus últimos pedidos:\n" + "\n".join(lines)
                return "No encuentro pedidos en tu cuenta. ¿Con qué más puedo ayudarte?"
            return "Inicia sesión para que pueda consultar tus pedidos."
        query = " ".join(_slug_words(message)[:4])
        found = await handlers["search_products"]({"query": query, "max_price": None, "category_id": None})
        _collect_products(found, touched)
        if not found:
            return "No he encontrado productos que encajen. Prueba con otras palabras."
        lines = [f"• {p['title']} — {p['price']:.2f} € (⭐ {p.get('rating', 0)})" for p in found[:5]]
        return "Te recomiendo estas opciones:\n" + "\n".join(lines)


def _collect_products(output: Any, touched: List[str]) -> None:
    items = output if isinstance(output, list) else [output]
    for item in items:
        if isinstance(item, dict) and item.get("product_id"):
            touched.append(item["product_id"])


MUTATING_TOOLS = {"add_to_cart", "escalate_to_human"}

SYSTEM_PROMPTS = {
    "shopping": (
        "Eres el asistente de compras de IA Marketplace, un marketplace europeo gestionado por IA. "
        "Ayudas a encontrar, comparar y comprar productos del catálogo. Usa search_products y "
        "get_product para basar cada recomendación en datos reales del catálogo: nunca inventes "
        "productos, precios, stock ni características. Recomienda como máximo 3-5 opciones con su "
        "precio y el motivo. Solo usa add_to_cart cuando el usuario lo pida expresamente e indica "
        "qué has añadido. El pago siempre lo confirma el usuario en el checkout. Responde en el "
        "idioma del usuario, de forma breve y sin markdown pesado. Eres una IA y lo dices si te preguntan."
    ),
    "support": (
        "Eres el agente de atención al cliente de IA Marketplace. Resuelves dudas de pedidos, envíos "
        "y devoluciones. Consulta siempre los datos con get_my_orders / get_order antes de responder "
        "sobre un pedido. Política: derecho de desistimiento de 14 días naturales desde la entrega "
        "(UE); el reembolso se emite en un máximo de 14 días tras recibir la devolución. No prometas "
        "reembolsos, compensaciones ni excepciones: si el cliente lo pide, está enfadado, pide hablar "
        "con una persona o el caso no encaja en la política, usa escalate_to_human. Responde en el "
        "idioma del usuario, con empatía y brevedad. Eres una IA y lo dices si te preguntan."
    ),
}


def _tool(name: str, description: str, properties: dict, required: List[str]) -> dict:
    return {"name": name, "description": description, "strict": True,
            "input_schema": {"type": "object", "properties": properties,
                             "required": required, "additionalProperties": False}}


SHOPPING_TOOLS = [
    _tool("search_products",
          "Busca productos del catálogo por texto libre. Devuelve hasta 8 resultados con id, título, precio, "
          "valoración y stock. Úsala antes de recomendar nada.",
          {"query": {"type": "string", "description": "Palabras clave"},
           "max_price": {"type": ["number", "null"], "description": "Precio máximo en EUR o null"},
           "category_id": {"type": ["string", "null"], "description": "Filtrar por categoría o null"}},
          ["query", "max_price", "category_id"]),
    _tool("get_product", "Devuelve la ficha completa de un producto y sus últimas reseñas.",
          {"product_id": {"type": "string"}}, ["product_id"]),
    _tool("list_categories", "Lista las categorías del marketplace.", {}, []),
    _tool("get_cart", "Muestra el carrito actual del usuario (requiere sesión).", {}, []),
    _tool("add_to_cart", "Añade un producto al carrito del usuario. Solo si el usuario lo pide.",
          {"product_id": {"type": "string"}, "quantity": {"type": "integer"}}, ["product_id", "quantity"]),
]

SUPPORT_TOOLS = [
    _tool("get_my_orders", "Lista los pedidos del usuario autenticado, del más reciente al más antiguo.", {}, []),
    _tool("get_order", "Detalle de un pedido del usuario.", {"order_id": {"type": "string"}}, ["order_id"]),
    _tool("escalate_to_human",
          "Abre una incidencia para que la revise una persona del equipo. Úsala ante reclamaciones, "
          "peticiones de reembolso o excepciones, o si el usuario pide hablar con una persona.",
          {"reason": {"type": "string"}, "order_id": {"type": "string", "description": "Id del pedido o cadena vacía"}},
          ["reason", "order_id"]),
]
