"""Carpinterías, rejas, balcones y comercios. El origen está en el centro de la base del hueco, en el plano del muro."""

import numpy as np

from car.parts import Part, Solid, capsule, sweep

from .lamps import lantern
from .shapes import bar, block, column, part, tube

Path = np.ndarray

REVEAL_M = 0.24
GLASS_Y = 0.17


def reveal(width: float, height: float, band: float = 0.13, sill: bool = True) -> list[Part]:
    """Mochetas del hueco y recerco pintado en la fachada."""
    w, d = width / 2, REVEAL_M
    lining = [block((-w - 0.02, -w), (0, d), (0, height)), block((w, w + 0.02), (0, d), (0, height)), block((-w, w), (0, d), (height, height + 0.02)), block((-w, w), (0, d), (-0.02, 0))]
    trim = [block((-w - band, -w), (-0.035, 0.0), (0, height + band), 0.008), block((w, w + band), (-0.035, 0.0), (0, height + band), 0.008), block((-w, w), (-0.035, 0.0), (height, height + band), 0.008)]
    if sill:
        trim.append(block((-w - band - 0.04, w + band + 0.04), (-0.09, 0.02), (-0.07, 0.0), 0.012))
    return [part("Mocheta", "Jamba", *lining), part("Recerco", "Recerco", *trim)]


def leaves(width: float, z0: float, height: float, bars: int, panel: float = 0.0, y: float = GLASS_Y) -> list[Part]:
    """Dos hojas con cuarterones de vidrio y, si se pide, paneles macizos abajo."""
    w, f = width / 2, 0.055
    wood, glass = [], [block((-w + f, w - f), (y, y + 0.01), (z0 + panel, z0 + height - f))]
    for x0, x1 in ((-w, 0.0), (0.0, w)):
        wood += [block((x0, x0 + f), (y - 0.03, y + 0.03), (z0, z0 + height), 0.006), block((x1 - f, x1), (y - 0.03, y + 0.03), (z0, z0 + height), 0.006)]
        wood += [block((x0 + f, x1 - f), (y - 0.03, y + 0.03), (z, z + f), 0.006) for z in (z0, z0 + height - f)]
        wood += [block((x0 + f, x1 - f), (y - 0.016, y + 0.016), (z - 0.014, z + 0.014)) for z in np.linspace(z0 + max(panel, f), z0 + height - f, bars + 2)[1:-1]]
        if panel:
            wood += [block((x0 + f, x1 - f), (y - 0.012, y + 0.012), (z0 + f, z0 + panel)), block((x0 + f + 0.05, x1 - f - 0.05), (y - 0.026, y), (z0 + f + 0.06, z0 + panel - 0.08), 0.012),
                     block((x0 + f, x1 - f), (y - 0.03, y + 0.03), (z0 + panel - 0.03, z0 + panel + 0.03), 0.006)]
    return [part("Carpinteria", "Carpinteria", *wood), part("Vidrio", "Vidrio", *glass)]


def blind(width: float, top: float, drop: float) -> Part:
    """Persiana de lamas a medio bajar."""
    w = width / 2 - 0.02
    slats = [block((-w, w), (0.075 + 0.004 * (k % 2), 0.095), (top - (k + 1) * 0.045, top - k * 0.045 - 0.006)) for k in range(int(drop / 0.045))]
    return part("Persiana", "Persiana", *slats)


def balusters(path: np.ndarray, height: float, step: float) -> list[Solid]:
    """Barandilla de forja que sigue una línea quebrada en planta."""
    result = []
    for a, b in zip(path[:-1], path[1:]):
        length = np.linalg.norm(b - a)
        count = max(2, round(length / step))
        for t in np.linspace(0, 1, count + 1):
            p = a + (b - a) * t
            result.append(tube([(*p, 0.03), (*p, height)], 0.0075, 5))
            result.append(column([(0.004, 0.0), (0.019, 0.02), (0.019, 0.035), (0.004, 0.055)], (*p, height * 0.52), 6))
        for z, r in ((0.06, 0.010), (height - 0.11, 0.009), (height, 0.017)):
            result.append(tube([(*a, z), (*b, z)], r, 6))
    return result


def arch(width: float, height: float, steps: int = 20) -> Path:
    """Contorno (x, z) de un hueco con medio punto, del arranque izquierdo al derecho. `height` es la clave."""
    r = width / 2
    turns = np.linspace(np.pi, 0.0, steps)
    return np.vstack([[(-r, 0.0)], np.column_stack([r * np.cos(turns), height - r + r * np.sin(turns)]), [(r, 0.0)]])


def moulding(path: Path, inner: float, outer: float, y: tuple[float, float]) -> Solid:
    """Banda de sección rectangular que sigue el contorno; las distancias son hacia fuera del hueco."""
    along = np.gradient(path, axis=0)
    along[0], along[-1] = (0.0, 1.0), (0.0, -1.0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    away = np.column_stack([-along[:, 1], along[:, 0]])
    point = lambda p, n, d, depth: (p[0] + n[0] * d, depth, p[1] + n[1] * d)
    return sweep([np.array([point(p, n, inner, y[0]), point(p, n, outer, y[0]), point(p, n, outer, y[1]), point(p, n, inner, y[1])]) for p, n in zip(path, away)])


def arched_leaves(width: float, height: float, panel: float) -> list[Part]:
    """Dos hojas rectas y montante de medio punto con radios."""
    spring, y = height - width / 2, GLASS_Y
    path = arch(width, height)
    glass = sweep([np.column_stack([path[1:-1, 0], np.full(len(path) - 2, d), path[1:-1, 1]]) for d in (y, y + 0.01)])
    wood = [moulding(path, -0.055, 0.0, (y - 0.03, y + 0.03)), block((-width / 2, width / 2), (y - 0.03, y + 0.03), (spring - 0.03, spring + 0.03), 0.006)]
    wood += [bar((0.0, y, spring), (width * 0.47 * np.cos(a), y, spring + width * 0.47 * np.sin(a)), 0.026, 0.03) for a in np.radians([45, 90, 135])]
    return [*leaves(width, 0.0, spring, 2, panel), part("Montante", "Carpinteria", *wood), part("VidrioMontante", "Vidrio", glass)]


def arched_reveal(width: float, height: float) -> list[Part]:
    path = arch(width, height)
    return [part("Mocheta", "Jamba", moulding(path, 0.0, 0.02, (0.0, REVEAL_M)), block((-width / 2, width / 2), (0, REVEAL_M), (-0.02, 0.0))),
            part("Recerco", "Recerco", moulding(path, 0.0, 0.14, (-0.035, 0.0)))]


def arched_window() -> list[Part]:
    sill = [block((-0.66, 0.66), (-0.09, 0.02), (-0.07, 0.0), 0.012)]
    return [*arched_reveal(1.0, 2.2), *arched_leaves(1.0, 2.2, 0.55), part("Vierteaguas", "Recerco", *sill)]


def iron_balcony(half: float, out: float) -> list[Part]:
    """Losa volada con barandilla de forja y tornapuntas."""
    slab = [block((-half - 0.04, half + 0.04), (-out - 0.04, 0.0), (-0.09, 0.0), 0.02), block((-half + 0.02, half - 0.02), (-out + 0.02, 0.0), (-0.15, -0.09), 0.02)]
    iron = balusters(np.array([(-half, 0.0), (-half, -out), (half, -out), (half, 0.0)]), 1.0, 0.115)
    for x in (0.2 - half, half - 0.2):
        iron.append(tube([(x, -0.42 * np.sin(a), -0.15 - 0.42 * np.cos(a) * 0.9) for a in np.linspace(0, np.pi / 2, 8)], 0.014, 6))
    return [part("Losa", "Recerco", *slab), part("Barandilla", "Hierro", *iron)]


def arched_balcony() -> list[Part]:
    return [*arched_reveal(1.0, 2.45), *arched_leaves(1.0, 2.45, 0.62), *iron_balcony(0.82, 0.54)]


def tall_window() -> list[Part]:
    """Puerta balconera sin balcón propio, para los corridos."""
    return [*reveal(1.0, 2.35, sill=False), *leaves(1.0, 0.0, 2.35, 3, 0.62), blind(1.0, 2.34, 0.36)]


def long_balcony() -> list[Part]:
    """Módulo de 1 m de balcón corrido."""
    slab = [block((-0.5, 0.5), (-0.74, 0.0), (-0.12, 0.0)), block((-0.5, 0.5), (-0.68, 0.0), (-0.19, -0.12))]
    return [part("Losa", "Recerco", *slab), part("Barandilla", "Hierro", *balusters(np.array([(-0.5, -0.70), (0.5, -0.70)]), 1.0, 0.115))]


def long_balcony_end() -> list[Part]:
    """Costado del balcón corrido."""
    return [part("Barandilla", "Hierro", *balusters(np.array([(0.0, -0.70), (0.0, 0.0)]), 1.0, 0.115)), part("Losa", "Recerco", block((-0.03, 0.03), (-0.75, 0.0), (-0.12, 0.0)))]


def garage() -> list[Part]:
    """Portón de tablas de dos hojas."""
    w, h, y = 1.3, 2.5, 0.15
    wood = [block((x, x + 0.128), (y, y + 0.04), (0.0, h - 0.02), 0.005) for x in np.arange(-w, w - 0.05, 0.13)]
    wood += [block((x0, x1), (y - 0.025, y), (z, z + 0.11), 0.006) for x0, x1 in ((-w + 0.03, -0.02), (0.02, w - 0.03)) for z in (0.12, 1.2, 2.25)]
    iron = [block((x - 0.02, x + 0.02), (y - 0.045, y - 0.02), (1.02, 1.16), 0.006) for x in (-0.10, 0.10)]
    return [*reveal(2 * w, h, 0.14, sill=False), part("Porton", "Madera", *wood), part("Herrajes", "Hierro", *iron), part("Umbral", "Granito", block((-w, w), (-0.06, 0.24), (-0.4, 0.0), 0.012))]


def arched_gate() -> list[Part]:
    """Portón de paso con las hojas abiertas, bajo un arco de albero con el tímpano blanco del muro."""
    w, h, spring = 1.3, 2.4, 2.4
    ring = moulding(arch(2 * w, spring + w), 0.0, 0.22, (-0.05, 0.0))
    feet = [block((x, x + 0.22), (-0.05, 0.02), (-0.4, 0.02)) for x in (-w - 0.22, w)]
    lintel = block((-w, w), (-0.03, 0.02), (h, h + 0.10), 0.008)
    wood = [block((x, x + 0.05), (0.16, 1.02), (0.02, h - 0.03), 0.006) for x in (-w + 0.02, w - 0.07)]
    wood += [block((x, x + 0.03), (0.22, 0.96), (z, z + 0.12), 0.006) for x in (-w + 0.07, w - 0.10) for z in (0.15, 1.15, 2.1)]
    dark = [block((-w, w), (1.05, 1.10), (-0.1, h)), *(block((x, x + 0.02), (0.15, 1.05), (-0.1, h)) for x in (-w, w - 0.02)), block((-w, w), (0.15, 1.05), (h - 0.02, h))]
    return [*reveal(2 * w, h, 0.0, sill=False)[:1], part("Arco", "Recerco", ring, *feet, lintel), part("Hojas", "Madera", *wood), part("Fondo", "Hueco", *dark),
            part("Umbral", "Granito", block((-w, w), (-0.06, 1.05), (-0.4, 0.0), 0.012))]


def window() -> list[Part]:
    return [*reveal(1.0, 1.45), *leaves(1.0, 0.0, 1.45, 2), blind(1.0, 1.44, 0.45)]


def grille() -> list[Part]:
    """Ventana baja con reja volada."""
    w, h, out = 0.56, 1.95, -0.17
    iron = [tube([(x, out, -0.08), (x, out, h)], 0.0085, 6) for x in np.linspace(-w, w, 10)]
    iron += [tube([(x, y, z) for y in (out,) for x in (-w, w)], 0.011, 6) for z in (-0.08, 0.45, 1.0, 1.55, h)]
    iron += [tube([(x, 0.02, z), (x, out, z)], 0.011, 6) for x in (-w, w) for z in (-0.08, 1.0, h)]
    for x in np.linspace(-w, w, 10):
        iron.append(column([(0.004, 0.0), (0.016, 0.03), (0.003, 0.10)], (x, out, h), 6))
    for x in np.linspace(-w, w, 10)[:-1] + w / 9:
        iron += [tube([(x + 0.045 * np.cos(a), out, 1.28 + 0.045 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 10, endpoint=False)], 0.005, 5, closed=True)]
    return [*reveal(1.0, 1.75), *leaves(1.0, 0.0, 1.75, 3), part("Reja", "Hierro", *iron)]


def balcony() -> list[Part]:
    return [*tall_window(), *iron_balcony(0.82, 0.54)]


def bay_window() -> list[Part]:
    """Cierro: balcón acristalado con carpintería blanca."""
    x, y, h, f = 0.80, -0.56, 2.5, 0.05
    wood = [block((-x - 0.05, x + 0.05), (y - 0.05, 0.0), (-0.14, 0.0), 0.025), block((-x - 0.03, x + 0.03), (y - 0.03, 0.0), (0.0, 0.62), 0.01),
            block((-x - 0.07, x + 0.07), (y - 0.07, 0.0), (h - 0.12, h), 0.03), block((-x - 0.03, x + 0.03), (y - 0.03, 0.0), (h, h + 0.09), 0.03)]
    for px in np.linspace(-x, x, 5):
        wood.append(block((px - f / 2, px + f / 2), (y, y + f), (0.62, h - 0.12), 0.006))
    for px in (-x, x):
        wood.append(block((px - f / 2, px + f / 2), (y / 2 - f / 2, y / 2 + f / 2), (0.62, h - 0.12), 0.006))
    for z in (1.05, 1.95):
        wood += [block((-x, x), (y + 0.006, y + 0.04), (z - 0.016, z + 0.016)), *(block((px - 0.017, px + 0.017), (y, 0.0), (z - 0.016, z + 0.016)) for px in (-x, x))]
    for px in np.linspace(-x, x, 5)[:-1] + x / 4:
        wood.append(block((px - 0.13, px + 0.13), (y - 0.045, y), (0.10, 0.52), 0.015))
    glass = [block((-x, x), (y + 0.02, y + 0.026), (0.62, h - 0.12)), *(block((px - 0.003, px + 0.003), (y, 0.0), (0.62, h - 0.12)) for px in (-x, x))]
    return [part("Cierro", "CarpinteriaClara", *wood), part("Vidrio", "Vidrio", *glass)]


def doorway() -> list[Part]:
    w, h, y = 0.65, 2.6, 0.15
    frame = [block((-w - 0.2, -w), (-0.05, 0.02), (-0.3, h + 0.2), 0.012), block((w, w + 0.2), (-0.05, 0.02), (-0.3, h + 0.2), 0.012), block((-w, w), (-0.05, 0.02), (h, h + 0.2), 0.012),
             block((-w - 0.28, w + 0.28), (-0.12, 0.02), (h + 0.2, h + 0.28), 0.02)]
    step = [block((-w - 0.05, w + 0.05), (-0.22, 0.24), (-0.4, 0.0), 0.012)]
    wood, iron = [block((-w, w), (y + 0.02, y + 0.05), (0.0, 2.1))], []
    for x0, x1 in ((-w, -0.004), (0.004, w)):
        for z0, z1 in ((0.0, 0.12), (0.72, 0.82), (1.42, 1.52), (2.0, 2.1)):
            wood.append(block((x0, x1), (y - 0.02, y + 0.02), (z0, z1), 0.006))
        wood += [block((x, x + 0.09), (y - 0.02, y + 0.02), (0.0, 2.1), 0.006) for x in (x0, x1 - 0.09)]
        wood += [block((x0 + 0.13, x1 - 0.13), (y - 0.012, y + 0.02), (z0, z1), 0.03) for z0, z1 in ((0.17, 0.67), (0.87, 1.37), (1.57, 1.95))]
        iron.append(tube([((x0 + x1) / 2 + 0.045 * np.cos(a), y - 0.045, 1.47 + 0.045 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 12, endpoint=False)], 0.008, 6, closed=True))
    iron += [tube([(x, y, 2.12), (x, y, h)], 0.008, 6) for x in np.linspace(-w + 0.08, w - 0.08, 9)]
    glass = [block((-w, w), (y + 0.03, y + 0.036), (2.1, h))]
    return [*reveal(1.3, h, 0.0, sill=False)[:1], part("Recerco", "Recerco", *frame), part("Umbral", "Granito", *step), part("Puerta", "Madera", *wood), part("Herrajes", "Hierro", *iron), part("Vidrio", "Vidrio", *glass)]


def shop() -> list[Part]:
    w, h, y, f = 1.15, 2.6, 0.12, 0.07
    wood = [block((-w, w), (y - 0.04, y + 0.04), (h - 0.16, h), 0.01), block((-w, 0.28), (y - 0.05, y + 0.05), (0.0, 0.50), 0.01), block((-w, w), (y - 0.04, y + 0.04), (2.02, 2.09), 0.008)]
    wood += [block((x - f / 2, x + f / 2), (y - 0.04, y + 0.04), (0.0, h), 0.008) for x in (-w + f / 2, -0.44, 0.28, w - f / 2)]
    wood += [block((x0, x1), (y - 0.065, y - 0.04), (0.10, 0.42), 0.015) for x0, x1 in ((-1.03, -0.50), (-0.37, 0.20))]
    wood += [block((0.33, 1.07), (y - 0.03, y + 0.03), (0.0, 0.32), 0.008)]
    glass = [block((-w + f, 0.26), (y, y + 0.008), (0.5, 2.02)), block((0.32, w - f), (y, y + 0.008), (0.32, 2.02)), block((-w + f, w - f), (y, y + 0.008), (2.09, h - 0.16))]
    handle = [tube([(0.40, y - 0.04, 0.95), (0.40, y - 0.09, 1.0), (0.40, y - 0.09, 1.35), (0.40, y - 0.04, 1.40)], 0.012, 6)]
    step = [block((-w, w), (-0.06, 0.24), (-0.4, 0.0), 0.012)]
    return [*reveal(2.3, h, 0.10, sill=False), part("Escaparate", "Madera", *wood), part("Vidrio", "VidrioComercio", *glass), part("Tirador", "Laton", *handle), part("Umbral", "Granito", *step)]


def awning() -> list[Part]:
    """Toldo inclinado con faldón ondulado."""
    w, out, drop = 1.25, 1.15, 0.42
    xs = np.linspace(-w, w, 61)
    rows = [np.column_stack([xs, np.full(61, -out * t), np.full(61, -drop * t - 0.05 * np.sin(np.pi * t))]) for t in np.linspace(0, 1, 7)]
    wave = np.abs(np.sin(np.linspace(0, 10 * np.pi, 61)))
    rows += [np.column_stack([xs, np.full(61, -out - 0.004), np.full(61, -drop - 0.10)]), np.column_stack([xs, np.full(61, -out - 0.004), -drop - 0.14 - 0.06 * wave])]
    top = np.vstack(rows)
    faces = [(61 * r + i, 61 * r + i + 1, 61 * (r + 1) + i + 1, 61 * (r + 1) + i) for r in range(len(rows) - 1) for i in range(60)]
    count = len(top)
    vertices = np.vstack([top, top + [0, 0.004, -0.006]])
    cloth = Part("Lona", "Lona", vertices, faces + [tuple(i + count for i in f[::-1]) for f in faces])
    iron = [tube([(x, 0.0, -0.75), (x, -out + 0.02, -drop - 0.02)], 0.011, 6) for x in (-w + 0.05, w - 0.05)]
    iron += [tube([(-w, -out + 0.01, -drop - 0.012), (w, -out + 0.01, -drop - 0.012)], 0.014, 6), block((-w, w), (-0.09, 0.0), (-0.05, 0.05), 0.015)]
    return [cloth, part("Brazos", "Hierro", *iron)]


def sign_board(material: str) -> list[Part]:
    """Tabla del rótulo; las letras las añade build_street, que es quien tiene la fuente."""
    frame = [sweep([np.column_stack([capsule(2.2 - 2 * i, 0.40 - 2 * i, 0.03)[:, 0], np.full(20, y), capsule(2.2 - 2 * i, 0.40 - 2 * i, 0.03)[:, 1] + 0.22]) for i, y in ((0.0, 0.0), (0.0, -0.035), (0.012, -0.045))])]
    return [part("Tabla", material, *frame)]


def wall_lantern() -> list[Part]:
    arm = [tube([(0, 0, 0.0), (0, -0.25, 0.10), (0, -0.55, 0.12), (0, -0.72, 0.05)], 0.014, 7), tube([(0, 0, -0.32), (0, -0.22, -0.10), (0, -0.42, 0.10)], 0.010, 6), block((-0.05, 0.05), (-0.02, 0.0), (-0.38, 0.08), 0.008)]
    return [part("Brazo", "Hierro", *arm), *lantern((0, -0.72, -0.62), 0.9)]


def flowerpot(seed: int = 3) -> list[Part]:
    from .plants import foliage
    pot = [column([(0.075, 0.0), (0.082, 0.01), (0.115, 0.19), (0.128, 0.195), (0.128, 0.235), (0.112, 0.235), (0.10, 0.18), (0.0, 0.18)], segments=18)]
    leaves_part = foliage("Hojas", "HojaMaceta", (0, 0, 0.34), (0.20, 0.17, 0.15), 330, 0.062, seed)
    flowers = foliage("Flores", "Flor", (0, 0, 0.36), (0.20, 0.17, 0.15), 110, 0.034, seed + 1, True)
    return [part("Tiesto", "Barro", *pot), leaves_part, flowers]


def eave() -> list[Part]:
    """Módulo de 1 m de alero: canecillos, tabla y tejas curvas."""
    slope = np.tan(np.radians(23))
    height = lambda y: 0.10 + (y + 0.48) * slope
    board = sweep([np.array([(x, -0.44, 0.03), (x, -0.44, 0.09), (x, 0.80, height(0.80) - 0.03), (x, 0.80, 0.03)]) for x in (-0.5, 0.5)])
    corbels = [block((x - 0.045, x + 0.045), (-0.38, 0.0), (-0.08, 0.03), 0.01) for x in (-0.25, 0.25)]
    turns = np.linspace(0, np.pi, 8)
    tiles = []
    for k in range(5):
        for cap in (True, False):
            x = -0.4 + 0.2 * k + (0.0 if cap else 0.1)
            for row in range(3 if cap else 1):
                y0, y1 = (-0.50 + row * 0.42, -0.02 + row * 0.42) if cap else (-0.46, 0.80)
                r0, r1 = (0.082, 0.070) if cap else (0.075, 0.075)
                outer = lambda r, y, lift: np.column_stack([x + r * np.cos(turns), np.full(8, y), height(y) + lift + (r * np.sin(turns) if cap else 0.055 - r * np.sin(turns))])
                thick = lambda r, y, lift: np.vstack([outer(r, y, lift), outer(r - 0.014, y, lift)[::-1]])
                tiles.append(sweep([thick(r0, y0, 0.052 if cap else 0.0), thick(r1, y1, 0.030 if cap else 0.0)]))
    return [part("Tablazon", "Jamba", board, *corbels), part("Tejas", "Teja", *tiles)]


def roof_rail() -> list[Part]:
    """Tramo de 2 m de barandilla de azotea."""
    return [part("Barandilla", "Hierro", *balusters(np.array([(-1.0, 0.0), (1.0, 0.0)]), 1.0, 0.125))]


def finial() -> list[Part]:
    """Remate de pretil: dado y perinola."""
    urn = column([(0.07, 0.16), (0.045, 0.20), (0.10, 0.28), (0.135, 0.38), (0.12, 0.46), (0.05, 0.52), (0.07, 0.56), (0.03, 0.62), (0.045, 0.67), (0.0, 0.76)], segments=14)
    return [part("Dado", "Recerco", block((-0.14, 0.14), (-0.14, 0.14), (0.0, 0.16), 0.015), urn)]
