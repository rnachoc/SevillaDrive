"""Plantas de las macetas, gitanillas con hoja redonda y flor de cinco pétalos, y matas de hierba."""

from collections.abc import Sequence

import numpy as np

from .leaves import Leaf, Mesh, spread
from .skeleton import unit


def round_leaf() -> Leaf:
    """Hoja casi redonda, de borde ondulado y con el centro hundido."""
    turns = np.linspace(-0.42 * np.pi, 1.42 * np.pi, 11)
    reach = 0.50 + 0.045 * np.cos(turns * 7)
    rim = np.column_stack([reach * np.cos(turns), 0.5 + reach * np.sin(turns), 0.10 + 0.03 * np.sin(turns * 7)])
    points = np.vstack([[0.0, 0.42, 0.0], rim])
    return Leaf(points, tuple((0, k, k + 1) for k in range(1, len(rim))), np.clip(points[:, :2] * 0.9 + [0.5, 0.05], 0.02, 0.98))


def blossom() -> Leaf:
    """Cinco pétalos abiertos."""
    points, faces = [], []
    for k in range(5):
        turn = 2 * np.pi * k / 5
        ahead, across = np.array([np.cos(turn), np.sin(turn), 0.25]), np.array([-np.sin(turn), np.cos(turn), 0.0])
        points += [ahead * 0.06, ahead * 0.34 + across * 0.22, ahead * 0.52, ahead * 0.34 - across * 0.22]
        faces.append((4 * k, 4 * k + 1, 4 * k + 2, 4 * k + 3))
    return Leaf(np.array(points), tuple(faces), np.tile([(0.5, 0.1), (0.8, 0.6), (0.5, 0.95), (0.2, 0.6)], (5, 1)))


def blade(half: float) -> Leaf:
    """Brizna curvada que se afila hacia la punta. `half` es medio ancho, en fracciones del largo."""
    rows = [(0.0, half, 0.0), (0.45, half * 0.87, -0.05), (0.80, half * 0.53, -0.22), (1.0, 0.0, -0.42)]
    points = np.array([(s * w, y, z) for y, w, z in rows[:3] for s in (-1, 1)] + [(0.0, rows[3][0], rows[3][2])])
    faces = ((0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 6))
    return Leaf(points, faces, np.array([(0.3 if k % 2 == 0 else 0.7, 0.05 + 0.3 * (k // 2)) for k in range(6)] + [(0.5, 0.95)]))


def turf(name: str, material: str, side: float, count: int, tall: float, lean: float, half: float, seed: int) -> Mesh:
    """Hierba en un cuadro de `side` metros, algo más ancha que su hueco para que no se note la junta."""
    random = np.random.default_rng(seed)
    places = np.column_stack([random.uniform(-side / 2, side / 2, (count, 2)), np.full(count, -0.01)])
    way = random.uniform(0, 2 * np.pi, count)
    out = np.column_stack([np.cos(way), np.sin(way), np.zeros(count)])
    along = out * random.uniform(0.05, lean, count)[:, None] + [0, 0, 1.0]
    sizes = tall * random.uniform(0.45, 1.15, count)
    return spread(blade(half), places, along, -out, sizes, np.tile([0.0, 0.0, 1.0], (count, 1)), random.uniform(0.55, 1.0, count), np.full(count, 0.9), random, name, material)


def lawn() -> list[Mesh]:
    """Césped segado de 60 × 60 cm."""
    return [turf("Hierba", "HojaHierba", 0.68, 1000, 0.075, 0.9, 0.045, 3)]


def weeds() -> list[Mesh]:
    """Hierba alta y medio seca de la ribera."""
    return [turf("Hierba", "HojaHierba", 0.85, 260, 0.34, 0.75, 0.014, 5), turf("Seca", "HojaPaja", 0.85, 190, 0.46, 0.6, 0.010, 6)]


PIECES = {"Cesped": lawn, "Matojo": weeds}


def foliage(name: str, material: str, center: Sequence[float], size: Sequence[float], count: int, leaf: float, seed: int, flower: bool = False) -> Mesh:
    """Hojas o ramilletes de flores repartidos cerca de la superficie de un elipsoide."""
    random = np.random.default_rng(seed)
    heads = count // 9 if flower else count
    ways = unit(random.normal(size=(heads, 3)) + [0, 0, 0.35 if flower else 0.0])
    radius = random.uniform(0.90, 1.04, heads) if flower else random.uniform(0.15, 1.0, heads) ** 0.45 * (0.86 + 0.14 * np.sin(ways[:, 0] * 5 + ways[:, 2] * 4 + seed))
    places = np.array(center, dtype=float) + ways * radius[:, None] * np.array(size, dtype=float)
    if flower:
        ways, radius = np.repeat(ways, 9, axis=0), np.repeat(radius, 9)
        places = np.repeat(places, 9, axis=0) + random.normal(scale=leaf * 0.42, size=(len(ways), 3))
    total = len(ways)
    up = unit(ways + [0, 0, 0.5] + random.normal(scale=0.35, size=(total, 3)))
    along = np.cross(up, random.normal(size=(total, 3)))
    depth = np.clip(radius, 0, 1)
    return spread(blossom() if flower else round_leaf(), places, along, up, leaf * random.uniform(0.7, 1.2, total), ways, depth, depth * 0.3, random, name, material)
