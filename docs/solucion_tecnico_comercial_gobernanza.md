# Solución Técnico-Comercial y de Gobernanza: Minecraft Crafting Agent (MCA)

**Curso:** TC3094.570 — Inteligencia Artificial Generativa (Gpo 570)  
**Evidencia 2:** Solución técnico-comercial y de gobernanza  
**Autores:** Santiago Saldaña Subías (A01708446) · Diego Perea León (A01708350)  
**Fecha:** 5 de diciembre de 2026  
**Repositorio técnico:** `https://github.com/SantiagoSaldanaS/MCA`

---

## 1. Resumen Ejecutivo e Integración Técnico-Comercial

Las redes de servidores multijugador de *Minecraft Java Edition* enfrentan un cuello de botella operativo recurrente: **~6,000 preguntas mensuales** de soporte en Discord y chat in-game, de las cuales **30% (~1,800/mes)** son consultas repetitivas sobre recetas, materiales base, bloques, mobs y comida. Atenderlas manualmente consume decenas de horas de moderadores pagados y genera fricción que reduce la retención de jugadores nuevos.

**Minecraft Crafting Agent (MCA)** resuelve este problema mediante un agente de IA generativa con *tool-calling* (`gemini-3.5-flash-lite`) respaldado por datos determinísticos de *Minecraft Java Edition 1.21* (`PrismarineJS/minecraft-data`, ~2 MB en memoria). Su principio arquitectónico central es que **el LLM nunca calcula ni memoriza números**: delega el 100% de las cantidades, durezas, drops y puntos de hambre a **6 herramientas puras en Python** (`search_items`, `get_recipe`, `calculate_raw_materials`, `get_block_info`, `get_mob_info`, `get_food_info`) y formatea la salida en un esquema JSON estricto (`AgentAnswer`, Pydantic).

### Puente Solución Técnica ↔ Valor de Negocio ↔ Riesgo

| Dimensión | Evidencia Empírica (Evidencia 1) | Impacto en Negocio / Riesgo |
|---|---|---|
| **Precisión técnica** | 100% selección de herramienta (22/22); 95.5% exactitud de respuesta (21/22); **0 ítems alucinados**; 100% JSON válido. | Permite desviar el **65%** de consultas elegibles sin degradar la experiencia ni generar desinformación. |
| **Eficiencia económica** | Costo medido de **\$0.00135 USD/pregunta** (2,517 tokens in / 237.8 out; latencia prom. 5.1 s). | Costo de API de solo **\$40.50 USD/mes** a 30,000 consultas/mes; **VPN de \$4,750 USD** y **payback en mes 15**. |
| **Seguridad y robustez** | Guardrails pre-API (longitud, *prompt injection* EN/ES, redacción PII) a **0 tokens** + reintentos exponenciales (`0` errores finales). | Reduce superficie de abuso, protege datos de menores (GDPR/LFPDPPP) y evita fugas de costo por ataques. |
| **Calidad percibida** | Revisión humana (22 casos): **4.68/5 utilidad**, **4.41/5 claridad** (mínimo 3/5). | Adopción rápida en Discord y comando `/craft` sin fricción para jugadores nuevos. |

---

## 2. Caso de Negocio y Análisis Financiero (Módulo 7)

### 2.1 Organización Objetivo y Oportunidad
- **Organización:** Red mediana de servidores de *Minecraft Java* en Latinoamérica (~3,000 jugadores nuevos/mes, 6,000 consultas de soporte/mes atendidas por moderadores/helpers pagados a \$6.00 USD/h ≈ \$108 MXN/h).
- **Oportunidad:** Automatizar las consultas repetitivas de mecánicas de juego (30% del total) tanto en tickets de Discord como directamente in-game (`/craft`), liberando **58.5 horas/mes** de soporte y elevando en **+1.5 puntos porcentuales** la retención al día 30 de jugadores nuevos.

### 2.2 Supuestos Explícitos (Escenario Base — `docs/business_case.py`)
- **Inversión inicial (Mes 0):** **\$3,300 USD** (120 h desarrollo + 60 h integración a \$15/h = \$2,700 + \$600 revisión legal/privacidad).
- **Costos operativos mensuales (adopción plena):** API Gemini \$40.50 (30,000 preguntas × \$0.00135) + Cloud Run/Secret Manager \$10.00 + mantenimiento (10 h/mes × \$15) \$150.00 = **\$200.50 USD/mes**.
- **Beneficios mensuales (adopción plena):** Ahorro en soporte **\$351.00/mes** (6,000 × 30% × 65% × 3 min/60 × \$6/h) + Ingresos por retención **\$172.80/mes** (3,000 × 1.5% × 8% pagadores × \$8/mes × 6 meses) = **\$523.80 USD/mes**.
- **Rampa de adopción:** Meses 1–3: 30% (piloto) · Meses 4–6: 70% (Discord + servidor) · Meses 7–36: 100% (operación plena).
- **Horizonte y tasa de descuento:** 36 meses, tasa anual **15%**.

### 2.3 Indicadores Financieros y Escenarios

| Escenario | Supuestos clave modificados | TCO 36m (USD) | Beneficio 36m (USD) | ROI 36m | VPN / NPV (15%) | Payback |
|---|---|---:|---:|---:|---:|---:|
| **Pesimista** | Deflexión 45%, retención +0.5 pp, 4,000 tickets, 50,000 consultas API | — | — | **-35.8%** | **-\$3,972.18** | **Sin payback** |
| **Base** | Deflexión 65%, retención +1.5 pp, 6,000 tickets, 30,000 consultas API | **\$10,396.50** | **\$17,285.40** | **66.3%** | **\$4,749.64** | **Mes 15** |
| **Optimista** | Deflexión 80%, retención +2.5 pp, 8,000 tickets, 30,000 consultas API | — | — | **174.2%** | **\$13,708.46** | **Mes 9** |

> **Punto de equilibrio (Break-even):** Incluso asumiendo **0% de beneficio por retención**, el proyecto alcanza VPN ≥ \$0 con una tasa de deflexión mínima de **64%**.

### 2.4 Análisis de Sensibilidad (±30% por variable)
El VPN del escenario base (\$4,749.64) muestra la siguiente sensibilidad al variar cada parámetro en ±30%:

| Variable | VPN (-30%) | VPN (+30%) | Impacto |
|---|---:|---:|---|
| Tasa de deflexión (`deflection_rate`) | \$1,976.67 | \$7,522.60 | **Alto** (palanca operativa #1) |
| Volumen de tickets (`support_questions_per_month`) | \$1,976.67 | \$7,522.60 | **Alto** |
| Costo por hora de helper (`helper_cost_per_hour`) | \$1,976.67 | \$7,522.60 | **Alto** |
| Costo de desarrollo (`dev_cost_per_hour`) | \$6,875.20 | \$2,624.07 | Medio |
| Mejora de retención (`retention_uplift_pp`) | \$3,384.48 | \$6,114.79 | Medio |
| Horas de mantenimiento (`maintenance_hours_per_month`) | \$6,065.20 | \$3,434.07 | Medio |
| **Costo por pregunta API (`cost_per_question`)** | **\$5,069.59** | **\$4,429.68** | **Mínimo** |

**Conclusión ejecutiva:** El proyecto es rentable bajo supuestos conservadores y realistas, pero el análisis de sensibilidad demuestra un riesgo real en el escenario pesimista (VPN negativo si la deflexión cae a 45%). El costo del LLM es marginal; la palanca crítica es sostener una deflexión ≥64% mediante el despliegue in-game (`/craft`) y la precisión verificada del agente.

---

## 3. Diagnóstico de Madurez y Plan de Adopción (Módulo 7)

### 3.1 Diagnóstico de Madurez Organizacional
Aplicando el modelo de madurez de adopción de IA generativa (Niveles 1–5):
- **Estado actual: Nivel 2 (Exploratorio / Ad-hoc).** Evidencia: la organización cuenta con datos estructurados de soporte en Discord y comunidad activa, pero carece de automatización conversacional, métricas de deflexión, gobierno de APIs de IA o políticas formales de privacidad para menores en herramientas generativas.
- **Estado objetivo (12 meses): Nivel 4 (Operacionalizado y Medido).** Agente en producción con CI/CD de evaluación, monitoreo continuo de KPIs, caché de consultas frecuentes y auditoría humana semanal.

### 3.2 Plan de Adopción por Fases

| Fase | Horizonte | Alcance y Entregables | Meta de Adopción / KPI de Salida |
|---|---|---|---|
| **Fase 1: Piloto Controlado** | Meses 1–3 | Despliegue en Cloud Run (*paid tier*) solo en canal de soporte de Discord con moderadores en el bucle (*human-in-the-loop*); aviso de privacidad publicado. | 30% de tráfico elegible; exactitud ≥95%; latencia p95 <8 s; revisión humana ≥4.3/5. |
| **Fase 2: Expansión Multicanal** | Meses 4–6 | Lanzamiento del plugin in-game (`/craft`), caché de las 50 recetas más consultadas y límite de tasa (10 req/min por usuario). | 70% de tráfico elegible; payback alcanzado en mes 6; `api_error` <2%. |
| **Fase 3: Escala y Optimización** | Meses 7–12+ | Adición de herramientas propias del servidor (FAQs, rangos, comandos, recetas de plugins) y ruteo a modelos más económicos (`gemini-3.1-flash-lite`) para consultas simples. | 100% de adopción; reducción de costo API ≥30%; re-evaluación automática en cada parche de Minecraft. |

---

## 4. Marco de Gobernanza, Ética y Cumplimiento (Módulo 8)

### 4.1 Clasificación de Riesgo (EU AI Act)
- **Categoría:** **Riesgo Limitado (Art. 50 — Obligaciones de Transparencia).** MCA es un asistente informativo de videojuegos; no toma decisiones automatizadas sobre derechos fundamentales, empleo, crédito ni salud.
- **Obligación cumplida:** Cada respuesta muestra explícitamente el aviso `[Respuesta generada por IA, datos de Minecraft Java 1.21. Puede equivocarse.]` para garantizar que el usuario sepa que interactúa con un sistema de IA.

### 4.2 Privacidad y Cumplimiento Regulatorio (GDPR y LFPDPPP)
Dado que una fracción relevante de los jugadores de Minecraft son menores de edad:
- **Minimización y redacción de PII:** `guardrails.py` elimina correos electrónicos y teléfonos **antes** de enviar el mensaje a la API de Gemini.
- **Cero entrenamiento con datos de usuarios:** Producción opera estrictamente en el **paid tier** de Gemini (donde Google no utiliza prompts ni respuestas para entrenar modelos), separando *staging* del *free tier*.
- **GDPR (Art. 8) y LFPDPPP (México):** Aviso de privacidad claro y accesible en Discord y el servidor; flujo de consentimiento parental para menores cuando aplique; logs almacenan únicamente la pregunta anonimizada (sin PII ni IDs personales), habilitando derechos ARCO y retención acotada (30 días).

### 4.3 Análisis de Sesgos y Limitaciones Conocidas
1. **Sesgo lingüístico / mezcla de idiomas:** En la revisión humana (`human_review.csv`), se detectó que el modelo inserta nombres internos en inglés entre paréntesis en respuestas en español (y viceversa) y traducciones literales como *"adoquín"* o *"cubos de leche"*. **Mitigación:** ajustar `FORMAT_PROMPT` para omitir paréntesis redundantes y usar glosario oficial de Minecraft en español.
2. **Sesgo de material por defecto:** Ante recetas con cualquier madera, `game_data.py` asume roble (`oak_log`). **Mitigación:** aclarar en la respuesta que aplica cualquier tipo de madera equivalente.
3. **Desfase de datos y casos límite:** Los drops de mobs provienen de 1.20 y el caso límite #18 (`1,000,000` antorchas) devolvió materiales del tope (`10,000`). **Mitigación:** instruir en `SYSTEM_PROMPT` a reportar el límite sin calcular por su cuenta y correr `eval/evaluate.py` en cada actualización de versión.

### 4.4 Auditoría, Políticas de Uso Responsable y Protocolo de Crisis
- **Auditoría continua:**
  - *Automática:* Ejecución obligatoria de `pytest` y `eval/evaluate.py` (22+ casos) antes de cualquier despliegue (gate: exactitud no puede bajar y `unknown_item == 0`).
  - *Humana:* Muestra semanal de **30 conversaciones reales** evaluadas en utilidad y claridad (1–5).
- **Políticas de uso responsable:** Prohibido usar MCA para moderación punitiva, recolección de datos de menores o consultas fuera de dominio (bloqueadas por `SYSTEM_PROMPT` y `guardrails.py`).
- **Monitoreo y protocolo de crisis:**
  - *Umbrales de alerta:* `api_error` >2% (15 min), `invalid_output`/`unknown_item` >1% (diario), latencia p95 >8 s, costo diario >150% del promedio semanal o pico súbito de `blocked` (*prompt injection*).
  - *Respuesta a incidentes:* (1) Desactivar comando `/craft` y activar fallback a FAQ estática en <5 min; (2) rotar API key en Secret Manager si hay compromiso; (3) comunicar transparencia a la comunidad en Discord y documentar post-mortem antes de reactivar.
