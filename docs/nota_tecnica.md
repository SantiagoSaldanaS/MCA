# Nota técnica de despliegue y costos

**Minecraft Crafting Agent** · Santiago Saldaña Subías y Diego Perea León

## 1. Arquitectura de referencia

```
 Jugador (Discord / chat del servidor / web)
        │
        ▼
 API (FastAPI en Cloud Run) ──► Guardrails de entrada (longitud, prompt injection, redacción de PII)
        │                              │ bloqueado → respuesta fija, 0 tokens
        ▼
 Agente (agent.py) ◄──────────► Gemini API (tool-calling, reintentos con backoff)
        │
        ├──► Herramientas (tools.py) ──► Datos del juego en memoria (minecraft-data, ~2 MB)
        │
        ▼
 Llamada de formato → JSON (AgentAnswer) → validación pydantic + revisión de items
        │
        ▼
 Respuesta + log (pregunta sin PII, herramientas, tokens, latencia, estado)
```

El sistema tiene tres capas. La primera es la de entrada, que filtra y limpia el mensaje antes de gastar tokens. La segunda es el agente, que hace el ciclo de *tool-calling* con Gemini (el modelo decide qué herramienta llamar y el código la ejecuta) y después una llamada corta para generar el JSON con el esquema `AgentAnswer`. La tercera son las herramientas, que son funciones de Python puras sobre los datos del juego cargados en memoria, por lo que no necesitan base de datos ni red y responden en milisegundos.

La decisión principal de diseño es que el LLM no calcula nada. Todos los números (cantidades, dureza, drops, puntos de hambre) vienen de las herramientas, y la evaluación compara directamente contra los datos del juego. Esto hace que los errores del sistema se limiten a interpretar mal la pregunta o a copiar mal un resultado, y ambos se pueden medir.

## 2. Estrategia de despliegue

- **Empaquetado:** contenedor Docker con `src/` y `data/`, más un endpoint `POST /ask` (FastAPI) que llama a `CraftingAgent.ask()` y regresa el JSON. Los datos van dentro de la imagen (2 MB), así que cada instancia arranca sin dependencias externas aparte de Gemini.
- **Infraestructura:** Google Cloud Run (escala a cero cuando no hay tráfico, cobra por uso y está en la misma red que la API de Gemini). La key se guarda en Secret Manager y se inyecta como variable de entorno, nunca en el código.
- **Canales:** un bot de Discord y un plugin del servidor de Minecraft (comando `/craft`) que llaman al mismo endpoint.
- **Ambientes:** *staging* con el *free tier* de Gemini para pruebas y producción con el *paid tier*, ya que en el *free tier* Google puede usar los datos para mejorar sus productos (ver sección 4 del documento de gobernanza).
- **Actualizaciones:** cuando sale una nueva versión de Minecraft se actualizan los JSON de `data/`, se corren `pytest` y `eval/evaluate.py`, y solo se despliega si la exactitud no baja respecto a la versión anterior.

## 3. Estimación de costos por token

Precios de Gemini *paid tier* (texto, por millón de tokens, consultados en diciembre de 2026 en ai.google.dev/pricing). Los tokens de salida incluyen los de razonamiento (*thinking*).

| Modelo | Entrada | Salida |
|---|---|---|
| gemini-3.5-flash-lite (el que usa el sistema) | $0.30 | $2.50 |
| gemini-3.1-flash-lite (alternativa más barata) | $0.25 | $1.50 |

Tokens por pregunta típica (2 rondas de herramientas + 1 de formato), estimados a partir del tamaño de los prompts: el *system prompt* tiene ~230 tokens, las declaraciones de las herramientas ~610, el prompt y esquema de formato ~500 y un resultado de herramienta ~80-200. Esto da **~2,700 tokens de entrada** y **~1,200 de salida** (incluyendo *thinking*). En la evaluación (22 casos, `results/eval_summary.json`) el promedio medido fue de **2,517 tokens de entrada y 238 de salida, es decir USD 0.00135 por pregunta**, unas 3 veces menos que la estimación, ya que Gemini 3.5 Flash-Lite casi no usa tokens de razonamiento. Este es el valor que usa el caso de negocio.

| Escenario | Costo por pregunta | 10,000 preguntas/mes | 100,000 preguntas/mes |
|---|---|---|---|
| gemini-3.5-flash-lite (estimado) | ~$0.0038 | ~$38 | ~$380 |
| gemini-3.5-flash-lite (medido) | $0.00135 | $13.50 | $135 |
| gemini-3.1-flash-lite | ~$0.0025 | ~$25 | ~$248 |

Cálculo para 3.5 Flash-Lite: 2,700 × 0.30 / 10⁶ + 1,200 × 2.50 / 10⁶ = $0.00081 + $0.0030 = $0.0038. La mayor parte del costo es la salida (sobre todo el *thinking*), por lo que las formas más directas de bajarlo son usar 3.1 Flash-Lite para preguntas simples, limitar el presupuesto de *thinking* en la llamada de formato (que solo copia datos) y guardar en caché las respuestas de las preguntas más comunes (las mismas 50 recetas cubren la mayoría de las dudas). Las preguntas bloqueadas por los guardrails no cuestan nada. Cloud Run, con el tráfico de los escenarios anteriores, entra casi completo en su capa gratuita.

## 4. Escalado y monitoreo

**Escalado.** Las herramientas no tienen estado y los datos están en memoria, por lo que el sistema escala horizontalmente sin cambios (más instancias de Cloud Run). El límite real es la cuota de peticiones por minuto de Gemini, que se maneja con los reintentos con *backoff* que ya existen, una cola con límite de peticiones por usuario (p. ej. 10 por minuto, para evitar abuso) y el caché mencionado arriba.

**Monitoreo.** Cada petición genera un log estructurado con la pregunta (ya sin PII), las herramientas llamadas, los tokens, la latencia, el número de reintentos, el estado (`ok`, `blocked`, `api_error`, `invalid_output`) y los *warnings* (`unknown_item`). Con eso se arma un tablero con estas alertas:

| Métrica | Umbral de alerta |
|---|---|
| Tasa de `api_error` | > 2% en 15 minutos |
| Tasa de `invalid_output` o `unknown_item` | > 1% en un día |
| Latencia p95 | > 8 s |
| Costo diario | > 150% del promedio de la semana |
| Tasa de `blocked` por prompt injection | Pico repentino (posible ataque) |

Además, cada semana se toma una muestra de 30 conversaciones reales para revisión humana con la misma rúbrica de la evaluación (utilidad y claridad), y el conjunto de prueba se vuelve a correr cada vez que cambia el modelo, el prompt o los datos.
