# IA Marketplace — Plan de negocio (v0.1, diciembre 2026)

> Plataforma de comercio de productos, bienes y servicios **operada de punta a punta por agentes de IA**: la IA crea las fichas, modera, fija precios, vende, atiende y audita. Las personas solo intervienen donde la ley o la confianza lo exigen.

---

## 1. Resumen ejecutivo

| | |
|---|---|
| **Problema** | Vender online sigue costando trabajo: hacer fotos, redactar fichas, poner precio, contestar mensajes, gestionar devoluciones. Comprar también: buscar entre miles de resultados poco fiables. Los marketplaces actuales cobran un 5–20 % y la operación sigue siendo humana y cara. |
| **Solución** | Un marketplace donde **el vendedor describe o fotografía el artículo y la IA hace el resto**, y donde el comprador **pide lo que necesita en lenguaje natural** a un asistente que busca, compara y añade al carrito. Moderación, precios y postventa también los ejecutan agentes. |
| **Por qué ahora** | 2026 es el año en que el "comercio agéntico" pasa de demo a infraestructura: Google lanzó el Universal Commerce Protocol (UCP) en enero, Visa y Mastercard ya ejecutan pagos iniciados por agentes en Europa, y el AI Act exige transparencia desde agosto. Hay ventana para un actor europeo nativo en IA. |
| **Modelo de ingresos** | Comisión al vendedor + tarifa de protección al comprador + servicios premium para vendedores profesionales (detalle en §6). |
| **Mercado inicial** | España → UE. Categorías de segunda mano y pequeño comercio (C2C y B2C ligero). |
| **Estado** | MVP técnico funcional en este repositorio: marketplace completo (catálogo, carrito, Stripe, roles) + 5 agentes de IA (ver §8). |

---

## 2. Investigación de mercado

### 2.1 Tamaño y previsiones (comercio agéntico)

Las previsiones divergen mucho porque miden cosas distintas; conviene usarlas como horquilla, no como cifra:

| Fuente | Previsión a 2030 | Qué mide |
|---|---|---|
| McKinsey | Hasta 1 billón USD en EE. UU.; 3–5 billones USD global | Ingresos B2C "orquestados" por agentes |
| Bain | 300–500 mil M USD (15–25 % del e-commerce de EE. UU.) | Gasto e-commerce vía agentes |
| Morgan Stanley | 190–385 mil M USD (10–20 % del e-commerce de EE. UU.) | Compradores agénticos |
| Gartner | 20 % de las transacciones digitales vía plataformas de IA | Cuota de transacciones |
| MarketsandMarkets | 1.056 M USD (2025) → 13.881 M USD (2032) | Software de comercio agéntico (definición estrecha) |

**Lectura:** incluso en el escenario conservador, entre un 10 % y un 20 % del comercio online pasará por agentes antes de 2030. El riesgo no es si ocurrirá, sino quién se queda la relación con el cliente.

### 2.2 Infraestructura disponible (2026)

- **Protocolos:** Google **UCP** (enero 2026, Apache 2, ya opera compras de Etsy y Wayfair dentro de AI Mode y Gemini) y su capa de pago **AP2**; OpenAI + Stripe **ACP**. Forrester los sitúa como favoritos, pero subraya que la adopción depende de la **confianza del consumidor**, no del protocolo. La adopción del Instant Checkout de ChatGPT fue baja y OpenAI lo ha retirado; se trata, por tanto, de un mercado aún sin ganador en la experiencia de cliente.
- **Pagos:** **Visa Intelligent Commerce / Agentic Ready** (lanzado primero en Europa, con más de 30 emisores europeos y compras reales iniciadas por agentes desde julio de 2026) y **Mastercard Agent Pay** (todos los emisores europeos habilitados a nivel de red; transacciones reales con passkeys). Esto permite, a medio plazo, que agentes externos compren en nuestro marketplace con pagos tokenizados y autenticación fuerte.
- **Seguridad:** se han publicado decenas de vulnerabilidades en plataformas de comercio agéntico (julio 2026). La seguridad es un argumento de venta, no un coste.

### 2.3 Competencia

| Tipo | Ejemplos | Fortaleza | Debilidad que explotamos |
|---|---|---|---|
| Marketplaces generalistas | Amazon, eBay, AliExpress | Liquidez, logística | Operación pesada, comisiones altas, experiencia de búsqueda saturada |
| Segunda mano C2C | Wallapop, Vinted | Comunidad local | Crear el anuncio sigue siendo manual; chat comprador-vendedor lento |
| Artesanía / nicho | Etsy (6,5 % + tasas + Offsite Ads obligatorio a partir de 10.000 USD) | Marca | Coste creciente para el vendedor |
| Asistentes de IA que compran | Gemini/AI Mode (UCP), ChatGPT | Distribución masiva | No tienen catálogo propio ni operan la postventa: **necesitan marketplaces "agent-ready" como proveedores** |
| Startups de comercio agéntico | Más de 85 startups con unos 567 M USD captados en 2026 (según un recopilatorio secundario) | Capital | Casi todas son infraestructura (pagos, protocolos), no marketplaces operados por IA |

**Posicionamiento:** no competir contra los agentes de Google y OpenAI, sino **ser el mejor proveedor para ellos** (catálogo estructurado, precios fiables, postventa automatizada) y, a la vez, tener una app propia con asistente.

### 2.4 Referencias de comisiones

- Rango habitual: 5–20 % al vendedor; algunos cobran también al comprador.
- Vinted: 0 % al vendedor; el comprador paga protección (~5 % + 0,70 €).
- Etsy: 6,5 % de comisión por transacción, más tarifas de publicación y de procesamiento de pago.

---

## 3. Propuesta de valor

**Para vendedores (particulares y pymes)**
1. *Foto o frase → anuncio publicado en menos de un minuto.* La IA redacta título, descripción, categoría, etiquetas y atributos, y detecta qué datos faltan.
2. *Precio recomendado* a partir de comparables del catálogo, con su razonamiento.
3. *Cero atención al cliente manual:* el agente de soporte responde dudas, consulta pedidos y solo escala a una persona lo excepcional.
4. Comisión más baja que la competencia gracias a una operación casi sin personal.

**Para compradores**
1. *Pide lo que necesitas como se lo pedirías a un dependiente* ("zapatillas de trail por menos de 100 €, talla 43").
2. Recomendaciones basadas solo en datos reales del catálogo, nunca inventadas.
3. Catálogo moderado por IA antes de publicarse: menos fraude y menos falsificaciones.
4. Postventa inmediata 24/7 y derecho de desistimiento de 14 días de la UE aplicado automáticamente.

**Para agentes externos (Gemini, ChatGPT, asistentes bancarios)**
- Catálogo expuesto mediante UCP/ACP y MCP, con precios, stock y políticas legibles por máquina.

---

## 4. Cómo opera la IA (modelo operativo)

| Función | Agente | Autonomía | Humano en el circuito |
|---|---|---|---|
| Alta de producto | ListingAgent | Total (el vendedor revisa antes de publicar) | — |
| Moderación | ModerationAgent | Aprueba / bloquea / envía a revisión | Revisa los casos `needs_review` y las apelaciones (DSA) |
| Precios | PricingAgent | Recomienda; el vendedor decide | — |
| Venta | ShoppingAgent | Busca, compara y añade al carrito **a petición del usuario** | El pago lo confirma siempre el comprador |
| Postventa | SupportAgent | Responde y consulta pedidos | Reembolsos, excepciones y reclamaciones → ticket humano |
| Auditoría | Registro `ai_decisions` | Automático | Revisión periódica de muestras |

**Principio rector:** la IA ejecuta y la persona decide en todo lo irreversible (dinero, bloqueos definitivos, excepciones de política).

---

## 5. Cliente objetivo y salida al mercado

**Fase 1 — una sola vertical en España (meses 0–6).** La liquidez es el riesgo número uno de cualquier marketplace, así que conviene concentrarse. Verticales candidatas, por orden:
1. **Electrónica de segunda mano y reacondicionada:** ticket medio alto, mucha búsqueda comparativa (donde el asistente aporta más) y comparables de precio abundantes.
2. **Moda y streetwear:** alta rotación, fichas fáciles de generar desde una foto.
3. **Servicios locales** (reparaciones, clases): en una fase posterior, porque requieren reservas y verificación de profesionales.

**Adquisición de oferta:** importación automática de catálogos (CSV o Shopify) y "publica gratis tus 10 primeros artículos".
**Adquisición de demanda:** SEO programático con fichas bien estructuradas, feeds para Google Shopping y AI Mode (UCP) y contenido corto en redes.
**Fase 2 (meses 6–18):** más verticales, Portugal, Francia e Italia (la IA traduce las fichas), y API y protocolos para agentes externos.

---

## 6. Modelo de ingresos (hipótesis a validar)

| Fuente | Propuesta inicial | Comentario |
|---|---|---|
| Comisión al vendedor | **5 %** (mínimo 0,50 €) | Por debajo de Etsy o Amazon; posible porque la operación es IA |
| Protección al comprador | **3 % + 0,50 €** | Cubre fraude, disputas y coste de pago |
| Plan Pro para vendedores | 19 €/mes | Importación masiva, repricing automático y analítica |
| Visibilidad | Pago por posición, siempre etiquetada como publicidad | Obligación de transparencia (DSA) |
| Comisión de agentes externos | Por acordar | Ventas que llegan desde Gemini o ChatGPT vía UCP/ACP |

**Take rate efectivo objetivo:** ~9–10 % del GMV.

### 6.1 Coste de IA por operación (estimación)

Precios de Claude Opus 5.5, el modelo configurado por defecto: 4 USD por millón de tokens de entrada y 20 USD por millón de salida, con lectura de caché a 0,20 USD.

| Operación | Tokens aprox. | Coste aprox. |
|---|---|---|
| Generar ficha | ~4k entrada + ~1,5k salida (incluido el razonamiento) | ~0,05 USD |
| Moderar ficha | ~1k entrada + ~0,5k salida | ~0,015 USD |
| Recomendar precio | ~3k entrada + ~0,5k salida | ~0,02 USD |
| Conversación de compra (5 turnos con herramientas y caché) | ~25k entrada + ~3k salida | ~0,10–0,15 USD |

**Para una venta media de 60 € (ingreso de unos 5,5 €), la IA cuesta menos de 0,30 USD (alrededor del 5 % del ingreso).** Es viable con el modelo más capaz. Si el volumen crece, los agentes de bajo riesgo (moderación de primer nivel, clasificación) pueden pasarse a un modelo más económico tras medir su calidad. Es una decisión de coste, a tomar con datos.

### 6.2 Escenario ilustrativo a 3 años (supuestos, no previsión)

| | Año 1 | Año 2 | Año 3 |
|---|---|---|---|
| Vendedores activos | 3.000 | 20.000 | 80.000 |
| Pedidos/año | 40.000 | 350.000 | 1.500.000 |
| Ticket medio | 55 € | 58 € | 60 € |
| **GMV** | **2,2 M€** | **20,3 M€** | **90 M€** |
| Ingresos (take rate de ~9,5 % + plan Pro) | ~0,25 M€ | ~2,1 M€ | ~9,2 M€ |
| Coste de IA (~0,5 % del GMV) | ~11 k€ | ~0,1 M€ | ~0,45 M€ |
| Equipo | 4–6 personas | 12–15 | 30–35 |

El margen depende sobre todo de los costes de pago, del fraude y de la adquisición de clientes, no de la IA.

---

## 7. Marco regulatorio (UE): obligaciones y diseño

| Norma | Qué exige | Cómo lo resolvemos | Estado en el MVP |
|---|---|---|---|
| **DSA art. 30** (trazabilidad del comerciante, KYBC) | Recoger y verificar, con mejores esfuerzos, los datos de los vendedores profesionales antes de que operen | Onboarding con verificación de identidad y empresa, y bloqueo de ventas hasta completarlo | ⏳ Pendiente |
| **DSA art. 31** (cumplimiento desde el diseño) | Interfaz que permita al vendedor cumplir la normativa de consumo; comprobaciones aleatorias contra bases de datos de productos ilegales | Campos obligatorios en la ficha, comprobación contra Safety Gate y moderación IA | 🟡 Moderación hecha; Safety Gate pendiente |
| **DSA**: notificación y acción, motivación y apelación | Explicar cada bloqueo y permitir reclamar | `moderation_reasons` en el producto y registro `ai_decisions` | 🟡 Razones y registro hechos; flujo de apelación pendiente |
| **AI Act art. 50** (transparencia) | Informar de que se habla con una IA y marcar el contenido generado por IA | Aviso en el chat y campo `ai_generated` en el producto | ✅ Hecho (falta el marcado legible por máquina en la ficha pública) |
| **DAC7** | Informar a Hacienda de los ingresos de los vendedores | Recogida de NIF y reporte anual | ⏳ Pendiente |
| **GPSR** (seguridad general de los productos) | Datos del fabricante o responsable en la UE y advertencias | Campos en la ficha; la IA detecta cuándo faltan | ⏳ Pendiente |
| **Pagos (PSD2/PSD3)** | No custodiar fondos sin licencia | Stripe Connect para pagos divididos; SCA y passkeys para agentes | 🟡 Stripe integrado; Connect pendiente |
| **RGPD** | Base legal y minimización de datos; nada de decisiones exclusivamente automatizadas con efecto significativo sin intervención humana | Revisión humana de bloqueos y reembolsos, y retención limitada de las conversaciones | 🟡 Parcial |

Las fechas del AI Act se están modificando con el "Digital Omnibus": hay que revisarlas con un abogado antes del lanzamiento.

---

## 8. Producto: qué hay construido (MVP en este repositorio)

**Base existente:** marketplace en FastAPI + MongoDB + app Expo/React Native con catálogo, categorías, carrito, checkout con Stripe, login con Google, roles de comprador y vendedor, reseñas y panel de vendedor.

**Capa de IA nueva** (`backend/ai_agents.py`, endpoints en `backend/server.py`):

| Endpoint | Agente | Qué hace |
|---|---|---|
| `POST /api/ai/listing/generate` | ListingAgent | Texto libre (y foto opcional) → ficha estructurada, más una vista previa de la moderación |
| `POST /api/products` | ModerationAgent | Moderación automática al publicar; los productos rechazados o pendientes no aparecen en el catálogo público |
| `PUT /api/products/{id}` | ModerationAgent | Vuelve a moderar si cambian el título, la descripción o el precio |
| `POST /api/ai/pricing/{id}` | PricingAgent | Precio recomendado, rango y razonamiento |
| `POST /api/ai/assistant/chat` | ShoppingAgent | Chat con herramientas: buscar, ver ficha, categorías, ver carrito y añadir al carrito |
| `POST /api/ai/support/chat` | SupportAgent | Chat con herramientas: pedidos, detalle y escalado a persona (ticket) |
| `GET /api/ai/decisions` | — | Registro de decisiones de IA del usuario (transparencia) |
| `GET /api/ai/status` | — | Proveedor activo |

**Detalles técnicos clave**
- Claude (modelo `claude-opus-5-5`, configurable con `AI_MODEL`) mediante el SDK oficial de Anthropic. Salidas estructuradas validadas con Pydantic y herramientas con `strict: true`. Las conversaciones se guardan con todos sus bloques para continuar el contexto. El *fallback* del servidor está activado ante rechazos del modelo.
- **Modo heurístico sin red**: si no hay credenciales, los agentes funcionan con reglas deterministas. Sirve para desarrollar y para hacer tests, y es la degradación automática si la API falla.
- Las herramientas con efectos (`add_to_cart`, `escalate_to_human`) quedan registradas en `ai_decisions`. El agente nunca paga: el checkout siempre lo confirma el usuario.
- App: nueva pestaña **"Asistente IA"** (compras y pedidos, con aviso de que se habla con una IA) y bloque **"Crea la ficha con IA"** en el alta de producto.
- Tests: `tests/test_ai_agents.py` (9 tests, sin red).

**Configuración**
```bash
# backend/.env
ANTHROPIC_API_KEY=...        # sin clave → modo heurístico
AI_MODEL=claude-opus-5-5     # opcional
AI_PROVIDER=anthropic        # opcional: fuerza el proveedor (anthropic | heuristic)
```

---

## 9. Hoja de ruta

| Plazo | Entregables |
|---|---|
| **Sprint 1–2 (ahora)** | ✅ Agentes de ficha, moderación, precio, compra y soporte. ⏳ Probar con clave real y un banco de 50 fichas reales para medir la calidad. |
| **Mes 1–2** | KYBC de vendedores (DSA art. 30), flujo de apelación de moderación, panel humano de revisión de `needs_review` y tickets, Stripe Connect y comisiones. |
| **Mes 2–3** | Ficha desde foto en la app (cámara → `image_base64`), botón "Precio IA" en el panel de vendedor, importador CSV/Shopify, comprobación contra Safety Gate. |
| **Mes 3–6** | Beta cerrada en una vertical de Madrid o Barcelona; feed UCP/ACP y servidor MCP del catálogo para agentes externos; evaluaciones automáticas de calidad de cada agente. |
| **Mes 6–12** | Repricing automático opcional, logística integrada (puntos de recogida), Portugal y Francia con traducción IA, y ronda pre-seed/seed. |

---

## 10. KPIs

- **Liquidez:** % de anuncios vendidos en 30 días; tiempo hasta la primera venta.
- **IA:** % de fichas publicadas sin editar; precisión de la moderación (falsos positivos y negativos sobre muestras auditadas); % de conversaciones de soporte resueltas sin humano; conversión del asistente frente a la búsqueda clásica.
- **Confianza:** tasa de disputas, fraude por cada 1.000 pedidos, NPS.
- **Economía:** take rate, coste de IA por pedido, CAC y LTV de vendedores y compradores.

---

## 11. Riesgos principales y mitigación

| Riesgo | Mitigación |
|---|---|
| **Liquidez** (el problema del huevo y la gallina) | Una sola vertical y ciudad, importación de catálogos y oferta propia o semilla |
| **Alucinaciones de la IA** (especificaciones inventadas) | Instrucciones de "nunca inventar", campo `missing_info`, revisión del vendedor antes de publicar y evaluaciones periódicas |
| **Desintermediación** por los agentes de Google y OpenAI | Ser proveedor "agent-ready" para ellos y conservar valor en la postventa, la confianza y la protección |
| **Regulación** (DSA, AI Act, DAC7) | Cumplimiento desde el diseño (§7) y asesoría legal antes de la beta |
| **Coste o dependencia de un proveedor de IA** | Capa de agentes desacoplada (`AIEngine`), modo heurístico de respaldo y modelo configurable |
| **Seguridad** (inyección de instrucciones vía fichas o mensajes) | Herramientas con permisos mínimos por usuario, sin herramientas de pago, datos de terceros delimitados en el prompt y registro de acciones |

---

## 12. Próximos pasos inmediatos

1. Configurar `ANTHROPIC_API_KEY` en `backend/.env` y probar los agentes con 20–50 artículos reales de la vertical elegida.
2. Elegir la vertical de lanzamiento (§5).
3. Validar con 10–15 vendedores el precio (5 % + 3 % y 0,50 €) y la propuesta "publica en 1 minuto".
4. Consulta legal sobre DSA, AI Act y DAC7 antes de abrir a vendedores profesionales.

---

### Fuentes
- [Forrester — Agentic Payments In B2C Commerce](https://www.forrester.com/blogs/agentic-payments-in-b2c-commerce-where-we-are-now) · [Forrester — Consumer trust](https://www.forrester.com/blogs/agentic-commerces-success-centers-on-overcoming-key-frontiers-in-consumer-trust)
- [PYMNTS — Google debuts Universal Commerce Protocol](https://www.pymnts.com/news/2026/google-debuts-universal-protocol-for-agentic-commerce/) · [PYMNTS — Google agentic commerce con Etsy y Wayfair](https://www.pymnts.com/artificial-intelligence-2/2026/google-launches-agentic-commerce-with-etsy-and-wayfair/)
- [Checkout.com — ACP vs UCP](https://www.checkout.com/blog/openai-acp-google-ucp-difference) · [Retail TouchPoints — OpenAI pivota, Google avanza](https://www.retailtouchpoints.com/news/google-adds-new-agentic-shopping-features-as-openai-pivots-amazon-enters-the-mix/)
- [McKinsey — The agentic commerce opportunity](https://www.mckinsey.com/industries/retail/our-insights/the-agentic-commerce-opportunity-how-ai-agents-are-ushering-in-a-new-era-for-consumers-and-merchants) · [Bain — 2030 forecast](https://www.bain.com/insights/2030-forecast-how-agentic-ai-will-reshape-us-retail-snap-chart/) · [Morgan Stanley — Here come the shopping bots](https://morganstanley.com/insights/articles/agentic-commerce-market-impact-outlook) · [MarketsandMarkets](https://www.marketsandmarkets.com/Market-Reports/agentic-commerce-market-225920956.html) · [commercetools — estadísticas](https://commercetools.com/blog/agentic-commerce-stats-enterprise-guide)
- [Visa — Agentic commerce en Europa](https://www.visa.co.uk/about-visa/newsroom/press-releases.3457328.html) · [Visa — Agentic Ready global](https://corporate.visa.com/en/sites/visa-perspectives/newsroom/visa-agentic-ready-program-expands-globally.html) · [Mastercard — Trusted agentic commerce en Europa](https://www.mastercard.com/news/europe/en/perspectives/en/2026/europe-is-building-the-foundations-for-trusted-agentic-commerce/)
- [Comisión Europea — Aplicación del AI Act desde el 2 de agosto](https://futurium.ec.europa.eu/ga/node/19670) · [Goodwin — Obligaciones de transparencia del AI Act](https://goodwinlaw.com/en/insights/publications/2026/08/alerts-technology-dpc-eu-ai-act-transparency-obligations-now-in-force) · [Cross-Border Magazine — AI Act y e-commerce](https://cross-border-magazine.com/?p=13414) · [EY — AI Act y Digital Omnibus](https://www.ey.com/en_bg/insights/ai/ai-act-and-digital-omnibus-compliance-alert)
- [Freshfields — DSA y marketplaces](https://www.freshfields.com/en/our-thinking/blogs/technology-quotient/dsa-decoded-9-the-dsa-and-online-marketplaces-102lx12) · [Pinsent Masons — KYC, DSA y DAC7](https://www.pinsentmasons.com/out-law/analysis/kyc-the-eu-digital-services-act-adds-platforms-dac7-duties) · [CCPC — The Digital Services Act](https://www.ccpc.ie/enforcement-and-regulation/digital/the-digital-services-act)
- [NewMarketPitch — Funding tracker de comercio agéntico](https://newmarketpitch.com/blogs/news/agentic-commerce-list-deals) · [Dealroom — Pagos para agentes](https://dealroom.co/charts/startup-stack-ai-spending) · [NFX — AI-first marketplaces](https://nfx.com/post/ai-first-marketplace) · [b2venture — Marketplaces x AI](https://b2venture.vc/stories/part-ii---marketplaces-x-ai-the-great-discontinuity)
- [Comparativa de comisiones de marketplaces 2026](https://sellerprofit.pages.dev/blog/marketplace-fees-compared-2026) · [Vendoo — Comisiones para revendedores](https://blog.vendoo.co/a-resellers-guide-to-marketplace-fees) · [Nifty — Comisiones de Etsy](https://www.nifty.ai/post/how-much-does-etsy-take-per-sale)

*Las cifras de mercado proceden de fuentes secundarias y de consultoras con definiciones distintas; las cifras financieras del §6 son supuestos de trabajo, no previsiones.*
