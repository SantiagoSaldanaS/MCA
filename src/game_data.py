# Santiago Saldaña Subías - A01708446 (05/12/2026)
# Diego Perea León - A01708350
# Loads the real Minecraft (Java Edition 1.21.11) data from PrismarineJS/minecraft-data and implements the lookups
# that the agent tools use. Nothing in this file calls the LLM, so it can be tested offline.

import json
import math
import difflib
from pathlib import Path


# Folder where the JSON files are stored.
DATA_DIR = Path(__file__).resolve().parent.parent / 'data'

# Wood types (and other alternatives) that we avoid when there is an oak/plain option, so that the results are
# deterministic and match what most players expect (oak planks for sticks, coal for torches, etc.).
NON_DEFAULT_VARIANTS = ['cherry', 'bamboo', 'mangrove', 'warped', 'crimson', 'pale_oak', 'dark_oak', 'acacia',
                        'jungle', 'birch', 'spruce', 'charcoal', 'honey', 'brown_egg', 'blue_egg', 'rabbit_hide', 'red_sand']

# Items that we always treat as raw materials even if they have a crafting recipe. Most of them can be crafted
# back from nuggets or from a storage block, but in practice a player gets them by mining or smelting.
BASE_ITEMS = {'iron_ingot', 'gold_ingot', 'copper_ingot', 'diamond', 'emerald', 'redstone', 'lapis_lazuli', 'coal',
              'leather', 'wheat', 'slime_ball', 'string', 'quartz', 'honeycomb', 'glowstone_dust', 'amethyst_shard',
              'dried_kelp', 'bone_meal', 'snowball', 'clay_ball', 'magma_cream'}

# Corrections for known PrismarineJS 1.20 entityLoot.json stackSizeRange inaccuracies (source: Minecraft Wiki Java 1.21).
LOOT_OVERRIDES = {
    ('creeper', 'gunpowder'): (0, 2),
    ('zombie', 'rotten_flesh'): (0, 2),
}


# Function to load one of the JSON files of the data folder.
def load_json(name):

    # We open the file with utf-8 so display names with special characters do not break.
    with open(DATA_DIR / name, encoding='utf-8') as file:
        return json.load(file)


# Class that keeps all the game data in memory and answers the queries.
class GameData:

    def __init__(self):

        # We load every file once (they are small, around 2 MB in total).
        self.items = load_json('items.json')
        self.recipes = load_json('recipes.json')
        self.blocks = load_json('blocks.json')
        self.entities = load_json('entities.json')
        self.foods = load_json('foods.json')
        self.entity_loot = load_json('entityLoot.json')

        # We build dictionaries to go from id to item and from internal name to item.
        self.item_by_id = {item['id']: item for item in self.items}
        self.item_by_name = {item['name']: item for item in self.items}

        # Same for blocks, mobs and food (all of them indexed by internal name).
        self.block_by_name = {block['name']: block for block in self.blocks}
        self.entity_by_name = {entity['name']: entity for entity in self.entities}
        self.food_by_name = {food['name']: food for food in self.foods}
        self.loot_by_name = {loot['entity']: loot['drops'] for loot in self.entity_loot}

        # We map display names in lowercase ("Diamond Pickaxe") to internal names ("diamond_pickaxe").
        self.name_by_display = {item['displayName'].lower(): item['name'] for item in self.items}
        for entity in self.entities:
            self.name_by_display.setdefault(entity['displayName'].lower(), entity['name'])

    # Function to turn whatever the model sends ("Diamond Pickaxe", "diamond pickaxe", "minecraft:diamond_pickaxe")
    # into an internal name. Returns None if the name does not exist.
    def normalize_name(self, name, pool=None):

        # We use the items as the default pool of valid names.
        if pool is None:
            pool = self.item_by_name

        # We clean the text (lowercase, no namespace, spaces as underscores).
        clean = str(name).strip().lower().replace('minecraft:', '')
        underscored = clean.replace(' ', '_')

        # We check the internal name first and then the display name.
        if underscored in pool:
            return underscored
        if clean in self.name_by_display and self.name_by_display[clean] in pool:
            return self.name_by_display[clean]

        # If nothing matched we return None so the tool can suggest similar names.
        return None

    # Function to find the closest item or mob names to a query (used when the model is not sure of the name).
    def search(self, query, limit=8):

        # We prepare the query the same way as the names.
        clean = str(query).strip().lower().replace(' ', '_')

        # First we take every name that contains the query (e.g. "pickaxe" -> all pickaxes).
        names = list(self.item_by_name) + [name for name in self.entity_by_name if name not in self.item_by_name]
        contains = [name for name in names if clean in name]

        # Then we add fuzzy matches for typos ("diamnd_pickax").
        fuzzy = difflib.get_close_matches(clean, names, n=limit, cutoff=0.6)

        # We merge both lists without repeating and keep the shortest names first (they are usually the base item).
        results = sorted(set(contains), key=len)[:limit]
        for name in fuzzy:
            if name not in results and len(results) < limit:
                results.append(name)

        # We return each name with its display name and whether it is an item, a mob or both.
        output = []
        for name in results:
            kinds = []
            if name in self.item_by_name:
                kinds.append('item')
            if name in self.entity_by_name:
                kinds.append('mob/entity')
            display = self.item_by_name.get(name, self.entity_by_name.get(name, {})).get('displayName', name)
            output.append({'name': name, 'display_name': display, 'type': '/'.join(kinds)})
        return output

    # Function to get the list of ingredient ids (with repetitions) of a recipe, shaped or shapeless.
    @staticmethod
    def ingredient_ids(recipe):

        # Shapeless recipes have a flat list, shaped recipes have a grid with None in the empty slots.
        if 'ingredients' in recipe:
            return [idx for idx in recipe['ingredients'] if idx is not None]
        return [idx for row in recipe['inShape'] for idx in row if idx is not None]

    # Function to count how many of each ingredient a recipe uses (by internal name).
    def ingredient_counts(self, recipe):
        counts = {}
        for idx in self.ingredient_ids(recipe):
            name = self.item_by_id[idx]['name']
            counts[name] = counts.get(name, 0) + 1
        return counts

    # Function that gives a "penalty" to a recipe so we prefer oak/coal over other variants.
    def recipe_penalty(self, recipe):
        penalty = 0
        for name in self.ingredient_counts(recipe):
            if any(variant in name for variant in NON_DEFAULT_VARIANTS):
                penalty += 1
        return penalty

    # Function to check if a recipe is the "unpacking" of a storage block (iron_block -> 9 iron_ingot).
    # We skip these when breaking down materials because they go in the opposite direction.
    def is_unpacking(self, recipe):
        ids = self.ingredient_ids(recipe)
        return len(ids) == 1 and recipe['result']['count'] == 9

    # Function to get every crafting recipe of an item, sorted from preferred to least preferred.
    def get_recipes(self, name):
        item = self.item_by_name[name]
        recipes = self.recipes.get(str(item['id']), [])
        return sorted(recipes, key=self.recipe_penalty)

    # Function to describe the crafting recipe of an item (what the get_recipe tool returns).
    def describe_recipe(self, name, count=1):

        # We check that the item has at least one recipe (smelted items like glass do not, only crafting is covered).
        recipes = self.get_recipes(name)
        if not recipes:
            return {'item': name, 'craftable': False,
                    'note': 'No crafting table recipe. It is obtained by mining, smelting, trading or drops.'}

        # We take the preferred recipe and compute how many crafts are needed for the requested amount.
        recipe = recipes[0]
        per_craft = recipe['result']['count']
        crafts = math.ceil(count / per_craft)

        # We build the ingredient list for the full amount.
        ingredients = [{'item': ingredient, 'count': amount * crafts}
                       for ingredient, amount in self.ingredient_counts(recipe).items()]

        # If the recipe is shaped we also return the grid with names so it can be explained slot by slot.
        grid = None
        if 'inShape' in recipe:
            grid = [[self.item_by_id[idx]['name'] if idx is not None else None for idx in row]
                    for row in recipe['inShape']]

        alternative_recipes = len(recipes) - 1
        alternatives_note = (
            'Any equivalent wood/material variant can be used (default shown: oak/coal).'
            if alternative_recipes > 0 else None
        )

        return {'item': name, 'craftable': True, 'requested': count, 'produced_per_craft': per_craft,
                'crafts_needed': crafts, 'total_produced': crafts * per_craft, 'ingredients': ingredients,
                'shape': grid, 'alternative_recipes': alternative_recipes,
                'alternatives_note': alternatives_note}

    # Function to break down an item all the way to raw materials (items without a crafting recipe, e.g. logs,
    # cobblestone, coal, diamonds, ingots). It keeps track of leftovers, so 64 torches does not ask for 16 crafts
    # of sticks when one craft already gives 4.
    def raw_materials(self, name, count):

        # We prepare the totals, the surplus of each intermediate item and the list of crafting steps.
        raw = {}
        surplus = {}
        steps = {}

        # Recursive function that adds what is needed to produce "amount" of "item".
        def expand(item, amount, path):

            # We use what was left over from previous crafts first.
            available = surplus.get(item, 0)
            used = min(available, amount)
            surplus[item] = available - used
            amount -= used
            if amount == 0:
                return

            # We look for a recipe that does not unpack a block and does not create a cycle (e.g. ingot <-> nugget).
            # Items in BASE_ITEMS skip this search and go directly to the raw materials.
            chosen = None
            candidates = [] if item in BASE_ITEMS else self.get_recipes(item)
            for recipe in candidates:
                if self.is_unpacking(recipe):
                    continue
                if any(ingredient in path for ingredient in self.ingredient_counts(recipe)):
                    continue
                chosen = recipe
                break

            # If there is no valid recipe the item is a raw material.
            if chosen is None:
                raw[item] = raw.get(item, 0) + amount
                return

            # We compute the crafts needed and store the extra items as surplus.
            per_craft = chosen['result']['count']
            crafts = math.ceil(amount / per_craft)
            surplus[item] = surplus.get(item, 0) + crafts * per_craft - amount

            # We expand each ingredient (the path avoids infinite loops).
            for ingredient, quantity in self.ingredient_counts(chosen).items():
                expand(ingredient, quantity * crafts, path | {item})

            # We store the step after its ingredients, so the list is already in crafting order.
            times, _ = steps.get(item, (0, per_craft))
            steps[item] = (times + crafts, per_craft)

        # We start with the requested item.
        expand(name, count, set())

        # We return the raw totals, the steps in order and what is left over at the end.
        step_list = [{'craft': item, 'times': times, 'produces': times * per_craft}
                     for item, (times, per_craft) in steps.items()]
        leftovers = {item: amount for item, amount in surplus.items() if amount > 0}
        has_default_variant_raw = any(item in {'oak_log', 'oak_planks', 'coal'} for item in raw)
        has_alternative_recipes = any(len(self.get_recipes(item)) > 1 for item in steps)
        alternatives_note = (
            'Any equivalent wood/material variant can be used (default shown: oak/coal).'
            if has_default_variant_raw and has_alternative_recipes else None
        )

        return {'item': name, 'count': count,
                'raw_materials': [{'item': item, 'count': amount} for item, amount in sorted(raw.items())],
                'crafting_steps': step_list, 'leftovers': leftovers,
                'alternatives_note': alternatives_note}

    # Function to get the information of a block (hardness, best tools, drops).
    def block_info(self, name):
        block = self.block_by_name[name]

        # We translate the harvest tool ids to names (if a block has no list, any tool or the hand works).
        tools = [self.item_by_id[int(idx)]['name'] for idx in block.get('harvestTools', {})]
        drops = [self.item_by_id[idx]['name'] for idx in block.get('drops', []) if idx in self.item_by_id]

        return {'block': name, 'display_name': block['displayName'], 'hardness': block['hardness'],
                'blast_resistance': block['resistance'], 'diggable': block['diggable'],
                'requires_specific_tool': bool(tools), 'harvest_tools': tools, 'drops': drops,
                'light_emitted': block['emitLight']}

    # Function to get the information of a mob (type, size and drops).
    def mob_info(self, name):
        entity = self.entity_by_name[name]

        # We simplify the loot table (item, min and max amount, drop chance when available).
        drops = []
        for drop in self.loot_by_name.get(name, []):
            amount = drop.get('stackSizeRange', [None, None])
            lo, hi = LOOT_OVERRIDES.get((name, drop['item']), (amount[0], amount[-1]))
            drops.append({'item': drop['item'], 'min': lo, 'max': hi,
                          'drop_chance': drop.get('dropChance'),
                          'player_kill_only': drop.get('playerKill', False)})

        return {'mob': name, 'display_name': entity['displayName'], 'type': entity.get('type'),
                'category': entity.get('category'), 'width': entity.get('width'), 'height': entity.get('height'),
                'drops': drops}

    # Function to get the food stats of an item.
    def food_info(self, name):
        food = self.food_by_name[name]

        # The "saturation" field of minecraft-data is scaled (it equals the in-game saturation times
        # 2 x hunger points, e.g. bread gives 60.0 there and 6.0 in game), so we undo that scale.
        saturation = round(food['saturation'] / (2 * food['foodPoints']), 2)

        return {'item': name, 'display_name': food['displayName'], 'hunger_points': food['foodPoints'],
                'saturation': saturation}
