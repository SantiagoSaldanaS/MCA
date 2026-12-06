# Santiago Saldaña Subías - A01708446 (05/12/2026)
# Diego Perea León - A01708350
# FastAPI backend for the Minecraft Crafting Assistant (MCA).
# Serves the POST /ask endpoint and the 2 frontend HTML prototypes.

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from dotenv import load_dotenv

load_dotenv(ROOT / '.env')

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from agent import CraftingAgent
from tools import DATA

AI_LABEL = '[Respuesta generada por IA, datos de Minecraft Java 1.21. Puede equivocarse.]'
WEB_DIR = ROOT / 'web'

app = FastAPI(
    title='Minecraft Crafting Assistant (MCA)',
    description='FastAPI backend for the Minecraft Java 1.21 Crafting Agent.',
    version='1.0.0',
)

_agent = None
_agent_error = None


def get_agent():
    global _agent, _agent_error
    if _agent is not None:
        return _agent
    try:
        load_dotenv(ROOT / '.env')
        _agent = CraftingAgent()
        _agent_error = None
        return _agent
    except Exception as exc:
        _agent_error = str(exc)
        raise HTTPException(
            status_code=503,
            detail={
                'status': 'unavailable',
                'error': f'CraftingAgent could not be initialized (check GEMINI_API_KEY): {_agent_error}',
                'ai_label': AI_LABEL,
            },
        )


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, description='Player question in Spanish or English.')


def _extract_shape(result, ans):
    # First check tool_calls for an explicit crafting shape returned by get_recipe.
    for call in reversed(result.get('tool_calls', [])):
        output = call.get('output')
        if isinstance(output, dict) and output.get('shape'):
            return output['shape']
    # Fallback: if the answer references a craftable item, look up its canonical shape.
    if ans.item and ans.answer_type in ('recipe', 'raw_materials'):
        normalized = DATA.normalize_name(ans.item)
        if normalized:
            recipe = DATA.describe_recipe(normalized, 1)
            if isinstance(recipe, dict) and recipe.get('shape'):
                return recipe['shape']
    return None


@app.post('/ask')
def ask_endpoint(req: AskRequest):
    agent = get_agent()
    result = agent.ask(req.question)
    ans = result['answer']
    shape = _extract_shape(result, ans)

    payload = {
        'status': result.get('status', 'ok'),
        'block_reason': result.get('block_reason'),
        'answer_type': ans.answer_type,
        'item': ans.item,
        'quantity': ans.quantity,
        'answer': ans.answer,
        'shape': shape,
        'materials': [m.model_dump() for m in ans.materials],
        'steps': ans.steps,
        'tool_calls': [
            {'name': c.get('name'), 'args': c.get('args', {})}
            for c in result.get('tool_calls', [])
        ],
        'warnings': result.get('warnings', []),
        'usage': result.get('usage', {'input_tokens': 0, 'output_tokens': 0}),
        'latency_s': result.get('latency_s', 0.0),
        'cached': bool(result.get('cached', False)),
        'ai_label': AI_LABEL,
    }
    return payload


def _serve_html(filename: str):
    path = WEB_DIR / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail=f'Frontend file not found: {filename}')
    return FileResponse(path, media_type='text/html; charset=utf-8')


@app.get('/')
def serve_index():
    return _serve_html('index.html')


@app.get('/v1')
@app.get('/v1a')
def serve_v1a():
    return _serve_html('v1a_parchment_bench.html')


@app.get('/v1a2')
def serve_v1a2():
    return _serve_html('v1a2_parchment_clean.html')


@app.get('/v3')
@app.get('/v3a')
def serve_v3a():
    return _serve_html('v3a_discord_classic.html')


_WEB_ASSET_MEDIA_TYPES = {
    '.js': 'application/javascript; charset=utf-8',
    '.css': 'text/css; charset=utf-8',
    '.png': 'image/png',
}


@app.get('/web/{filename}')
def serve_web_asset(filename: str):
    if Path(filename).name != filename or filename in ('.', '..'):
        raise HTTPException(status_code=400, detail='Invalid asset filename.')
    ext = Path(filename).suffix.lower()
    media_type = _WEB_ASSET_MEDIA_TYPES.get(ext)
    if not media_type:
        raise HTTPException(status_code=403, detail='Unsupported asset type.')
    path = (WEB_DIR / filename).resolve()
    if path.parent != WEB_DIR.resolve() or not path.is_file():
        raise HTTPException(status_code=404, detail=f'Web asset not found: {filename}')
    return FileResponse(path, media_type=media_type)
