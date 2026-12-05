# Fuente de los datos

Archivos tomados de [PrismarineJS/minecraft-data](https://github.com/PrismarineJS/minecraft-data) (licencia MIT), carpeta `data/pc/`:

| Archivo | Versión |
|---|---|
| items.json, recipes.json, blocks.json, entities.json, foods.json | 1.21.11 |
| entityLoot.json | 1.20 (la versión más reciente que lo incluye) |

`recipes.json` solo incluye recetas de mesa de crafteo, no de horno ni de mesa de herrería. El campo `saturation` de `foods.json` viene escalado (saturación del juego × 2 × puntos de hambre), por eso `game_data.py` lo divide antes de usarlo.
