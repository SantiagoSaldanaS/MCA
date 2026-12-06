# Minecraft Crafting Agent

Agente de IA generativa con *tool-calling* (Gemini) que responde preguntas de Minecraft Java Edition 1.21 sobre recetas, materiales totales para craftear algo, bloques, mobs y comida. Todos los números salen de los datos reales del juego ([PrismarineJS/minecraft-data](https://github.com/PrismarineJS/minecraft-data)) a través de 6 herramientas, y la respuesta final es un JSON validado con pydantic.

Ejemplo (los materiales salen de las herramientas, la redacción del modelo cambia entre ejecuciones):

```
> ¿Qué tengo que juntar para hacer 4 pistones?

[Respuesta generada por IA, datos de Minecraft Java 1.21. Puede equivocarse.]
Para 4 pistones necesitas 16 de cobblestone, 4 lingotes de hierro, 4 de redstone y 3 troncos de roble.

Materiales:
  - 16 x cobblestone
  - 4 x iron_ingot
  - 3 x oak_log
  - 4 x redstone

[tools: ['calculate_raw_materials'] | tokens in/out: ... | status: ok]
```

## Requisitos

- Python 3.10 o mayor
- Una API key de Gemini (gratis en [Google AI Studio](https://aistudio.google.com/apikey))

## Cómo correrlo desde cero

```bash
# 1. Clonar e instalar
git clone https://github.com/SantiagoSaldanaS/MCA.git
cd MCA
python -m venv .venv
source .venv/bin/activate        # En Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2. Poner la API key
cp .env.example .env             # En Windows: copy .env.example .env
# Abrir .env y pegar la key en GEMINI_API_KEY

# 3. Pruebas offline (no usan la API)
python -m pytest tests -q

# 4. Usar el agente en la consola
python src/main.py               # Agregar --json para ver el JSON completo

# 5. Correr la evaluación completa (22 casos, unos 2-3 minutos)
python eval/evaluate.py
```

También se puede correr todo desde el notebook `minecraft_agent.ipynb` (local o en Colab). En Colab, la key se puede guardar en los *Secrets* con el nombre `GEMINI_API_KEY`.

Los datos del juego ya vienen en `data/`, no hace falta descargar nada más.

## Interfaz web (opcional)

Además de la consola y el notebook, hay una API con FastAPI y tres prototipos de interfaz en `web/`:

```bash
uvicorn api:app --app-dir src --reload
# Abrir http://127.0.0.1:8000 (prototipos en /v1a, /v1a2 y /v3a)
```

## Estructura

```
minecraft_agent.ipynb   Notebook principal: demo, evaluación e interpretación
src/
  game_data.py          Carga de datos y cálculos (recetas, materiales base, bloques, mobs, comida)
  tools.py              Las 6 herramientas y sus declaraciones para Gemini
  agent.py              Ciclo de tool-calling, salida estructurada y reintentos
  schemas.py            Esquema de la respuesta (AgentAnswer)
  guardrails.py         Validaciones de entrada y salida
  main.py               Interfaz de consola
  api.py                API con FastAPI (POST /ask) que sirve los prototipos de web/
eval/
  test_cases.json       Conjunto de prueba (22 casos)
  evaluate.py           Harness de evaluación (métricas automáticas + plantilla de revisión humana)
tests/
  test_offline.py       Pruebas sin API (herramientas, guardrails, reintentos, ciclo con cliente falso)
data/                   JSON de minecraft-data (ver data/SOURCE.md)
docs/
  nota_tecnica.md       Arquitectura, despliegue, costos y monitoreo
  business_case.py      Modelo financiero de la Evidencia 2 (TCO, VPN, ROI, sensibilidad)
results/                Se genera al correr la evaluación
```

## Cómo funciona

1. **Guardrails de entrada.** Se bloquean mensajes vacíos, de más de 600 caracteres o con *prompt injection*, y se borran correos y teléfonos. Esto pasa antes de llamar a la API.
2. **Ciclo de herramientas.** Gemini recibe la pregunta y las declaraciones de las herramientas, decide cuáles llamar, el código las ejecuta y le regresa los resultados. Se repite hasta que el modelo responde con texto (máximo 6 rondas).
3. **Salida estructurada.** Una segunda llamada, corta, convierte el borrador en el esquema `AgentAnswer` (JSON). Se valida con pydantic y se revisa que cada material exista en el juego.
4. **Reintentos.** Toda llamada a la API pasa por `call_with_retry()`, que reintenta errores 408/429/5xx y timeouts con *backoff* exponencial.

Herramientas: `search_items`, `get_recipe`, `calculate_raw_materials`, `get_block_info`, `get_mob_info`, `get_food_info`.

## Evaluación

Métricas automáticas: precisión en la selección de herramienta, exactitud de la respuesta (las cantidades se comparan contra lo que calculan los datos del juego), porcentaje de JSON válidos e items inventados. También se mide latencia, tokens y costo por pregunta. El criterio humano (utilidad y claridad, de 1 a 5) se llena en `results/human_review.csv`. Los resultados quedan en `results/`.

## Limitaciones

- Solo hay recetas de mesa de crafteo. Lo que se funde (vidrio, lingotes) o se hace en la mesa de herrería (equipo de netherite) se toma como materia prima.
- Cuando hay varias maderas posibles se usa roble.
- Los drops de mobs vienen de la versión 1.20 de los datos.

## Siguientes pasos

- Agregar herramientas con los datos propios de un servidor: preguntas frecuentes cargadas directamente por el equipo de soporte, comandos, rangos y recetas personalizadas de plugins. Como cada herramienta es una función con su declaración en `tools.py`, se pueden sumar sin cambiar el agente.
- Pedir en el *system prompt* que, si una herramienta regresa un error de límite, el agente solo lo explique en lugar de hacer cuentas por su lado.

## Autores

Santiago Saldaña Subías (A01708446) y Diego Perea León (A01708350).
