"""Biblioteca de árboles de Sevilla: varias siluetas por especie, con ramas y hojas de tamaño real."""

from collections.abc import Callable, Sequence
from typing import NamedTuple

import numpy as np

from car.parts import Array

from . import leaves
from .leaves import Leaf, Mesh
from .skeleton import Skeleton, chains, crown_points, grow, relax, sprout, thicken, trunk_points, unit

Profile = Sequence[tuple[float, float]]
ROUND: Profile = ((0, 0.45), (0.2, 0.88), (0.5, 1.0), (0.8, 0.78), (1, 0.25))
WIDE: Profile = ((0, 0.25), (0.25, 0.72), (0.55, 1.0), (0.8, 0.86), (1, 0.30))
TALL: Profile = ((0, 0.40), (0.25, 0.92), (0.5, 1.0), (0.8, 0.70), (1, 0.18))
COLUMN: Profile = ((0, 0.65), (0.25, 1.0), (0.6, 0.80), (0.9, 0.35), (1, 0.05))
UMBRELLA: Profile = ((0, 0.75), (0.3, 1.0), (0.7, 0.85), (1, 0.35))


class Species(NamedTuple):
    """Medidas en metros. `fork` es la altura del tronco limpio, `droop` cuánto cuelgan las hojas y `twig` el largo de las ramillas, `twigs` por nudo."""

    height: float
    fork: float
    radius: float
    profile: Profile
    trunk: float
    leaf: Leaf
    size: float
    count: int
    bark: str
    foliage: str
    targets: int = 900
    droop: float = 0.25
    lift: float = 0.05
    lean: float = 0.10
    twigs: int = 5
    twig: float = 0.45


# Alturas de los modelos cercanas a la mediana del inventario municipal; el mapa los escala a la de cada ejemplar.
SPECIES = {
    "Naranjo": Species(4.9, 1.85, 1.50, ROUND, 0.085, leaves.oval(0.46), 0.095, 19000, "CortezaNaranjo", "HojaNaranjo", 800, 0.30, twigs=5, twig=0.42),
    "Tipuana": Species(9.0, 2.6, 4.0, WIDE, 0.17, leaves.pinnate(6, (0.30, 0.125), 0.22), 0.25, 11500, "CortezaTipuana", "HojaTipuana", 900, 0.45, 0.02, 0.35, 5, 1.05),
    "Jacaranda": Species(9.0, 2.5, 3.5, WIDE, 0.13, leaves.pinnate(9, (0.27, 0.075), 0.30), 0.36, 6500, "CortezaJacaranda", "HojaJacaranda", 700, 0.35, 0.10, 0.30, 4, 0.95),
    "Platano": Species(12.0, 3.6, 3.5, TALL, 0.19, leaves.palmate(), 0.175, 13500, "CortezaPlatano", "HojaPlatano", 1000, 0.50, 0.08, 0.15, 5, 0.85),
    "Frondoso": Species(9.0, 2.6, 2.9, TALL, 0.16, leaves.oval(0.50), 0.105, 36000, "CortezaJacaranda", "HojaFrondoso", 1000, 0.25, twigs=5, twig=0.75),
    "Arbolito": Species(4.0, 1.2, 1.45, ROUND, 0.050, leaves.oval(0.55), 0.080, 11500, "CortezaNaranjo", "HojaArbolito", 520, 0.25, 0.10, 0.12, 5, 0.42),
    "Cipres": Species(9.0, 0.5, 0.85, COLUMN, 0.12, leaves.pinnate(3, (0.42, 0.13), 0.05), 0.17, 15000, "CortezaTipuana", "HojaCipres", 1500, -0.75, 0.30, 0.02, 3, 0.32),
    "Pino": Species(9.0, 4.8, 3.1, UMBRELLA, 0.17, leaves.needles(9, 0.07), 0.18, 13000, "CortezaTipuana", "HojaPino", 800, -0.10, 0.05, 0.30, 4, 0.75),
}
VARIANTS = {"Naranjo": 3, "Tipuana": 2, "Jacaranda": 2, "Platano": 2, "Frondoso": 2, "Arbolito": 2, "Cipres": 1, "Pino": 1}
TIP_M = 0.004
TWIG_RADII_M = (0.0026, 0.0019, 0.0010)


def limb(points: Array, radii: Array, sides: int, bark_m: float = 1.0, ripple: Array | None = None) -> tuple[Array, list[tuple[int, ...]], Array, Array]:
    """Rama con coordenadas de corteza en metros. La costura se duplica para que la textura cierre."""
    ahead = unit(np.gradient(points, axis=0))
    side = np.zeros_like(ahead)
    side[0] = unit(np.cross(ahead[0], [0.31, 0.95, 0.05] if abs(ahead[0, 2]) > 0.9 else [0, 0, 1.0]))
    for k in range(1, len(points)):
        side[k] = unit(side[k - 1] - ahead[k] * np.dot(side[k - 1], ahead[k]))
    turns = np.linspace(0, 2 * np.pi, sides + 1)
    round_ = np.cos(turns)[None, :, None] * side[:, None] + np.sin(turns)[None, :, None] * np.cross(ahead, side)[:, None]
    width = radii[:, None] * (1.0 if ripple is None else ripple)
    vertices = points[:, None] + round_ * np.broadcast_to(width, (len(points), sides + 1))[:, :, None]
    length = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
    # Número entero de repeticiones alrededor, según el grosor medio.
    laps = max(round(2 * np.pi * float(radii.mean()) / bark_m * 2), 1) / 2 if radii.mean() > 0.03 else 0.25
    uv = np.stack(np.broadcast_arrays(turns[None] / (2 * np.pi) * laps, length[:, None] / bark_m), axis=2)
    row = sides + 1
    faces = [(a, a + 1, a + row + 1, a + row) for k in range(len(points) - 1) for a in range(k * row, k * row + sides)]
    return vertices.reshape(-1, 3), faces, round_.reshape(-1, 3), uv.reshape(-1, 2)


def merge(name: str, material: str, pieces: Sequence[tuple[Array, list[tuple[int, ...]], Array, Array]], sway: Sequence[Array]) -> Mesh:
    starts = np.concatenate([[0], np.cumsum([len(p[0]) for p in pieces])])
    faces = [tuple(i + int(start) for i in face) for start, piece in zip(starts, pieces) for face in piece[1]]
    vertices, normals, uv = (np.vstack([p[k] for p in pieces]) for k in (0, 2, 3))
    return Mesh(name, material, vertices, faces, normals, uv, np.column_stack([np.ones(len(vertices)), np.concatenate(sway)]))


def trunk_ripple(points: Array, radii: Array, sides: int, random: np.random.Generator) -> Array:
    """Tronco con costillas y raíces: nunca es un cilindro."""
    turns = np.linspace(0, 2 * np.pi, sides + 1)
    height = points[:, 2:3]
    phase = random.uniform(0, 2 * np.pi, 3)
    ribs = 0.055 * np.sin(3 * turns + phase[0] + height * 1.1) + 0.035 * np.sin(5 * turns + phase[1] - height * 1.7)
    roots = np.exp(-np.maximum(height, 0) / (radii[0] * 1.6)) * (0.42 + 0.22 * np.sin(4 * turns + phase[2]))
    return 1 + ribs + roots


def bark(tree: Skeleton, material: str, random: np.random.Generator) -> Mesh:
    pieces, sway = [], []
    for number, chain in enumerate(chains(tree)):
        points, radii = tree.points[chain], tree.radii[chain].copy()
        radii[0] = min(radii[0], radii[min(1, len(radii) - 1)] * 1.25)
        thick = float(radii.max())
        sides = 20 if number == 0 else 10 if thick > 0.05 else 6 if thick > 0.015 else 4 if thick > 0.003 else 3
        ripple = None
        if number == 0:
            t = np.linspace(0, len(points) - 1, len(points) * 3)
            points = np.column_stack([np.interp(t, np.arange(len(points)), points[:, k]) for k in range(3)])
            radii = np.interp(t, np.arange(len(radii)), radii)
            points[0, 2] = -0.15
            ripple = trunk_ripple(points, radii, sides, random)
        pieces.append(limb(points, radii, sides, ripple=ripple))
        sway.append(np.repeat(np.clip(1 - radii / 0.05, 0, 1) * 0.6, sides + 1))
    return merge("Tronco", material, pieces, sway)


def grow_tree(name: str, seed: int) -> list[Mesh]:
    kind = SPECIES[name]
    random = np.random.default_rng(seed)
    size = random.uniform(0.94, 1.06, 2)
    height, radius = kind.height * size[0], kind.radius * size[1]
    step = max(radius * 0.075, 0.09)
    start = trunk_points(kind.fork, step, kind.lean, random)
    targets = crown_points(kind.fork * 0.96, height, radius, kind.profile, kind.targets, random) + [*start[-1, :2], 0]
    points, parents = grow(start, targets, step, step * 9, step * 1.7, random, kind.lift)
    fixed = len(start)
    points = relax(points, parents, fixed - 1)
    middle = np.array([*start[-1, :2], (kind.fork + height) / 2])
    semi = np.array([radius, radius, (height - kind.fork) / 2])
    branches = len(points)
    points, parents = sprout(points, parents, fixed, middle, semi, kind.twigs, kind.twig, random)
    radii = np.concatenate([thicken(parents[:branches], kind.trunk * size[1], TIP_M), np.repeat(TWIG_RADII_M, (len(points) - branches) // 3)])
    tree = Skeleton(points, parents, radii)
    return [bark(tree, kind.bark, random), leaves.dress(tree, kind.leaf, kind.count, kind.size, kind.droop, middle, semi, random, kind.foliage, branches)]


def fruit(tree: list[Mesh], count: int, seed: int) -> list[Mesh]:
    """Naranjas amargas entre las hojas de fuera."""
    random = np.random.default_rng(seed)
    crown = tree[1].vertices[:: len(SPECIES["Naranjo"].leaf.points)]
    places = random.choice(crown[tree[1].extra[:: len(SPECIES["Naranjo"].leaf.points), 0] > 0.8], count) - [0, 0, 0.03]
    rings, sides = np.linspace(-np.pi / 2, np.pi / 2, 6), np.linspace(0, 2 * np.pi, 9)
    ball = np.array([(np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)) for a in rings for b in sides])
    faces = [(a, a + 1, a + 10, a + 9) for k in range(5) for a in range(k * 9, k * 9 + 8)]
    pieces = [(p + ball * random.uniform(0.031, 0.038), faces, ball, np.zeros((len(ball), 2))) for p in places]
    return [*tree, merge("Naranjas", "Naranja", pieces, [np.full(len(ball), 0.6)] * count)]


def maker(name: str, variant: int) -> Callable[[], list[Mesh]]:
    seed = 100 * (list(SPECIES).index(name) + 1) + variant
    # La naranja amarga se recoge en invierno: en junio quedan pocas.
    return lambda: fruit(grow_tree(name, seed), 14, seed) if (name, variant) == ("Naranjo", 0) else grow_tree(name, seed)


PIECES: dict[str, Callable[[], list[Mesh]]] = {f"{name}{k}": maker(name, k) for name, count in VARIANTS.items() for k in range(count)}
