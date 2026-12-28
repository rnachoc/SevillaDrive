"""Interiores de los comercios: habitación, muebles, género y luz, vistos desde la calle a través del escaparate.

El origen es el centro del hueco en el plano de la fachada; la habitación queda detrás, en Y positiva. Todo es inventado.
"""

from collections.abc import Callable
from functools import partial
from typing import NamedTuple

import numpy as np

from car.parts import Array, Solid, sweep

from . import goods
from .baking import Color, Item, Light, bake
from .goods import BLACK, BLUE, CREAM, DARK, GOLD, GREEN, PALE, PINK, RED, STEEL, WHITE, WOOD, YELLOW, Items, at, thing
from .leaves import Mesh
from .shapes import block, column, tube

HALF_M, FRONT_M, HIGH_M = 1.36, 0.20, 2.72
# Fondo de la habitación entera y de la que solo tiene escaparate y estantería.
BACK_M, SHALLOW_M = 2.45, 1.10
STAGE_M, STAGE_Z = (0.24, 0.74), 0.46
# El escaparate queda a la izquierda de la puerta.
WINDOW_M = (-1.06, 0.22)
CLOTHS: tuple[Color, ...] = (RED, BLUE, (0.05, 0.30, 0.28), CREAM, PINK, (0.35, 0.10, 0.32), YELLOW, GREEN, WHITE, (0.60, 0.22, 0.05))
Random = np.random.Generator
Maker = Callable[[Random], Items]


class Shop(NamedTuple):
    """Qué enseña un comercio: acabados, género de cada sitio y si tiene mostrador."""

    shelf: Maker | None
    stage: Maker
    extra: Maker | None = None
    wall: Color = (0.60, 0.54, 0.43)
    dado: Color | None = None
    floor: tuple[Color, Color] = ((0.42, 0.36, 0.28), (0.36, 0.30, 0.23))
    wood: Color = WOOD
    levels: tuple[float, ...] = (0.95, 1.32, 1.69, 2.06)
    counter: Color | None = WOOD
    power: float = 0.62


def panel(origin: tuple[float, float, float], u: tuple[float, float, float], v: tuple[float, float, float], cells: tuple[int, int], color: Color, gloss: float = 0.1) -> Items:
    """Paño dividido en cuadros, para que la luz tenga dónde variar. Mira hacia u × v."""
    a, b = np.meshgrid(np.linspace(0, 1, cells[0] + 1), np.linspace(0, 1, cells[1] + 1), indexing="ij")
    points = np.array(origin) + a.reshape(-1, 1) * np.array(u) + b.reshape(-1, 1) * np.array(v)
    row = cells[1] + 1
    faces = [(i * row + j, (i + 1) * row + j, (i + 1) * row + j + 1, i * row + j + 1) for i in range(cells[0]) for j in range(cells[1])]
    return [Item((points, faces), color, gloss)]


def plank(x: tuple[float, float], y: tuple[float, float], z: tuple[float, float]) -> Solid:
    """Tabla a lo largo de X, partida cada 20 cm."""
    count = max(int((x[1] - x[0]) / 0.2), 1) + 1
    return sweep([np.array([(u, y[0], z[0]), (u, y[1], z[0]), (u, y[1], z[1]), (u, y[0], z[1])]) for u in np.linspace(*x, count)])


def shell(shop: Shop, back: float) -> Items:
    """Suelo de losas, paredes, zócalo y techo con sus focos."""
    wide, deep = 2 * HALF_M, back - FRONT_M
    items = panel((-HALF_M, back, 0), (wide, 0, 0), (0, 0, HIGH_M), (12, 12), shop.wall)
    items += panel((-HALF_M, FRONT_M, 0), (0, deep, 0), (0, 0, HIGH_M), (10, 12), shop.wall) + panel((HALF_M, back, 0), (0, -deep, 0), (0, 0, HIGH_M), (10, 12), shop.wall)
    items += panel((-HALF_M, FRONT_M, HIGH_M), (0, deep, 0), (wide, 0, 0), (9, 10), (0.66, 0.64, 0.58))
    side = wide / 8
    for i in range(8):
        for y in np.arange(FRONT_M - 0.04, back, side):
            items += panel((-HALF_M + i * side, y, 0.004), (side - 0.006, 0, 0), (0, min(side - 0.006, back - y), 0), (1, 1), shop.floor[(i + round((y - FRONT_M) / side)) % 2], 0.6)
    if shop.dado:
        tiles = [shop.dado, tuple(c * 0.72 for c in shop.dado)]
        for k in range(18):
            items += thing(tiles[k % 2], block((-HALF_M + k * wide / 18, -HALF_M + (k + 1) * wide / 18 - 0.004), (back - 0.012, back), (0.0, 1.05)), gloss=0.9)
        items += thing(tuple(c * 0.5 for c in shop.dado), plank((-HALF_M, HALF_M), (back - 0.03, back), (1.05, 1.10)), gloss=0.9)
    for x, y, _ in spots(back):
        items += thing((1.0, 0.86, 0.66), column([(0.0, HIGH_M - 0.03), (0.055, HIGH_M - 0.03), (0.055, HIGH_M - 0.02), (0.0, HIGH_M - 0.02)], (x, y, 0), 12), glow=True)
        items += thing(WHITE, column([(0.060, HIGH_M - 0.035), (0.078, HIGH_M - 0.035), (0.078, HIGH_M), (0.060, HIGH_M)], (x, y, 0), 12))
    return items


def spots(back: float) -> list[tuple[float, float, float]]:
    return [(x, y, HIGH_M - 0.10) for x, y in ((-0.75, 0.52), (0.62, 0.62), (-0.60, 1.65), (0.65, 1.65)) if y < back]


def shelving(shop: Shop, random: Random, back: float) -> Items:
    """Estantería de la pared del fondo, con el género de cada balda."""
    if shop.shelf is None:
        return []
    front, x0, x1 = back - 0.30, -HALF_M + 0.06, HALF_M - 0.06
    low = shop.levels[0] - 0.12
    items = thing(shop.wood, *(block((x - 0.018, x + 0.018), (front, back), (low, shop.levels[-1] + 0.42)) for x in np.linspace(x0, x1, 4)), plank((x0 - 0.02, x1 + 0.02), (front - 0.03, back), (shop.levels[-1] + 0.40, shop.levels[-1] + 0.46)))
    for level in shop.levels:
        items += thing(shop.wood, plank((x0, x1), (front, back), (level - 0.024, level)))
        items += at(shop.shelf(random), 0, front + 0.06, level)
    return items


def desk(color: Color, random: Random) -> Items:
    """Mostrador con encimera, a la derecha y al fondo, donde se ve por la puerta."""
    x0, x1, y0, y1 = 0.02, HALF_M - 0.02, 1.30, 1.72
    items = thing(color, plank((x0, x1), (y0, y1), (0.08, 0.98)), *(block((x, x + 0.30), (y0 - 0.018, y0), (0.20, 0.86), 0.012) for x in np.arange(x0 + 0.05, x1 - 0.3, 0.33)), gloss=0.4)
    items += thing((0.55, 0.52, 0.47), plank((x0 - 0.04, x1), (y0 - 0.05, y1 + 0.02), (0.98, 1.02)), gloss=0.9)
    till = thing(BLACK, block((-0.15, 0.15), (-0.14, 0.14), (0.0, 0.10), 0.012), block((-0.13, 0.13), (0.02, 0.05), (0.13, 0.33), 0.008), gloss=0.7) + thing((0.20, 0.34, 0.42), block((-0.115, 0.115), (0.016, 0.02), (0.15, 0.31)), glow=True)
    return items + at(till, 1.08, 1.50, 1.02, 14)


def stage(shop: Shop, random: Random) -> Items:
    """Tarima del escaparate."""
    x0, x1 = WINDOW_M
    items = thing(shop.wood, plank((x0 - 0.22, x1 + 0.03), STAGE_M, (STAGE_Z - 0.03, STAGE_Z)), plank((x0 - 0.22, x1 + 0.03), (STAGE_M[0], STAGE_M[0] + 0.03), (0.0, STAGE_Z - 0.03)))
    return items + at(shop.stage(random), (x0 + x1) / 2, STAGE_M[0] + 0.03, STAGE_Z)


def spread(makers: Callable[[int], Items], width: float, gap: float, random: Random, y: float = 0.0, jitter: float = 0.01) -> Items:
    """Repite un artículo a lo largo de una balda."""
    count = max(int(width / gap), 1)
    return [item for k in range(count) for item in at(makers(k), (k - (count - 1) / 2) * gap + random.uniform(-jitter, jitter), y, 0.0)]


SHELF_W = 2 * HALF_M - 0.20
STAGE_W = WINDOW_M[1] - WINDOW_M[0]


def pick(random: Random, colors: tuple[Color, ...]) -> Color:
    return colors[random.integers(len(colors))]


def steps(levels: tuple[tuple[float, float], ...], color: Color) -> Items:
    """Gradas del escaparate: (fondo, altura)."""
    return thing(color, *(plank((-STAGE_W / 2, STAGE_W / 2), (y, y + 0.15), (0.0, z)) for y, z in levels if z > 0))


# --- Bares -----------------------------------------------------------------
def bottles(random: Random) -> Items:
    return spread(lambda _: goods.bottle(random), SHELF_W, 0.105, random, 0.08) + spread(lambda _: goods.bottle(random), SHELF_W, 0.115, random, 0.17)


def bar_stage(random: Random) -> Items:
    """Mesa alta con vinos y copas, tras el cristal."""
    row = spread(lambda k: goods.bottle(random) if k % 3 else goods.glass_cup(), STAGE_W, 0.11, random, 0.10)
    barrel = thing((0.27, 0.13, 0.05), goods.lying([(0.13, -0.24), (0.165, -0.12), (0.175, 0.0), (0.165, 0.12), (0.13, 0.24)], (0, 0, 0.18), 18)) + thing(BLACK, *(goods.lying([(0.168, x), (0.172, x + 0.015), (0.168, x + 0.03)], (0, 0, 0.18), 18) for x in (-0.14, 0.11)))
    shelf = thing(WOOD, plank((-0.66, 0.64), (-0.02, 0.44), (0.44, 0.49)))
    return shelf + at(row, 0, 0, 0.49) + at(barrel, -0.25, 0.30, 0.49) + at(goods.pot_plant(random), 0.42, 0.30, 0.49)


def bar_extra(random: Random) -> Items:
    items = [i for k in range(6) for i in at(goods.ham(), 0.12 + 0.21 * k, 1.34, 2.55, random.uniform(-25, 25))]
    items += thing(DARK, tube([(0.0, 1.34, 2.68), (1.32, 1.34, 2.68)], 0.014, 6))
    return items + at(goods.tap(), 0.42, 1.46, 1.02) + at(goods.stool(), 0.28, 1.02, 0.0) + at(goods.stool(), 0.80, 1.02, 0.0)


def cafe_stage(random: Random) -> Items:
    return steps(((0.18, 0.14),), PALE) + spread(lambda k: goods.cake(random), STAGE_W, 0.32, random, 0.09) + at(spread(lambda k: goods.croissant(), STAGE_W, 0.15, random), 0, 0.26, 0.14)


def cafe_extra(random: Random) -> Items:
    machine = thing(STEEL, block((-0.32, 0.32), (-0.20, 0.20), (0.05, 0.42), 0.03), gloss=1.0) + thing(BLACK, block((-0.30, 0.30), (-0.24, -0.20), (0.05, 0.09)), *(tube([(x, -0.20, 0.24), (x, -0.30, 0.22)], 0.016, 7) for x in (-0.16, 0.16))) + thing(RED, block((-0.30, 0.30), (-0.206, -0.198), (0.32, 0.39)), gloss=0.9)
    return at(machine, 0.48, 1.52, 1.02) + at(goods.stool(), 0.28, 1.02, 0.0) + at(goods.stool(), 0.80, 1.02, 0.0)


# --- Alimentación ----------------------------------------------------------
def tins(random: Random) -> Items:
    """Conservas, cajas y botellas de aceite."""
    def group(k: int) -> Items:
        color, second = pick(random, CLOTHS), pick(random, (CREAM, WHITE, YELLOW))
        if k % 3 == 0:
            return [i for x in (-0.09, 0.0, 0.09) for z in (0.0, 0.112) for i in at(goods.can(color), x, 0.09, z)]
        if k % 3 == 1:
            return [i for x in (-0.09, 0.03) for i in at(goods.carton((0.11, 0.07, random.uniform(0.19, 0.26)), color, second), x, 0.05, 0.0)]
        return [i for x in (-0.09, 0.0, 0.09) for i in at(goods.bottle(random), x, 0.09, 0.0, size=0.92)]
    return spread(group, SHELF_W, 0.30, random)


def grocer_stage(random: Random) -> Items:
    cheeses = [i for x in (-0.30, 0.0, 0.30) for k in range(2) for i in at(thing((0.62, 0.40, 0.10), column([(0.115, 0.0), (0.125, 0.02), (0.125, 0.07), (0.115, 0.09), (0.0, 0.09)], segments=20), gloss=0.5), x, 0.36, 0.14 + 0.092 * k)]
    return steps(((0.28, 0.14),), WOOD) + cheeses + spread(lambda k: goods.can(pick(random, CLOTHS)), STAGE_W, 0.095, random, 0.07) + [i for x in (-0.42, -0.14, 0.14, 0.42) for i in at(goods.ham(), x, 0.22, 2.0, random.uniform(-30, 30))]


FRUITS: tuple[tuple[Color, float, float], ...] = (((0.80, 0.30, 0.02), 0.038, 1.0), ((0.55, 0.03, 0.025), 0.036, 1.0), ((0.78, 0.62, 0.06), 0.032, 1.25), ((0.20, 0.36, 0.05), 0.036, 1.0), ((0.60, 0.05, 0.02), 0.033, 1.0), ((0.13, 0.03, 0.06), 0.028, 1.0), ((0.72, 0.42, 0.12), 0.036, 1.0), ((0.08, 0.20, 0.03), 0.034, 1.7))


def fruit_shelf(random: Random) -> Items:
    return spread(lambda k: goods.crate(*FRUITS[random.integers(len(FRUITS))][:2], random), SHELF_W, 0.47, random, -0.06)


def fruit_stage(random: Random) -> Items:
    order = random.permutation(len(FRUITS))
    place = lambda k, y, z: at(goods.crate(FRUITS[order[k]][0], FRUITS[order[k]][1], random, FRUITS[order[k]][2]), (k % 3 - 1) * 0.46, y, z)
    return thing(PALE, plank((-0.70, 0.70), (0.34, 0.46), (0.0, 0.22))) + [i for k in range(3) for i in place(k, 0.0, 0.0)] + [i for k in range(3, 6) for i in place(k, 0.34, 0.22)]


def breads(random: Random) -> Items:
    return spread(lambda _: at(goods.loaf(random), 0, 0.10, 0), SHELF_W, 0.28, random)


def bakery_stage(random: Random) -> Items:
    return at(goods.baguettes(random), -0.42, 0.20, 0.0) + at(goods.baguettes(random), 0.0, 0.24, 0.0) + [i for k in range(6) for i in at(goods.loaf(random), 0.28 + 0.24 * (k % 2), 0.10 + 0.14 * (k // 2), 0.0)] + spread(lambda k: goods.croissant(), 0.7, 0.14, random, 0.05)


def pastries(random: Random) -> Items:
    return spread(lambda k: goods.cake(random) if k % 2 else goods.carton((0.22, 0.16, 0.10), pick(random, (PINK, CREAM, WHITE)), GOLD), SHELF_W, 0.31, random, 0.10)


def pastry_stage(random: Random) -> Items:
    trays = thing(WHITE, *(plank((-0.60, 0.60), (y, y + 0.17), (z, z + 0.01)) for y, z in ((0.02, 0.02), (0.20, 0.17))), gloss=0.9)
    return steps(((0.20, 0.17), (0.36, 0.32)), CREAM) + trays + at(spread(lambda k: goods.croissant(), STAGE_W, 0.14, random), 0, 0.14, 0.03) + spread(lambda k: at(goods.croissant(), 0, 0.30, 0.18), STAGE_W, 0.14, random) + at(spread(lambda k: goods.cake(random), STAGE_W, 0.31, random), 0, 0.43, 0.32)


ICES: tuple[Color, ...] = (PINK, CREAM, (0.10, 0.04, 0.02), (0.45, 0.62, 0.30), YELLOW, (0.62, 0.18, 0.22), WHITE, (0.30, 0.50, 0.62))


def ice_stage(random: Random) -> Items:
    """Vitrina de helados y dos cucuruchos grandes."""
    items = thing(STEEL, plank((-0.64, 0.64), (0.0, 0.48), (0.0, 0.10)), gloss=0.9)
    for k in range(8):
        x, y = (k % 4 - 1.5) * 0.31, 0.12 + 0.24 * (k // 4)
        items += thing(STEEL, block((x - 0.145, x + 0.145), (y - 0.105, y + 0.105), (0.10, 0.115)), gloss=1.0) + thing(ICES[k], goods.ball((x, y, 0.13), (0.135, 0.095, 0.075), 14, 7), *(goods.ball((x + dx, y + dy, 0.185), (0.05, 0.04, 0.03), 8, 5) for dx, dy in ((-0.05, 0.02), (0.04, -0.03), (0.02, 0.04))), gloss=0.7)
    return items + at(goods.cone((PINK, CREAM), 2.9), 0.52, 0.36, 0.10)


def cones(random: Random) -> Items:
    return spread(lambda k: goods.cone((pick(random, ICES), pick(random, ICES))), SHELF_W, 0.16, random, 0.10)


# --- Casa y regalo ----------------------------------------------------------
def pottery(random: Random) -> Items:
    return spread(lambda k: goods.vase(random) if k % 2 else goods.plate(random.uniform(0.11, 0.14), random), SHELF_W, 0.23, random, 0.10)


def pottery_stage(random: Random) -> Items:
    return steps(((0.18, 0.16), (0.33, 0.34)), WOOD) + spread(lambda k: goods.vase(random), STAGE_W, 0.24, random, 0.09) + at(spread(lambda k: goods.plate(0.13, random), STAGE_W, 0.29, random), 0, 0.26, 0.16) + at(spread(lambda k: goods.vase(random), STAGE_W, 0.25, random), 0, 0.41, 0.34)


def pottery_extra(random: Random) -> Items:
    """Platos colgados en la pared izquierda, que se ve por la puerta."""
    turned = lambda k, j: at(goods.plate(0.15, random), -HALF_M + 0.03, 1.0 + 0.42 * k, 1.0 + 0.42 * j, -90)
    return [i for k in range(3) for j in range(3) for i in turned(k, j)]


def library(random: Random) -> Items:
    return at(goods.books(SHELF_W, random), -SHELF_W / 2, 0.02, 0.0)


def books_stage(random: Random) -> Items:
    facing = lambda k: at(goods.carton((0.16, 0.025, 0.23), pick(random, CLOTHS), pick(random, (CREAM, WHITE, GOLD))), 0, 0, 0)
    return steps(((0.17, 0.14), (0.33, 0.30)), WOOD) + spread(facing, STAGE_W, 0.21, random, 0.06) + at(spread(facing, STAGE_W, 0.21, random), 0, 0.22, 0.14) + at(spread(facing, STAGE_W, 0.21, random), 0, 0.38, 0.30)


def paper_stage(random: Random) -> Items:
    pencils = lambda: thing(BLUE, column([(0.04, 0.0), (0.04, 0.10), (0.036, 0.10), (0.036, 0.02), (0.0, 0.02)], segments=12)) + [i for a in range(7) for i in thing(CLOTHS[a], tube([(0.015 * np.cos(a), 0.015 * np.sin(a), 0.02), (0.045 * np.cos(a), 0.03 * np.sin(a), 0.20)], 0.0045, 6))]
    notebooks = lambda k: [i for n in range(4) for i in thing(pick(random, CLOTHS), block((-0.08, 0.08), (0.0, 0.20), (n * 0.022, n * 0.022 + 0.018)))]
    return steps(((0.28, 0.18),), PALE) + spread(notebooks, STAGE_W, 0.24, random, 0.03) + at(spread(lambda k: pencils(), STAGE_W, 0.22, random), 0, 0.33, 0.18)


def gifts(random: Random) -> Items:
    return spread(lambda k: (goods.vase(random), goods.plate(0.12, random), goods.carton((0.15, 0.10, 0.20), pick(random, CLOTHS), GOLD))[k % 3], SHELF_W, 0.24, random, 0.10)


def gifts_stage(random: Random) -> Items:
    """Vestido de flamenca, guitarra y abanicos."""
    dress = at(goods.mannequin(RED, WHITE, random), -0.40, 0.26, 0.0)
    fans = [i for k, (color, dot) in enumerate(((BLUE, WHITE), (RED, YELLOW), ((0.05, 0.28, 0.20), CREAM))) for i in at(goods.fan(color, dot), 0.42, 0.50, 0.30 + 0.36 * k)]
    fans += thing(DARK, tube([(0.42, 0.52, 0.0), (0.42, 0.52, 1.34)], 0.012, 6), column([(0.12, 0.0), (0.12, 0.015), (0.0, 0.015)], (0.42, 0.40, 0), 14))
    return dress + at(goods.guitar(), 0.06, 0.34, 0.0) + fans


def toys(random: Random) -> Items:
    return spread(lambda k: goods.teddy(pick(random, ((0.38, 0.20, 0.08), (0.62, 0.48, 0.30), PINK, WHITE))) if k % 2 else goods.carton((0.20, 0.12, 0.24), pick(random, CLOTHS), YELLOW), SHELF_W, 0.24, random, 0.12)


def toys_stage(random: Random) -> Items:
    bricks = [i for k in range(9) for i in thing(CLOTHS[k], block((-0.045 + 0.1 * (k % 3), 0.045 + 0.1 * (k % 3)), (0.05, 0.14), (0.095 * (k // 3), 0.095 * (k // 3) + 0.09), 0.008))]
    ball = thing(RED, goods.ball((0, 0, 0.13), 0.13, 18, 11), gloss=0.9) + thing(WHITE, column([(0.1315, 0.115), (0.1315, 0.145)], segments=18), gloss=0.9)
    train = [i for k in range(3) for i in at(thing(CLOTHS[k], block((-0.08, 0.08), (-0.05, 0.05), (0.05, 0.15 + 0.04 * (k == 0)), 0.01), gloss=0.8) + thing(BLACK, *(goods.ball((x, y, 0.035), (0.034, 0.010, 0.034), 12, 5) for x in (-0.05, 0.05) for y in (-0.055, 0.055))), 0.19 * k, 0.09, 0.0)]
    return at(bricks, -0.52, 0.0, 0.0) + at(train, 0.02, 0.0, 0.0) + at(goods.teddy((0.38, 0.20, 0.08)), -0.35, 0.34, 0.0, size=1.6) + at(ball, 0.10, 0.34, 0.0) + at(goods.teddy(WHITE), 0.46, 0.34, 0.0, size=1.3)


def tools(random: Random) -> Items:
    return spread(lambda k: goods.paint_tin(pick(random, CLOTHS)) if k % 2 else goods.carton((0.15, 0.10, 0.13), pick(random, (RED, BLUE, GREEN)), CREAM), SHELF_W, 0.20, random, 0.12)


def tools_stage(random: Random) -> Items:
    """Tablero de herramientas y botes de pintura."""
    board = thing((0.34, 0.24, 0.13), plank((-0.62, 0.62), (0.47, 0.49), (0.30, 1.35)))
    hung = [i for k in range(4) for i in at(goods.spanner(0.14 + 0.03 * k), -0.52 + 0.09 * k, 0.45, 0.98)] + [i for k in range(3) for i in at(goods.hammer(), 0.0 + 0.19 * k, 0.45, 0.92)] + at(goods.saw(), -0.38, 0.45, 0.55) + at(goods.saw(), 0.18, 0.45, 0.55)
    return board + hung + spread(lambda k: goods.paint_tin(CLOTHS[k]), STAGE_W, 0.21, random, 0.12)


# --- Vestir y cuidado -------------------------------------------------------
def shoes(random: Random) -> Items:
    def pair(_: int) -> Items:
        color, heel = pick(random, (BLACK, RED, (0.25, 0.10, 0.04), CREAM, BLUE, (0.40, 0.22, 0.10))), float(random.choice([0.02, 0.05, 0.075]))
        return [i for dy in (0.05, 0.14) for i in at(goods.shoe(color, heel), -0.12, dy, 0.0)]
    return spread(pair, SHELF_W, 0.32, random)


def shoes_stage(random: Random) -> Items:
    row = lambda: spread(lambda k: at(goods.shoe(pick(random, (BLACK, RED, (0.25, 0.10, 0.04), PINK, BLUE)), 0.07), -0.12, 0.05, 0.0), STAGE_W, 0.30, random)
    return steps(((0.17, 0.16), (0.33, 0.34)), WHITE) + row() + at(row(), 0, 0.19, 0.16) + at(spread(lambda k: goods.handbag(pick(random, CLOTHS)), STAGE_W, 0.38, random), 0, 0.41, 0.34)


def cloths(random: Random) -> Items:
    return spread(lambda k: goods.folded(pick(random, CLOTHS), pick(random, CLOTHS)), SHELF_W, 0.34, random)


def cloths_stage(random: Random) -> Items:
    rolls = [i for k in range(6) for i in at(goods.cloth_roll(CLOTHS[(k * 3) % 10]), 0.02 + 0.115 * k, 0.30 + 0.05 * (k % 2), 0.02, 0.0)]
    return at(goods.mannequin((0.05, 0.12, 0.30), WHITE, random), -0.38, 0.24, 0.0) + rolls + [i for k in range(2) for i in at(goods.folded(pick(random, CLOTHS), pick(random, CLOTHS)), 0.14 + 0.34 * k, 0.02, 0.0)]


def rail(random: Random) -> Items:
    """Burro con camisas junto a la pared izquierda."""
    items = thing(STEEL, tube([(-1.12, 0.95, 1.62), (-1.12, 2.0, 1.62)], 0.012, 8), gloss=0.9)
    return items + [i for k in range(9) for i in at(goods.garment(pick(random, CLOTHS)), -1.12, 1.0 + 0.11 * k, 1.60, 8)]


def remedies(random: Random) -> Items:
    return spread(lambda k: goods.carton((random.uniform(0.06, 0.10), 0.06, random.uniform(0.10, 0.20)), WHITE, pick(random, (GREEN, BLUE, RED, (0.05, 0.35, 0.40), YELLOW))), SHELF_W, 0.105, random, 0.06, 0.004) + spread(lambda k: goods.carton((0.08, 0.06, random.uniform(0.12, 0.24)), pick(random, (WHITE, CREAM)), pick(random, (GREEN, BLUE, PINK))), SHELF_W, 0.10, random, 0.15, 0.004)


def pharmacy_stage(random: Random) -> Items:
    jar = lambda k: thing(WHITE, column([(0.05, 0.0), (0.06, 0.02), (0.052, 0.15), (0.06, 0.19), (0.058, 0.20), (0.05, 0.23), (0.012, 0.26), (0.0, 0.28)], segments=16), gloss=0.9) + thing(BLUE, column([(0.0585, 0.05), (0.0565, 0.12)], segments=16), gloss=0.9)
    return steps(((0.20, 0.16), (0.36, 0.34)), WHITE) + at(remedies_row(random), 0, 0.04, 0) + at(remedies_row(random), 0, 0.24, 0.16) + at(spread(jar, STAGE_W, 0.20, random), 0, 0.43, 0.34)


def remedies_row(random: Random) -> Items:
    return spread(lambda k: goods.carton((0.10, 0.05, random.uniform(0.11, 0.18)), WHITE, pick(random, (GREEN, BLUE, (0.05, 0.35, 0.40)))), STAGE_W, 0.14, random)


FLOWERS: tuple[Color, ...] = (RED, WHITE, PINK, YELLOW, (0.40, 0.10, 0.45), (0.75, 0.30, 0.05))


def florist_shelf(random: Random) -> Items:
    return spread(lambda k: goods.pot_plant(random), SHELF_W, 0.42, random, 0.10)


def florist_stage(random: Random) -> Items:
    order = random.permutation(6)
    return thing(PALE, plank((-0.64, 0.64), (0.28, 0.48), (0.0, 0.22))) + [i for k in range(3) for i in at(goods.bouquet(FLOWERS[order[k]], random), (k - 1) * 0.42, 0.12, 0.0)] + [i for k in range(3, 6) for i in at(goods.bouquet(FLOWERS[order[k]], random), (k - 4) * 0.42 + 0.05, 0.38, 0.22)]


def jewels(random: Random) -> Items:
    return spread(lambda k: goods.bust(GOLD if k % 2 else WHITE), SHELF_W, 0.30, random, 0.10)


def jewels_stage(random: Random) -> Items:
    rings = lambda k: thing((0.16, 0.03, 0.08), block((-0.045, 0.045), (0.0, 0.09), (0.0, 0.05), 0.008)) + thing(GOLD, tube([(0.018 * np.cos(a), 0.045, 0.062 + 0.018 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 14, endpoint=False)], 0.003, 5, True), gloss=1.0) + thing(WHITE, goods.ball((0, 0.045, 0.084), 0.006, 6, 4), gloss=1.0)
    velvet = (0.05, 0.02, 0.09)
    return steps(((0.0, 0.03), (0.16, 0.14), (0.32, 0.28)), velvet) + at(spread(rings, STAGE_W, 0.13, random), 0, 0.03, 0.03) + at(spread(lambda k: goods.bust(GOLD), STAGE_W, 0.24, random), 0, 0.23, 0.14) + at(spread(lambda k: goods.bust(WHITE if k % 2 else GOLD), STAGE_W, 0.26, random), 0, 0.39, 0.28)


def glasses(random: Random) -> Items:
    return spread(lambda k: goods.spectacles(pick(random, (BLACK, (0.25, 0.10, 0.04), RED, BLUE, GOLD))), SHELF_W, 0.18, random, 0.06) + at(spread(lambda k: goods.spectacles(pick(random, (BLACK, GOLD, (0.05, 0.25, 0.22)))), SHELF_W, 0.18, random), 0, 0.06, 0.13)


def glasses_stage(random: Random) -> Items:
    heads = lambda k: thing(WHITE, column([(0.07, 0.0), (0.075, 0.01), (0.03, 0.05), (0.03, 0.13), (0.0, 0.13)], segments=14), goods.ball((0, 0, 0.23), (0.072, 0.085, 0.11), 14, 9), gloss=0.6) + at(goods.spectacles(CLOTHS[k] if k % 2 else BLACK), 0, -0.092, 0.24)
    return steps(((0.22, 0.12),), WHITE) + spread(lambda k: at(goods.spectacles(pick(random, CLOTHS)), 0, 0, 0.03), STAGE_W, 0.17, random, 0.06) + at(spread(heads, STAGE_W, 0.25, random), 0, 0.32, 0.12)


def lotions(random: Random) -> Items:
    return spread(lambda k: at(goods.bottle(random), 0, 0, 0, size=0.7) if k % 3 else goods.carton((0.08, 0.06, 0.18), pick(random, CLOTHS), WHITE), SHELF_W, 0.12, random, 0.10)


def salon_stage(random: Random) -> Items:
    heads = lambda k: thing((0.62, 0.45, 0.33), column([(0.08, 0.0), (0.04, 0.06), (0.038, 0.14), (0.0, 0.14)], segments=14), goods.ball((0, 0, 0.24), (0.072, 0.085, 0.11), 14, 9)) + thing(((0.06, 0.03, 0.015), (0.35, 0.16, 0.04), (0.20, 0.05, 0.02))[k % 3], goods.ball((0, 0.025, 0.27), (0.098, 0.095, 0.11), 14, 9), goods.ball((0, 0.05, 0.17), (0.095, 0.06, 0.12), 12, 7), gloss=0.7)
    return spread(heads, STAGE_W, 0.42, random, 0.26) + spread(lambda k: at(goods.bottle(random), 0, 0, 0, size=0.7), STAGE_W, 0.12, random, 0.06)


def salon_extra(random: Random) -> Items:
    mirror = thing((0.42, 0.46, 0.48), block((0.12, 0.62), (BACK_M - 0.03, BACK_M - 0.02), (1.0, 2.0)), block((0.74, 1.24), (BACK_M - 0.03, BACK_M - 0.02), (1.0, 2.0)), gloss=1.0) + thing(GOLD, *(tube([(x, BACK_M - 0.03, 1.0), (x + 0.5, BACK_M - 0.03, 1.0), (x + 0.5, BACK_M - 0.03, 2.0), (x, BACK_M - 0.03, 2.0)], 0.014, 6, True) for x in (0.12, 0.74)))
    return mirror + at(goods.salon_chair(), 0.36, 1.55, 0.0, 160) + at(goods.salon_chair(), 0.98, 1.55, 0.0, 200) + thing(WHITE, plank((0.06, 1.30), (BACK_M - 0.24, BACK_M), (0.86, 0.90)))


AZUL, VERDE, ALBERO = (0.05, 0.12, 0.40), (0.03, 0.20, 0.12), (0.55, 0.30, 0.05)
CHECK = ((0.55, 0.52, 0.46), (0.06, 0.055, 0.05))
MARBLE = ((0.60, 0.58, 0.54), (0.55, 0.53, 0.49))
SHOPS: dict[str, Shop] = {
    "Bar1": Shop(bottles, bar_stage, bar_extra, dado=AZUL, floor=CHECK),
    "Bar2": Shop(bottles, bar_stage, bar_extra, wall=(0.58, 0.40, 0.14), dado=VERDE, wood=DARK, counter=DARK),
    "Bar3": Shop(bottles, bar_stage, bar_extra, wall=(0.64, 0.62, 0.56), dado=ALBERO, counter=(0.12, 0.02, 0.02)),
    "Cafe": Shop(pottery, cafe_stage, cafe_extra, dado=VERDE, floor=MARBLE, levels=(1.32, 1.76)),
    "Heladeria": Shop(cones, ice_stage, None, (0.66, 0.60, 0.58), None, MARBLE, WHITE, counter=PINK, levels=(1.2, 1.62, 2.04)),
    "Ceramica": Shop(pottery, pottery_stage, pottery_extra, (0.64, 0.61, 0.54)),
    "Libreria": Shop(library, books_stage, None, wood=DARK),
    "Papeleria": Shop(library, paper_stage, None, (0.62, 0.60, 0.55), wood=PALE, counter=PALE),
    "Zapateria": Shop(shoes, shoes_stage, None, (0.62, 0.58, 0.52), None, MARBLE, PALE, levels=(0.65, 0.95, 1.25, 1.55, 1.85)),
    "Ultramarinos": Shop(tins, grocer_stage, bar_extra, dado=ALBERO, floor=CHECK),
    "Fruteria": Shop(fruit_shelf, fruit_stage, None, (0.62, 0.62, 0.55), VERDE, MARBLE, PALE, (0.70, 1.15, 1.60), GREEN),
    "Merceria": Shop(cloths, cloths_stage, rail, (0.62, 0.56, 0.50)),
    "Farmacia": Shop(remedies, pharmacy_stage, None, (0.66, 0.67, 0.65), None, MARBLE, WHITE, (0.80, 1.08, 1.36, 1.64, 1.92), WHITE),
    "Confiteria": Shop(pastries, pastry_stage, None, (0.64, 0.56, 0.48), None, MARBLE, wood=(0.45, 0.30, 0.14), counter=CREAM),
    "Floristeria": Shop(florist_shelf, florist_stage, None, (0.58, 0.60, 0.50), None, wood=PALE, levels=(0.70, 1.30, 1.90), counter=GREEN),
    "Regalos": Shop(gifts, gifts_stage, pottery_extra),
    "Joyeria": Shop(jewels, jewels_stage, None, (0.30, 0.24, 0.20), None, ((0.10, 0.05, 0.03), (0.12, 0.06, 0.04)), DARK, (1.1, 1.5, 1.9), DARK, 0.75),
    "Optica": Shop(glasses, glasses_stage, None, (0.66, 0.66, 0.64), None, MARBLE, WHITE, (0.95, 1.25, 1.55, 1.85), WHITE),
    "Peluqueria": Shop(None, salon_stage, salon_extra, (0.62, 0.56, 0.52), None, CHECK, counter=None),
    "Panaderia": Shop(breads, bakery_stage, None, (0.62, 0.52, 0.38), (0.62, 0.60, 0.54), wood=PALE, counter=PALE),
    "Ferreteria": Shop(tools, tools_stage, None, (0.52, 0.50, 0.44), wood=PALE, counter=(0.10, 0.16, 0.12)),
    "Jugueteria": Shop(toys, toys_stage, None, (0.62, 0.60, 0.48), None, wood=(0.12, 0.30, 0.42), counter=YELLOW),
}


def interior(kind: str, back: float = BACK_M) -> list[Mesh]:
    """Habitación entera, o solo escaparate y estantería si el fondo no da para mostrador."""
    shop, whole = SHOPS[kind], back == BACK_M
    random = np.random.default_rng(list(SHOPS).index(kind) + 7)
    items = shell(shop, back) + shelving(shop, random, back) + stage(shop, random)
    if shop.counter and whole:
        items += desk(shop.counter, random)
    if shop.extra and whole:
        items += shop.extra(random)
    return [bake("Interior", "Interior", items, [Light(place, shop.power) for place in spots(back)])]


PIECES: dict[str, Callable[[], list[Mesh]]] = {f"Interior{kind}": partial(interior, kind) for kind in SHOPS} | {f"Vitrina{kind}": partial(interior, kind, SHALLOW_M) for kind in SHOPS}
