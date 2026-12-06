# Guion y Estructura de Slides — Video Ejecutivo (Máx. 7:00 min)

**Objetivo:** Presentación ejecutiva embebida en video dirigida a un **decisor no técnico** (dueño/director de red de servidores de Minecraft), conectando solución técnica ↔ valor de negocio ↔ gobernanza.  
**Duración objetivo:** **6:30 min** (margen de seguridad de 30 s bajo el límite de 7:00 min).  
**Reparto sugerido:** Santi (bloques 1, 2 y 3) · Perea (bloques 4, 5 y 6) — o alternado por slide.

---

## Slide 1 · Portada y Gancho (0:00 – 0:45 · 45 s)
- **Visual:** Título *Minecraft Crafting Agent (MCA)*, nombres (Santiago Saldaña & Diego Perea) y 3 KPIs grandes: **\$4,750 VPN · ROI 66% · Payback Mes 15 · 0 Alucinaciones**.
- **Guion:**
  > "Hola, somos Santiago Saldaña y Diego Perea. En una red mediana de servidores de Minecraft, el equipo de soporte atiende 6,000 preguntas al mes, y cerca del 30% son dudas repetitivas de crafteo, bloques o mobs. Esto consume decenas de horas de moderadores y frena a jugadores nuevos. Hoy presentamos **MCA**, una solución de IA generativa lista para producción con un retorno de inversión conservador del **66%** y recuperación en **15 meses**."

## Slide 2 · La Solución Técnica y Demo Rápida (0:45 – 2:00 · 1 min 15 s)
- **Visual:** Diagrama simple de 3 capas (Jugador Discord/`/craft` → Guardrails → Agente Gemini + 6 Herramientas sobre datos reales 1.21) + captura real de una consulta (ej. *"¿Qué necesito para 4 pistones?"*).
- **Guion:**
  > "La decisión técnica clave de MCA es que **el modelo de IA nunca inventa ni calcula números**. Cuando un jugador pregunta en español o inglés, primero pasan filtros de seguridad a costo cero. Luego, Gemini 3.5 Flash-Lite consulta 6 herramientas conectadas directamente a los datos reales de Minecraft 1.21 y entrega una respuesta verificada. En nuestras pruebas sobre 22 casos reales logramos **100% de precisión eligiendo herramienta**, **95.5% de exactitud**, **cero ítems inventados** y un costo de apenas **0.13 centavos de dólar por pregunta**."

## Slide 3 · Caso de Negocio y ROI (2:00 – 3:30 · 1 min 30 s)
- **Visual:** Tabla de indicadores (Inversión \$3,300 · TCO 36m \$10,396 · Beneficio \$17,285 · VPN \$4,750 · ROI 66.3% · Payback Mes 15) + mini tabla de los 3 escenarios (Pesimista/Base/Optimista) + dato de break-even (**64%**).
- **Guion:**
  > "Llevando esto a negocio con supuestos conservadores: la inversión inicial es de **3,300 dólares**, incluyendo desarrollo, integración y revisión legal. Operarlo cuesta **200 dólares al mes** —de los cuales apenas 40 dólares son de API— frente a **524 dólares mensuales** en ahorro de soporte y retención. A 36 meses, el Valor Presente Neto es de **4,750 dólares** con payback en el **mes 15**. Nuestro análisis de sensibilidad también identifica el riesgo real: en el escenario pesimista (deflexión de 45%) el VPN es negativo (-\$3,972), por lo que la palanca clave es sostener al menos **64%** de deflexión con el comando `/craft`."

## Slide 4 · Diagnóstico de Madurez y Plan de Adopción (3:30 – 4:30 · 1 min)
- **Visual:** Línea de tiempo de 3 fases: Meses 1–3 Piloto Discord (30%) → Meses 4–6 Plugin `/craft` + Caché (70%) → Mes 7+ Escala y FAQs propios (100%).
- **Guion:**
  > "Diagnosticamos a la organización en un **nivel 2 de madurez** en IA: tiene volumen y comunidad, pero sin automatización ni métricas. Para llegar a nivel 4 sin riesgo operativo, proponemos tres fases: primero un **piloto en Discord** durante 3 meses con moderadores supervisando; en los meses 4 a 6 lanzamos el comando **`/craft` in-game** con caché de las 50 recetas más comunes; y a partir del mes 7 expandimos las herramientas a FAQs, rangos y recetas propias del servidor."

## Slide 5 · Gobernanza, Privacidad y Gestión de Riesgos (4:30 – 5:50 · 1 min 20 s)
- **Visual:** 4 pilares: (1) **EU AI Act** Riesgo Limitado (transparencia), (2) **GDPR / LFPDPPP** (menores, PII redactada, *paid tier* sin entrenamiento), (3) **Sesgos/Limitaciones** (idioma, madera por defecto), (4) **Auditoría y Crisis** (30 chats/semana + alertas + fallback en <5 min).
- **Guion:**
  > "Como muchos jugadores son menores de edad, la gobernanza es central. Bajo el **AI Act europeo**, MCA es de **riesgo limitado** y cumple transparencia avisando que la respuesta es generada por IA. Para **GDPR y LFPDPPP**, nuestros guardrails borran correos y teléfonos antes de tocar la API y usamos exclusivamente el *paid tier* para que Google no entrene con datos de usuarios. Además, auditamos 30 conversaciones reales por semana —donde ya obtuvimos **4.68/5 en utilidad** y **4.41/5 en claridad**—, mitigamos sesgos de traducción y tenemos un protocolo de crisis que desactiva el bot y activa un fallback estático en menos de 5 minutos ante cualquier anomalía."

## Slide 6 · Cierre y Recomendación Ejecutiva (5:50 – 6:30 · 40 s)
- **Visual:** Resumen de decisión: *"Aprobar piloto Fase 1 (\$3,300 · Payback 15 meses · Riesgo acotado)"* + enlace al repositorio `github.com/SantiagoSaldanaS/MCA`.
- **Guion:**
  > "En resumen: MCA ya cuenta con un prototipo funcional evaluado, costos reales medidos, un caso de negocio sólido incluso bajo estrés y un marco de gobernanza listo para menores. Nuestra recomendación ejecutiva es aprobar la **Fase 1 piloto** de 3 meses en Discord para validar la tasa de deflexión en vivo y escalar al servidor. Muchas gracias."
