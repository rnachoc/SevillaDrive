"""Género de los comercios: botellas, loza, libros, fruta, pan, flores, ropa. Todo inventado y sin marcas.

Cada función devuelve sólidos con su color, apoyados en z = 0 y centrados en el origen; `at` los lleva a su sitio.
"""

from collections.abc import Sequence

import numpy as np

from car.parts import Solid, lathe, sweep

from .baking import Color, Item, outward
from .shapes import bar, block, column, moved, tube, turned

WOOD, DARK, PALE = (0.22, 0.105, 0.045), (0.07, 0.035, 0.02), (0.50, 0.36, 0.20)
WHITE, CREAM, STEEL, BLACK, GOLD = (0.78, 0.76, 0.72), (0.72, 0.62, 0.43), (0.55, 0.56, 0.58), (0.02, 0.02, 0.022), (0.62, 0.42, 0.10)
RED, BLUE, GREEN, YELLOW, PINK = (0.55, 0.03, 0.03), (0.03, 0.10, 0.42), (0.05, 0.22, 0.06), (0.75, 0.50, 0.05), (0.75, 0.28, 0.36)
Items = list[Item]


def at(items: Items, x: float, y: float, z: float, turn: float = 0.0, size: float = 1.0) -> Items:
    return [item._replace(solid=moved(turned((np.asarray(item.solid[0]) * size, item.solid[1]), turn) if turn else (np.asarray(item.solid[0]) * size, item.solid[1]), (x, y, z))) for item in items]


def thing(color: Color, *solids: Solid, gloss: float = 0.3, glow: bool = False) -> Items:
    return [Item(outward(s), color, gloss, glow) for s in solids]


def ball(center: Sequence[float], size: Sequence[float] | float, sides: int = 10, rings: int = 6) -> Solid:
    rx, ry, rz = (size,) * 3 if isinstance(size, float) else size
    turns, lifts = np.linspace(0, 2 * np.pi, sides, endpoint=False), np.linspace(-np.pi / 2 + 0.05, np.pi / 2 - 0.05, rings)
    return sweep([np.column_stack([center[0] + rx * np.cos(a) * np.cos(turns), center[1] + ry * np.cos(a) * np.sin(turns), np.full(sides, center[2] + rz * np.sin(a))]) for a in lifts])


def lying(profile: Sequence[tuple[float, float]], center: Sequence[float], sides: int = 12) -> Solid:
    """Cuerpo de revolución tumbado, con el eje en X."""
    points, faces = column(profile, segments=sides)
    return np.column_stack([points[:, 2] + center[0], points[:, 1] + center[1], -points[:, 0] + center[2]]), faces


def bottle(random: np.random.Generator) -> Items:
    glass = ((0.02, 0.07, 0.025), (0.06, 0.025, 0.01), (0.30, 0.20, 0.06), (0.42, 0.22, 0.03), (0.015, 0.018, 0.015))[random.integers(5)]
    label, cap = (CREAM, WHITE, RED, GOLD, (0.10, 0.16, 0.10))[random.integers(5)], (BLACK, RED, GOLD, (0.25, 0.02, 0.05))[random.integers(4)]
    r, h = random.uniform(0.034, 0.041), random.uniform(0.27, 0.33)
    return [*thing(glass, column([(r * 0.9, 0.0), (r, 0.01), (r, h * 0.60), (r * 0.75, h * 0.70), (0.014, h * 0.80), (0.013, h * 0.93)], segments=12), gloss=0.9), *thing(label, column([(r + 0.001, h * 0.18), (r + 0.001, h * 0.48)], segments=12)), *thing(cap, column([(0.016, h * 0.86), (0.016, h), (0.0, h)], segments=8))]


def glass_cup() -> Items:
    return thing((0.45, 0.46, 0.46), column([(0.030, 0.0), (0.030, 0.004), (0.005, 0.01), (0.005, 0.07), (0.030, 0.10), (0.036, 0.14), (0.030, 0.17)], segments=10), gloss=0.95)


def ham() -> Items:
    """Jamón colgado de la pezuña; el origen es el gancho."""
    body = column([(0.0, -0.80), (0.055, -0.78), (0.115, -0.68), (0.135, -0.56), (0.105, -0.40), (0.055, -0.27), (0.034, -0.16), (0.036, -0.10)], segments=12)
    flat = np.asarray(body[0]) * [1.0, 0.62, 1.0]
    cup = column([(0.0, -0.93), (0.035, -0.86), (0.045, -0.84)], segments=8)
    return [*thing((0.30, 0.11, 0.035), (flat, body[1]), gloss=0.55), *thing((0.62, 0.42, 0.20), ball((0.02, -0.055, -0.60), (0.07, 0.03, 0.13)), gloss=0.5), *thing(BLACK, column([(0.030, -0.10), (0.024, -0.02), (0.0, 0.0)], segments=8), tube([(0, 0, -0.05), (0, 0, 0.14)], 0.004, 5)), *thing(WHITE, cup)]


def plate(radius: float, random: np.random.Generator) -> Items:
    """Plato decorado de pie, mirando a la calle."""
    ink = (BLUE, (0.04, 0.24, 0.12), (0.55, 0.22, 0.02), BLUE)[random.integers(4)]
    axis = (0.0, -1.0, 0.0)
    disc = lambda a, b, d: lathe([(a, d - 0.006), (b, d - 0.006), (b, d + 0.004), (a, d)], (0, 0, radius), axis, 24)
    items = thing(WHITE, disc(0.0, radius, 0.0), gloss=0.9) + thing(ink, disc(radius * 0.90, radius * 1.0, 0.006), disc(radius * 0.56, radius * 0.62, 0.006), disc(0.0, radius * 0.18, 0.006), gloss=0.9)
    turns = np.linspace(0, 2 * np.pi, 8, endpoint=False)
    items += thing(ink, *(ball((radius * 0.38 * np.cos(a), -0.004, radius + radius * 0.38 * np.sin(a)), (radius * 0.10, 0.006, radius * 0.10), 8, 4) for a in turns), gloss=0.9)
    return items + thing(YELLOW if ink == BLUE else BLUE, *(ball((radius * 0.76 * np.cos(a + 0.4), -0.004, radius + radius * 0.76 * np.sin(a + 0.4)), (radius * 0.075, 0.006, radius * 0.075), 7, 4) for a in turns), gloss=0.9)


def vase(random: np.random.Generator) -> Items:
    ink = (BLUE, (0.05, 0.25, 0.13), (0.50, 0.17, 0.03))[random.integers(3)]
    h, r = random.uniform(0.18, 0.34), random.uniform(0.06, 0.09)
    rows = [(r * 0.6, 0.0), (r * 0.65, 0.02 * h), (r, 0.38 * h), (r * 0.95, 0.55 * h), (r * 0.45, 0.80 * h), (r * 0.42, 0.88 * h), (r * 0.62, h), (r * 0.5, h), (r * 0.3, 0.86 * h)]
    band = lambda a, b, w: column([(w, a * h), (w, b * h)], segments=16)
    items = thing(WHITE if random.random() < 0.7 else CREAM, column(rows, segments=16), gloss=0.9) + thing(ink, band(0.0, 0.05, r * 0.67), band(0.34, 0.39, r * 1.012), band(0.52, 0.56, r * 0.985), gloss=0.9)
    if random.random() < 0.5:
        items += thing(ink, *(tube([(side * r * 0.42, 0, 0.86 * h), (side * r * 1.25, 0, 0.80 * h), (side * r * 0.96, 0, 0.55 * h)], 0.009, 6) for side in (-1, 1)), gloss=0.9)
    return items


def books(width: float, random: np.random.Generator) -> Items:
    """Fila de libros de canto."""
    inks, items, x = (RED, BLUE, GREEN, CREAM, (0.30, 0.13, 0.04), WHITE, (0.45, 0.25, 0.04), (0.05, 0.22, 0.25), (0.28, 0.05, 0.16), BLACK), [], 0.0
    while x < width - 0.03:
        thick, high, deep = random.uniform(0.016, 0.042), random.uniform(0.19, 0.27), random.uniform(0.13, 0.17)
        ink = inks[random.integers(len(inks))]
        items += thing(ink, block((x, x + thick - 0.002), (0.0, deep), (0.0, high)), gloss=0.45)
        items += thing(GOLD if sum(ink) < 0.8 else BLACK, *(block((x + 0.004, x + thick - 0.006), (-0.0012, 0.0), (high * a, high * b)) for a, b in ((0.62, 0.80), (0.12, 0.16))))
        x += thick
    return items


def shoe(color: Color, heel: float) -> Items:
    """Zapato de tacón o plano, de perfil."""
    top = [(0.0, heel + 0.075), (0.05, heel + 0.055), (0.11, 0.05 + heel * 0.35), (0.18, 0.045), (0.235, 0.022)]
    low = [(0.0, heel), (0.05, heel * 0.95), (0.11, heel * 0.35), (0.18, 0.004), (0.24, 0.004)]
    wide = (0.026, 0.028, 0.032, 0.036, 0.016)
    rows = [np.array([(x, -w, z0), (x, w, z0), (x, w * 0.8, z1), (x, -w * 0.8, z1)]) for (x, z1), (_, z0), w in zip(top, low, wide)]
    stub = [block((0.004, 0.022), (-0.009, 0.009), (0.0, heel))] if heel > 0.03 else []
    return thing(color, sweep(rows), *stub, gloss=0.8)


def handbag(color: Color) -> Items:
    body = sweep([np.array([(-w, -d, z), (w, -d, z), (w, d, z), (-w, d, z)]) for w, d, z in ((0.15, 0.055, 0.0), (0.16, 0.06, 0.03), (0.13, 0.03, 0.21))])
    grip = tube([(0.085 * np.cos(a), 0, 0.20 + 0.12 * np.sin(a)) for a in np.linspace(0, np.pi, 11)], 0.007, 6)
    return thing(color, body, grip, gloss=0.6) + thing(GOLD, block((-0.02, 0.02), (-0.062, -0.048), (0.10, 0.125)), gloss=0.9)


def can(color: Color) -> Items:
    return thing(STEEL, column([(0.037, 0.0), (0.037, 0.11), (0.0, 0.11)], segments=12), gloss=0.8) + thing(color, column([(0.038, 0.012), (0.038, 0.098)], segments=12), gloss=0.5) + thing(CREAM, column([(0.0385, 0.04), (0.0385, 0.07)], segments=12))


def carton(size: tuple[float, float, float], color: Color, second: Color) -> Items:
    w, d, h = size
    return thing(color, block((-w / 2, w / 2), (0, d), (0, h)), gloss=0.4) + thing(second, block((-w / 2 - 0.001, w / 2 + 0.001), (-0.001, d), (h * 0.58, h * 0.78)), block((-w * 0.3, w * 0.3), (-0.002, 0.0), (h * 0.2, h * 0.42)))


def crate(color: Color, fruit: float, random: np.random.Generator, stretch: float = 1.0) -> Items:
    """Caja de fruta de 45 × 35 cm, colmada."""
    slats = [block((-0.225, 0.225), (y, y + 0.012), (z, z + 0.045)) for y in (0.0, 0.338) for z in (0.0, 0.06)] + [block((x, x + 0.012), (0.0, 0.35), (z, z + 0.045)) for x in (-0.225, 0.213) for z in (0.0, 0.06)] + [block((-0.21, 0.21), (0.012, 0.338), (0.0, 0.01))]
    items = thing(PALE, *slats)
    for layer, z in enumerate((0.05, 0.05 + fruit * 1.4)):
        inset = 0.03 + layer * fruit
        for x in np.arange(-0.21 + inset, 0.21 - inset * 0.6, fruit * 2.05 * stretch):
            for y in np.arange(inset, 0.35 - inset * 0.6, fruit * 2.05):
                tone = random.uniform(0.82, 1.12)
                items += thing(tuple(min(c * tone, 0.95) for c in color), ball((x + random.uniform(-0.006, 0.006), y + random.uniform(-0.006, 0.006), z + fruit * random.uniform(0.7, 1.1)), (fruit * stretch, fruit, fruit * 0.95), 9, 6), gloss=0.7)
    return items


def leafy(random: np.random.Generator, spread: float, height: float, count: int, color: Color, size: float) -> Items:
    """Mata de hojas con algo de grueso, que se ven por los dos lados."""
    items = []
    for _ in range(count):
        turn, lean = random.uniform(0, 2 * np.pi), random.uniform(0.25, 1.0)
        tip = np.array([np.cos(turn) * spread * lean, np.sin(turn) * spread * lean, height * (1.15 - 0.6 * lean) * random.uniform(0.8, 1.1)])
        across = np.array([-np.sin(turn), np.cos(turn), 0.0]) * size
        middle = tip * [0.6, 0.6, 0.85]
        tone = random.uniform(0.7, 1.25)
        items += thing(tuple(c * tone for c in color), sweep([np.array([p - across * w, p + across * w, p + across * w * 0.6 + [0, 0, 0.004], p - across * w * 0.6 + [0, 0, 0.004]]) for p, w in ((tip * 0.05, 0.15), (middle, 1.0), (tip, 0.10))]), gloss=0.5)
    return items


def bouquet(color: Color, random: np.random.Generator) -> Items:
    """Cubo de zinc con flores."""
    items = thing(STEEL, column([(0.085, 0.0), (0.11, 0.24), (0.115, 0.25), (0.10, 0.25), (0.09, 0.18), (0.0, 0.18)], segments=16), gloss=0.7) + at(leafy(random, 0.19, 0.30, 16, (0.05, 0.16, 0.03), 0.022), 0, 0, 0.20)
    for _ in range(20):
        turn, far = random.uniform(0, 2 * np.pi), 0.19 * np.sqrt(random.random())
        head = np.array([far * np.cos(turn), far * np.sin(turn), 0.56 - far * 0.7 + random.uniform(-0.03, 0.03)])
        tone = random.uniform(0.75, 1.2)
        items += thing((0.06, 0.18, 0.03), tube([(head[0] * 0.3, head[1] * 0.3, 0.2), tuple(head)], 0.004, 4))
        items += thing(tuple(min(c * tone, 0.95) for c in color), ball(head, (0.034, 0.034, 0.026), 8, 5), ball(head + [0, 0, 0.018], (0.020, 0.020, 0.016), 7, 4))
    return items


def pot_plant(random: np.random.Generator) -> Items:
    return thing((0.42, 0.15, 0.06), column([(0.07, 0.0), (0.095, 0.15), (0.105, 0.15), (0.105, 0.18), (0.09, 0.18), (0.085, 0.14), (0.0, 0.14)], segments=14)) + at(leafy(random, 0.20, 0.42, 26, (0.05, 0.17, 0.035), 0.030), 0, 0, 0.14)


def loaf(random: np.random.Generator) -> Items:
    crust = (0.48, 0.24, 0.07)
    return thing(crust, ball((0, 0, 0.05), (0.13, 0.075, 0.055), 12, 7)) + thing((0.68, 0.46, 0.20), *(bar((x - 0.02, -0.02, 0.099), (x + 0.02, 0.02, 0.099), 0.006, 0.05) for x in (-0.06, 0.0, 0.06)))


def baguettes(random: np.random.Generator) -> Items:
    """Canasto de mimbre con barras de pan."""
    items = thing((0.34, 0.20, 0.08), column([(0.12, 0.0), (0.15, 0.30), (0.165, 0.31), (0.14, 0.31), (0.11, 0.05), (0.0, 0.05)], segments=16), *(column([(0.125 + 0.028 * z / 0.3, z), (0.137 + 0.028 * z / 0.3, z + 0.012), (0.125 + 0.028 * z / 0.3, z + 0.024)], segments=16) for z in np.arange(0.02, 0.28, 0.035)))
    for k in range(9):
        a, lean = k * 2.4, random.uniform(0.02, 0.10)
        foot, top = np.array([0.05 * np.cos(a), 0.05 * np.sin(a), 0.08]), np.array([lean * np.cos(a) * 1.6, lean * np.sin(a) * 1.6, random.uniform(0.58, 0.68)])
        path = [foot + (top - foot) * t for t in (0.0, 0.03, 0.5, 0.95, 1.0)]
        items += thing((0.52, 0.27, 0.08), tube(path, 0.031, 9))
    return items


def croissant() -> Items:
    turns = np.linspace(0.35, np.pi - 0.35, 11)
    rows = []
    for k, a in enumerate(turns):
        r = 0.010 + 0.026 * np.sin(np.pi * k / 10) * (1.0 if k % 2 else 0.84)
        c = np.array([0.062 * np.cos(a), 0.062 * np.sin(a) - 0.04, 0.030])
        out = np.array([np.cos(a), np.sin(a), 0.0])
        rows.append(np.array([c + r * (np.cos(b) * out + np.sin(b) * np.array([0, 0, 1])) for b in np.linspace(0, 2 * np.pi, 8, endpoint=False)]))
    return thing((0.55, 0.28, 0.07), sweep(rows), gloss=0.6)


def cake(random: np.random.Generator) -> Items:
    base, top = ((0.72, 0.56, 0.36), WHITE), ((0.09, 0.035, 0.015), CREAM)
    body, dots = (base, top, (PINK, WHITE))[random.integers(3)]
    r = random.uniform(0.09, 0.12)
    items = thing(WHITE, column([(0.05, 0.0), (0.02, 0.02), (0.02, 0.07), (r + 0.03, 0.08), (r + 0.03, 0.09), (0.0, 0.09)], segments=18), gloss=0.9) + thing(body, column([(r, 0.09), (r, 0.165), (r - 0.008, 0.172), (0.0, 0.172)], segments=22), gloss=0.5)
    return items + thing(dots, *(ball((np.cos(a) * r * 0.82, np.sin(a) * r * 0.82, 0.180), (0.014, 0.014, 0.012), 7, 4) for a in np.linspace(0, 2 * np.pi, 12, endpoint=False))) + thing(RED, *(ball((np.cos(a) * r * 0.82, np.sin(a) * r * 0.82, 0.196), 0.009, 6, 4) for a in np.linspace(0, 2 * np.pi, 6, endpoint=False)), gloss=0.9)


def mannequin(dress: Color, dots: Color, random: np.random.Generator) -> Items:
    """Maniquí con vestido de volantes y lunares."""
    rows = [(0.20, 0.42), (0.215, 0.44), (0.17, 0.56), (0.20, 0.57), (0.15, 0.72), (0.175, 0.73), (0.125, 0.92), (0.095, 1.05), (0.115, 1.22), (0.130, 1.30), (0.10, 1.40), (0.045, 1.44)]
    shell = column(rows, segments=22)
    flat = (np.asarray(shell[0]) * [1.0, 0.78, 1.0], shell[1])
    items = thing(dress, flat, *(ball((side * 0.135, 0, 1.35), (0.05, 0.06, 0.075)) for side in (-1, 1)))
    items += thing((0.62, 0.45, 0.33), column([(0.042, 1.43), (0.040, 1.50), (0.0, 1.50)], segments=12)) + thing(DARK, column([(0.15, 0.0), (0.15, 0.02), (0.02, 0.03), (0.02, 0.43), (0.0, 0.43)], segments=14))
    for z, r in ((0.50, 0.194), (0.63, 0.183), (0.80, 0.157), (0.98, 0.113), (1.14, 0.108), (1.25, 0.122)):
        items += thing(dots, *(ball((r * np.cos(a), 0.78 * r * np.sin(a), z), (0.016, 0.016, 0.016), 6, 4) for a in np.arange(np.pi + 0.25, 2 * np.pi, 0.42)))
    return items


def garment(color: Color) -> Items:
    """Camisa en percha; el origen es la barra."""
    rows = [np.array([(-w, -d, z), (w, -d, z), (w, d, z), (-w, d, z)]) for w, d, z in ((0.17, 0.022, -0.78), (0.165, 0.028, -0.45), (0.19, 0.035, -0.18), (0.055, 0.02, -0.08))]
    return thing(color, sweep(rows), *(bar((side * 0.17, 0, -0.16), (side * 0.27, 0, -0.42), 0.09, 0.05) for side in (-1, 1))) + thing(STEEL, tube([(0, 0, -0.08), (0.0, 0, -0.03), (0.02, 0, 0.0), (0.0, 0, 0.015)], 0.003, 5))


def cloth_roll(color: Color) -> Items:
    return thing(color, column([(0.05, 0.0), (0.055, 0.004), (0.055, 0.70), (0.05, 0.704)], segments=12)) + thing(PALE, column([(0.018, -0.02), (0.018, 0.73), (0.0, 0.73)], segments=8))


def folded(color: Color, second: Color) -> Items:
    return [i for k in range(5) for i in thing(color if k % 2 else second, block((-0.15, 0.15), (0.0, 0.24), (k * 0.032, k * 0.032 + 0.028), 0.010))]


def fan(color: Color, dots: Color) -> Items:
    """Abanico abierto contra la pared; el origen es el clavillo."""
    turns = np.linspace(0.12, np.pi - 0.12, 19)
    arc = lambda r, y: [(r * np.cos(a), y, r * np.sin(a)) for a in turns]
    cloth = sweep([np.array([(0.13 * np.cos(a), y, 0.13 * np.sin(a)), (0.26 * np.cos(a), y, 0.26 * np.sin(a)), (0.26 * np.cos(a), y + 0.003, 0.26 * np.sin(a)), (0.13 * np.cos(a), y + 0.003, 0.13 * np.sin(a))]) for a, y in zip(turns, np.where(np.arange(19) % 2, -0.012, 0.0))])
    items = thing(color, cloth, gloss=0.5) + thing(DARK, *(bar((0, -0.004, 0), (0.25 * np.cos(a), -0.004, 0.25 * np.sin(a)), 0.007, 0.003) for a in turns[::2]), tube(arc(0.26, -0.006), 0.003, 4), gloss=0.6)
    return items + thing(dots, *(ball((0.195 * np.cos(a), -0.014, 0.195 * np.sin(a)), (0.018, 0.004, 0.018), 7, 4) for a in turns[2:-2:3]))


def guitar() -> Items:
    """Guitarra española de pie."""
    outline = [(0.0, 0.0), (0.12, 0.012), (0.175, 0.08), (0.18, 0.16), (0.14, 0.24), (0.115, 0.29), (0.135, 0.37), (0.125, 0.44), (0.05, 0.48)]
    rim = np.array(outline + [(-x, z) for x, z in reversed(outline[1:])])
    shape = lambda k, y: np.column_stack([rim[:, 0] * k, np.full(len(rim), y), (rim[:, 1] - 0.24) * k + 0.24])
    items = thing((0.62, 0.33, 0.09), sweep([shape(0.985, -0.002), shape(0.985, 0.0)]), gloss=0.8) + thing((0.17, 0.055, 0.02), sweep([shape(1.0, 0.0), shape(1.0, 0.09)]), gloss=0.8)
    items += thing(BLACK, lathe([(0.0, 0.002), (0.043, 0.002), (0.043, 0.004), (0.0, 0.004)], (0, 0, 0.31), (0, -1, 0), 20), block((-0.028, 0.028), (-0.012, 0.0), (0.38, 0.86)))
    return items + thing(DARK, block((-0.035, 0.035), (-0.012, 0.012), (0.86, 1.02), 0.006), block((-0.08, 0.08), (-0.010, 0.0), (0.12, 0.145))) + thing(CREAM, *(tube([(x, -0.015, 0.13), (x, -0.015, 0.95)], 0.0012, 4) for x in np.linspace(-0.020, 0.020, 6)))


def teddy(color: Color) -> Items:
    body = [ball((0, 0, 0.12), (0.085, 0.075, 0.105)), ball((0, -0.005, 0.27), 0.070), *(ball((s * 0.055, 0, 0.33), 0.026, 8, 5) for s in (-1, 1)), *(ball((s * 0.095, -0.03, 0.16), (0.035, 0.035, 0.06), 8, 5) for s in (-1, 1)), *(ball((s * 0.06, -0.08, 0.04), (0.04, 0.065, 0.04), 8, 5) for s in (-1, 1))]
    return thing(color, *body) + thing(CREAM, ball((0, -0.062, 0.255), (0.032, 0.024, 0.026), 8, 5)) + thing(BLACK, ball((0, -0.085, 0.262), 0.009, 6, 4), *(ball((s * 0.026, -0.064, 0.288), 0.007, 6, 4) for s in (-1, 1)), gloss=0.9)


def bust(chain: Color) -> Items:
    """Busto de joyería con collar."""
    body = column([(0.092, 0.0), (0.108, 0.02), (0.122, 0.085), (0.112, 0.125), (0.070, 0.152), (0.050, 0.172), (0.046, 0.215), (0.0, 0.218)], segments=20)
    drop = [(x, -0.030 - 0.034 * (1 - (x / 0.066) ** 2), 0.168 - 0.092 * (1 - (x / 0.066) ** 2)) for x in np.linspace(-0.066, 0.066, 13)]
    beads = [ball(point, 0.0075 + 0.005 * (1 - abs(point[0]) / 0.066), 6, 4) for point in drop]
    return thing((0.012, 0.010, 0.016), (np.asarray(body[0]) * [1, 0.5, 1], body[1]), gloss=0.0) + thing(chain, *beads, ball((0, -0.068, 0.058), (0.013, 0.008, 0.017), 8, 6), gloss=1.0)


def spectacles(color: Color) -> Items:
    rims = [tube([(s * 0.034 + 0.026 * np.cos(a), 0, 0.022 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 14, endpoint=False)], 0.0032, 5, True) for s in (-1, 1)]
    return thing(color, *rims, tube([(-0.009, 0, 0.004), (0, -0.002, 0.009), (0.009, 0, 0.004)], 0.003, 5), *(tube([(s * 0.06, 0, 0.006), (s * 0.063, 0.10, 0.0)], 0.0025, 4) for s in (-1, 1)), gloss=0.9)


def paint_tin(color: Color) -> Items:
    return thing(STEEL, column([(0.085, 0.0), (0.085, 0.19), (0.078, 0.195), (0.0, 0.195)], segments=16), tube([(0.086 * np.cos(a), 0, 0.17 + 0.07 * np.sin(a)) for a in np.linspace(0, np.pi, 9)], 0.003, 4), gloss=0.8) + thing(color, column([(0.0862, 0.02), (0.0862, 0.16)], segments=16), gloss=0.5)


def hammer() -> Items:
    return thing(WOOD, column([(0.013, 0.0), (0.016, 0.03), (0.011, 0.28), (0.0, 0.28)], segments=8)) + thing(STEEL, block((-0.055, 0.035), (-0.014, 0.014), (0.275, 0.31), 0.004), bar((0.03, 0, 0.292), (0.09, 0, 0.275), 0.022, 0.018), gloss=0.8)


def saw() -> Items:
    return thing(STEEL, sweep([np.array([(0.0, y, 0.0), (0.38, y, 0.04), (0.38, y, 0.09), (0.0, y, 0.13)]) for y in (0.0, 0.003)]), gloss=0.8) + thing(WOOD, block((-0.11, 0.01), (-0.012, 0.014), (0.0, 0.035), 0.008), block((-0.11, 0.01), (-0.012, 0.014), (0.095, 0.13), 0.008), block((-0.12, -0.085), (-0.012, 0.014), (0.0, 0.13), 0.008))


def spanner(length: float) -> Items:
    return thing(STEEL, block((-0.008, 0.008), (-0.003, 0.003), (0.0, length)), tube([(0.016 * np.cos(a), 0, length + 0.012 + 0.016 * np.sin(a)) for a in np.linspace(-0.9, np.pi + 0.9, 12)], 0.006, 5), tube([(0.013 * np.cos(a), 0, -0.012 + 0.013 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 10, endpoint=False)], 0.005, 5, True), gloss=0.9)


def cone(scoops: Sequence[Color], size: float = 1.0) -> Items:
    items = thing((0.62, 0.36, 0.12), column([(0.004, 0.0), (0.050, 0.18), (0.054, 0.18), (0.054, 0.20), (0.0, 0.20)], segments=14)) + [i for k, color in enumerate(scoops) for i in thing(color, ball((0, 0, 0.225 + 0.062 * k), 0.056 - 0.004 * k, 12, 7))]
    return at(items, 0, 0, 0, 0.0, size)


def tap() -> Items:
    """Grifo de cerveza de columna."""
    return thing(GOLD, column([(0.06, 0.0), (0.06, 0.02), (0.035, 0.04), (0.035, 0.34), (0.05, 0.36), (0.05, 0.40), (0.02, 0.44), (0.0, 0.44)], segments=16), tube([(0, 0, 0.32), (0, -0.09, 0.33), (0, -0.12, 0.27)], 0.012, 7), gloss=1.0) + thing(BLACK, tube([(0, -0.07, 0.33), (0, -0.075, 0.45)], 0.012, 7), gloss=0.7)


def stool() -> Items:
    return thing(WOOD, column([(0.16, 0.70), (0.17, 0.72), (0.16, 0.745), (0.0, 0.745)], segments=18), gloss=0.5) + thing(DARK, *(tube([(0.11 * np.cos(a), 0.11 * np.sin(a), 0.71), (0.17 * np.cos(a), 0.17 * np.sin(a), 0.0)], 0.014, 6) for a in np.arange(4) * np.pi / 2 + 0.78), tube([(0.145 * np.cos(a), 0.145 * np.sin(a), 0.28) for a in np.linspace(0, 2 * np.pi, 14, endpoint=False)], 0.008, 5, True))


def salon_chair() -> Items:
    return thing((0.10, 0.02, 0.025), block((-0.24, 0.24), (-0.22, 0.22), (0.46, 0.58), 0.04), block((-0.22, 0.22), (0.16, 0.26), (0.58, 1.05), 0.04), gloss=0.7) + thing(STEEL, column([(0.24, 0.0), (0.22, 0.03), (0.035, 0.05), (0.035, 0.47), (0.0, 0.47)], segments=18), *(tube([(s * 0.26, -0.18, 0.72), (s * 0.27, 0.18, 0.72), (s * 0.24, 0.20, 0.50)], 0.018, 7) for s in (-1, 1)), gloss=0.9)
