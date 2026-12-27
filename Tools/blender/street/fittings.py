"""Lo que cuelga de una fachada con el uso: bajantes, persianas, cables, aparatos de aire, jardineras y antenas.

El origen está en el plano del muro, con Y negativa hacia la calle.
"""

import numpy as np

from car.parts import Part, sweep

from .shapes import block, column, part, tube

RAIL_M = 1.0


def downpipe() -> list[Part]:
    """Tramo de 1 m de bajante, con su manguito y su abrazadera."""
    pipe = [column([(0.040, 0.0), (0.040, 0.93), (0.047, 0.935), (0.047, 0.995), (0.040, 1.0)], (0.0, -0.065, 0.0), 14)]
    clamp = [column([(0.044, 0.45), (0.046, 0.452), (0.046, 0.478), (0.044, 0.48)], (0.0, -0.065, 0.0), 14), block((-0.012, 0.012), (-0.03, 0.0), (0.45, 0.48))]
    return [part("Tubo", "Zinc", *pipe), part("Abrazadera", "Hierro", *clamp)]


def downpipe_foot() -> list[Part]:
    """Guardacaños de fundición, a la altura de la acera."""
    guard = [column([(0.058, 0.0), (0.058, 1.75), (0.066, 1.76), (0.066, 1.82), (0.044, 1.84)], (0.0, -0.068, 0.0), 16)]
    guard += [column([(0.060, z), (0.068, z + 0.012), (0.068, z + 0.045), (0.060, z + 0.057)], (0.0, -0.068, 0.0), 16) for z in (0.25, 1.0)]
    return [part("Guardacanos", "Hierro", *guard)]


def roll_blind() -> list[Part]:
    """Persiana de cadenilla echada sobre la baranda del balcón."""
    top, fall = np.array([0.0, -0.06, 2.30]), np.array([0.0, -0.62, 1.06])
    path = [top + (fall - top) * t + [0, -0.05 * np.sin(np.pi * t), 0] for t in np.linspace(0, 1, 27)] + [np.array([0.0, -0.635, 1.06 - 0.045 * k]) for k in range(1, 9)]
    slats = []
    for a, b in zip(path[:-1], path[1:]):
        along = (b - a) / np.linalg.norm(b - a)
        out = np.cross([1.0, 0.0, 0.0], along) * 0.005
        gap = along * 0.003
        section = lambda x: np.array([[x, *(p)] for p in ((a + gap - out)[1:], (b - gap - out)[1:], (b - gap + out)[1:], (a + gap + out)[1:])])
        slats.append(sweep([section(-0.50), section(0.50)]))
    roll = [tube([(-0.51, *path[-1][1:]), (0.51, *path[-1][1:])], 0.028, 10)]
    cords = [tube([(x, p[1] - 0.008, p[2]) for p in path[::3]], 0.003, 4) for x in (-0.36, 0.36)]
    return [part("Lamas", "Carpinteria", *slats, *roll), part("Cadenilla", "Hierro", *cords)]


def shutters() -> list[Part]:
    """Contraventanas de lamas abiertas contra el muro, para la ventana de 1 × 1,45 m."""
    wood, iron = [], []
    for side in (-1, 1):
        x0, x1 = sorted((side * 0.66, side * 1.16))
        wood += [block((x, x + 0.05), (-0.055, -0.02), (0.0, 1.45), 0.004) for x in (x0, x1 - 0.05)]
        wood += [block((x0 + 0.05, x1 - 0.05), (-0.055, -0.02), (z, z + 0.07), 0.004) for z in (0.0, 0.69, 1.38)]
        for z in [*np.arange(0.085, 0.67, 0.042), *np.arange(0.775, 1.36, 0.042)]:
            wood.append(sweep([np.array([(x, -0.052, z), (x, -0.046, z - 0.004), (x, -0.024, z + 0.034), (x, -0.030, z + 0.038)]) for x in (x0 + 0.05, x1 - 0.05)]))
        iron += [block((side * 0.63 - 0.03, side * 0.63 + 0.03), (-0.06, -0.05), (z, z + 0.03)) for z in (0.22, 1.18)]
    return [part("Contraventana", "Carpinteria", *wood), part("Bisagras", "Hierro", *iron)]


def air_unit() -> list[Part]:
    """Unidad exterior de aire acondicionado sobre escuadras."""
    x, z = 0.40, 0.56
    case = [block((-x, x), (-0.36, -0.08), (0.0, z), 0.018)]
    turns = np.linspace(0, 2 * np.pi, 28, endpoint=False)
    ring = lambda r, y: np.column_stack([-0.10 + r * np.cos(turns), np.full(28, y), z / 2 + r * np.sin(turns)])
    dark = [sweep([ring(0.225, -0.362), ring(0.225, -0.358)])]
    guard = [tube(ring(r, -0.372), 0.0035, 4, closed=True) for r in np.linspace(0.05, 0.225, 6)]
    guard += [tube([(-0.10 + 0.03 * np.cos(a), -0.374, z / 2 + 0.03 * np.sin(a)), (-0.10 + 0.23 * np.cos(a), -0.366, z / 2 + 0.23 * np.sin(a))], 0.0035, 4) for a in np.linspace(0, 2 * np.pi, 8, endpoint=False)]
    guard += [block((0.19, 0.36), (-0.365, -0.355), (k, k + 0.012)) for k in np.arange(0.10, 0.48, 0.03)]
    iron = [block((sx - 0.015, sx + 0.015), (-0.40, 0.0), (-0.035, 0.0)) for sx in (-0.30, 0.30)] + [block((sx - 0.015, sx + 0.015), (-0.02, 0.0), (-0.35, 0.0)) for sx in (-0.30, 0.30)]
    iron += [tube([(sx, -0.36, -0.03), (sx, -0.01, -0.32)], 0.010, 5) for sx in (-0.30, 0.30)]
    pipes = [tube([(0.38, -0.12, 0.12), (0.47, -0.10, 0.10), (0.49, -0.03, 0.22), (0.49, -0.02, 0.60), (0.49, 0.02, 0.66)], 0.020, 7)]
    return [part("Carcasa", "Chapa", *case), part("Hueco", "Sombra", *dark), part("Rejilla", "Chapa", *guard), part("Escuadras", "Zinc", *iron), part("Tuberia", "Chapa", *pipes)]


def cables() -> list[Part]:
    """Módulo de 2 m de cables grapados a la fachada."""
    xs = np.linspace(-1.0, 1.0, 9)
    lines = [tube([(x, -0.018 - 0.006 * k, 0.030 * k - (0.020 + 0.012 * k) * np.cos(np.pi * x / 2)) for x in xs], radius, 5) for k, radius in enumerate((0.011, 0.007, 0.008))]
    return [part("Cables", "Goma", *lines), part("Grapas", "Hierro", *(block((x - 0.012, x + 0.012), (-0.045, 0.0), (-0.015, 0.085)) for x in (-0.99, 0.99)))]


def planter(seed: int = 9) -> list[Part]:
    """Jardinera de barro colgada por fuera de la baranda, con gitanillas que caen."""
    from .plants import foliage

    z = RAIL_M - 0.16
    box = block((-0.33, 0.33), (-0.80, -0.63), (z, z + 0.17), 0.018)
    hooks = [tube([(x, -0.55, RAIL_M + 0.02), (x, -0.63, RAIL_M + 0.015), (x, -0.64, z + 0.02), (x, -0.80, z - 0.012)], 0.006, 5) for x in (-0.24, 0.24)]
    green = foliage("Hojas", "HojaMaceta", (0, -0.74, z + 0.16), (0.36, 0.14, 0.17), 520, 0.058, seed)
    trail = foliage("Caidas", "HojaMaceta", (0, -0.83, z - 0.02), (0.32, 0.06, 0.20), 230, 0.050, seed + 1)
    flowers = foliage("Flores", "Flor", (0, -0.78, z + 0.14), (0.37, 0.14, 0.18), 230, 0.034, seed + 2, True)
    return [part("Cajon", "Barro", box), part("Ganchos", "Hierro", *hooks), green, trail, flowers]


def aerial() -> list[Part]:
    """Antena de televisión en su mástil."""
    metal = [tube([(0, 0, 0), (0, 0, 2.6)], 0.018, 7), tube([(-0.55, 0, 2.45), (0.60, 0, 2.45)], 0.010, 6)]
    metal += [tube([(x, -w, 2.45), (x, w, 2.45)], 0.005, 4) for x, w in zip(np.linspace(-0.50, 0.58, 11), np.linspace(0.32, 0.16, 11))]
    metal += [tube([(-0.55, -0.25, 2.45 + s * 0.02), (-0.62, -0.25, 2.45 + s * 0.28), (-0.62, 0.25, 2.45 + s * 0.28), (-0.55, 0.25, 2.45 + s * 0.02)], 0.006, 4) for s in (-1, 1)]
    return [part("Antena", "Aluminio", *metal)]


def chimney() -> list[Part]:
    """Chimenea encalada con caperuza de tejas."""
    body = [block((-0.28, 0.28), (-0.22, 0.22), (0.0, 1.25), 0.01), block((-0.33, 0.33), (-0.27, 0.27), (1.25, 1.33), 0.015)]
    legs = [block((x - 0.05, x + 0.05), (y - 0.05, y + 0.05), (1.33, 1.55)) for x in (-0.23, 0.23) for y in (-0.17, 0.17)]
    cap = [sweep([np.array([(x, -0.34, 1.55), (x, 0.0, 1.78), (x, 0.34, 1.55), (x, 0.30, 1.55), (x, 0.0, 1.74), (x, -0.30, 1.55)]) for x in (-0.38, 0.38)])]
    return [part("Fuste", "Jamba", *body, *legs), part("Caperuza", "Teja", *cap)]


def street_number() -> list[Part]:
    """Azulejo del número y portero automático, junto al portal."""
    return [part("Azulejo", "Azulejo", block((-0.08, 0.08), (-0.012, 0.0), (1.95, 2.11), 0.003)), part("Portero", "Laton", block((-0.055, 0.055), (-0.018, 0.0), (1.28, 1.50), 0.006)),
            part("Botones", "Sombra", *(block((-0.03, 0.03), (-0.022, -0.017), (z, z + 0.014)) for z in (1.31, 1.34, 1.37)))]


PIECES = {
    "Bajante": downpipe, "Guardacanos": downpipe_foot, "Alicantina": roll_blind, "Contraventana": shutters, "Aire": air_unit, "Cables": cables, "Jardinera": planter,
    "Antena": aerial, "Chimenea": chimney, "Numero": street_number,
}
