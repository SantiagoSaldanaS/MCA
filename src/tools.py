# Santiago Saldaña Subías - A01708446 (05/12/2026)
# Diego Perea León - A01708350
# Tools that the agent can call. Each tool validates its arguments, uses GameData and returns a dictionary that is sent
# back to the model as the function response. Errors are also returned as dictionaries (with suggestions) instead of
# raising, so the model can correct itself (e.g. by searching the right name).

from google.genai import types

from game_data import GameData


# Maximum amount of items that can be requested in one call (a guardrail against absurd numbers like 10^12).
MAX_COUNT = 10000

# We load the game data once when the module is imported.
DATA = GameData()


# Function to validate the "count" argument. Returns the integer or an error message.
def validate_count(count):

    # The model sometimes sends counts as floats or strings ("64"), so we try to convert them.
    try:
        value = int(float(count))
    except (TypeError, ValueError):
        return None, f'count must be a number, received {count!r}.'

    # We only allow reasonable amounts.
    if value < 1 or value > MAX_COUNT:
        return None, f'count must be between 1 and {MAX_COUNT}.'
    return value, None


# Function to build the error that is returned when a name does not exist.
def unknown_name(name):
    suggestions = [result['name'] for result in DATA.search(name, limit=5)]
    return {'error': f'"{name}" was not found in the game data.', 'suggestions': suggestions}


# Tool 1: search item or mob names.
def search_items(query):

    # We reject empty queries.
    if not str(query).strip():
        return {'error': 'The query is empty.'}

    results = DATA.search(query)
    if not results:
        return {'error': f'No names similar to "{query}".', 'results': []}
    return {'results': results}


# Tool 2: crafting recipe of an item (one level, i.e. the direct ingredients).
def get_recipe(item, count=1):

    # We validate the name and the amount.
    name = DATA.normalize_name(item)
    if name is None:
        return unknown_name(item)
    value, error = validate_count(count)
    if error:
        return {'error': error}

    return DATA.describe_recipe(name, value)


# Tool 3: total raw materials (recursive breakdown) to craft an amount of an item.
def calculate_raw_materials(item, count=1):

    # We validate the name and the amount.
    name = DATA.normalize_name(item)
    if name is None:
        return unknown_name(item)
    value, error = validate_count(count)
    if error:
        return {'error': error}

    return DATA.raw_materials(name, value)


# Tool 4: information of a block.
def get_block_info(block):
    name = DATA.normalize_name(block, pool=DATA.block_by_name)
    if name is None:
        return unknown_name(block)
    return DATA.block_info(name)


# Tool 5: information of a mob.
def get_mob_info(mob):
    name = DATA.normalize_name(mob, pool=DATA.entity_by_name)
    if name is None:
        return unknown_name(mob)
    return DATA.mob_info(name)


# Tool 6: food stats of an item.
def get_food_info(item):
    name = DATA.normalize_name(item, pool=DATA.food_by_name)
    if name is None:
        return {'error': f'"{item}" is not a food item or does not exist.',
                'suggestions': [result['name'] for result in DATA.search(item, limit=5)]}
    return DATA.food_info(name)


# Dictionary used by the agent to go from the name the model calls to the Python function.
TOOL_FUNCTIONS = {
    'search_items': search_items,
    'get_recipe': get_recipe,
    'calculate_raw_materials': calculate_raw_materials,
    'get_block_info': get_block_info,
    'get_mob_info': get_mob_info,
    'get_food_info': get_food_info,
}


# Function to build a JSON schema with one or two parameters (all of our tools follow this shape).
def schema(properties, required):
    return {'type': 'object', 'properties': properties, 'required': required}


# Declarations that are sent to Gemini so it knows which tools exist and what arguments they take.
NAME_DESCRIPTION = 'Internal Minecraft name in English (e.g. "diamond_pickaxe") or display name ("Diamond Pickaxe").'
TOOL_DECLARATIONS = [
    types.FunctionDeclaration(
        name='search_items',
        description='Searches item, block or mob names similar to a query. Use it when you are not sure of the exact '
                    'internal name or the user wrote it in Spanish or with typos.',
        parameters_json_schema=schema({'query': {'type': 'string', 'description': 'Text to search, in English.'}},
                                      ['query'])),
    types.FunctionDeclaration(
        name='get_recipe',
        description='Returns the crafting table recipe of an item: direct ingredients for the requested amount, '
                    'the 3x3 shape and how many crafts are needed.',
        parameters_json_schema=schema({'item': {'type': 'string', 'description': NAME_DESCRIPTION},
                                       'count': {'type': 'integer', 'description': 'Amount wanted (default 1).'}},
                                      ['item'])),
    types.FunctionDeclaration(
        name='calculate_raw_materials',
        description='Breaks an item down recursively to raw materials (logs, cobblestone, ingots, diamonds, etc.) '
                    'for a given amount, with the crafting steps in order and the leftovers. Use it whenever the user '
                    'asks how much of something they need to gather.',
        parameters_json_schema=schema({'item': {'type': 'string', 'description': NAME_DESCRIPTION},
                                       'count': {'type': 'integer', 'description': 'Amount wanted (default 1).'}},
                                      ['item'])),
    types.FunctionDeclaration(
        name='get_block_info',
        description='Returns hardness, blast resistance, the tools that can harvest it and the drops of a block.',
        parameters_json_schema=schema({'block': {'type': 'string', 'description': NAME_DESCRIPTION}}, ['block'])),
    types.FunctionDeclaration(
        name='get_mob_info',
        description='Returns the type (hostile, passive, etc.), size and drops of a mob.',
        parameters_json_schema=schema({'mob': {'type': 'string', 'description': 'Internal mob name, e.g. "creeper".'}},
                                      ['mob'])),
    types.FunctionDeclaration(
        name='get_food_info',
        description='Returns the hunger points and saturation of a food item.',
        parameters_json_schema=schema({'item': {'type': 'string', 'description': NAME_DESCRIPTION}}, ['item'])),
]


# Function to run a tool by name. Any unexpected error is turned into a message for the model.
def run_tool(name, args):

    # We check that the tool exists (the model could invent one).
    if name not in TOOL_FUNCTIONS:
        return {'error': f'Unknown tool "{name}". Available tools: {list(TOOL_FUNCTIONS)}.'}

    # We call it with the arguments the model sent. A wrong argument name raises TypeError.
    try:
        return TOOL_FUNCTIONS[name](**(args or {}))
    except TypeError as error:
        return {'error': f'Invalid arguments for {name}: {error}'}
