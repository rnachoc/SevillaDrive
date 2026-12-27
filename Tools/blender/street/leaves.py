"""Hojas de los árboles, con la forma y el tamaño de cada especie."""

from collections.abc import Sequence
from typing import NamedTuple

import numpy as np

from car.parts import Array

from .skeleton import Skeleton, unit

# La textura sabe qué hoja es cada una por la parte entera de su coordenada.
SHADES = 16


class Mesh(NamedTuple):
    """Malla con coordenadas propias: `uv` de textura y `extra` con la posición en la copa y cuánto la mueve el viento."""

    name: str
    material: str
    vertices: Array
    faces: list[tuple[int, ...]]
    normals: Array
    uv: Array
    extra: Array


class Leaf(NamedTuple):
    """Silueta plana: X a lo ancho e Y a lo largo, en fracciones del largo de la hoja."""

    points: Array
    faces: tuple[tuple[int, ...], ...]
    uv: Array


def _leaf(points: Sequence[tuple[float, float, float]], faces: Sequence[tuple[int, ...]], width: float) -> Leaf:
    array = np.array(points, dtype=float)
    return Leaf(array, tuple(faces), np.column_stack([np.clip(array[:, 0] / width * 0.48 + 0.5, 0.02, 0.98), np.clip(array[:, 1], 0.02, 0.98)]))


def oval(width: float) -> Leaf:
    """Hoja elíptica, algo doblada por el nervio."""
    w, fold = width / 2, width * 0.16
    return _leaf([(0, 0, 0), (w * 0.86, 0.28, fold), (w * 0.80, 0.66, fold), (0, 1, -0.08), (-w * 0.80, 0.66, fold), (-w * 0.86, 0.28, fold)], [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)], w)


def palmate() -> Leaf:
    """Hoja de plátano: cinco lóbulos."""
    half = [(0.10, 0.10), (0.46, 0.18), (0.27, 0.38), (0.52, 0.66), (0.20, 0.62)]
    rim = [(x, y, 0.05 * abs(x)) for x, y in half] + [(0.0, 1.0, -0.06)] + [(-x, y, 0.05 * abs(x)) for x, y in reversed(half)]
    return _leaf([(0, 0.30, 0.0), *rim], [(0, k, k + 1) for k in range(1, len(rim))] + [(0, len(rim), 1)], 0.52)


def pinnate(pairs: int, size: tuple[float, float], bend: float) -> Leaf:
    """Hoja compuesta: `pairs` parejas de folíolos de largo y ancho `size`, en fracciones de la hoja."""
    long, wide = size
    points, faces = [], []
    for y, side in [*((0.16 + 0.78 * k / max(pairs - 1, 1), s) for k in range(pairs) for s in (-1, 1)), (0.95, 0)]:
        base = np.array([0.0, y, -bend * y**2])
        ahead = np.array([side * 0.88, 0.42 if side else 1.0, -0.12])
        ahead /= np.linalg.norm(ahead)
        across = np.array([-ahead[1], ahead[0], 0.0])
        k = len(points)
        points += [base, base + ahead * long * 0.5 + across * wide / 2, base + ahead * long, base + ahead * long * 0.5 - across * wide / 2]
        faces.append((k, k + 1, k + 2, k + 3))
    corners = np.tile([(0.5, 0.02), (0.96, 0.5), (0.5, 0.98), (0.04, 0.5)], (len(faces), 1))
    return Leaf(np.array(points), tuple(faces), corners)


def needles(count: int, width: float) -> Leaf:
    """Ramillete de acículas."""
    points, faces = [], []
    for k in range(count):
        turn = k * 2.39996
        tip = np.array([np.cos(turn) * 0.55, 0.9 - 0.25 * (k % 3), np.sin(turn) * 0.55])
        across = np.array([-np.sin(turn), 0, np.cos(turn)]) * width / 2
        points += [-across, across, tip + across * 0.4, tip - across * 0.4]
        faces.append((4 * k, 4 * k + 1, 4 * k + 2, 4 * k + 3))
    return Leaf(np.array(points), tuple(faces), np.tile([(0.3, 0.02), (0.7, 0.02), (0.6, 0.98), (0.4, 0.98)], (count, 1)))


def spread(leaf: Leaf, places: Array, along: Array, up: Array, sizes: Array, crown: Array, depth: Array, sway: Array, random: np.random.Generator, name: str, material: str) -> Mesh:
    """Copia la hoja en cada sitio. `crown` es la dirección hacia fuera de la copa: suaviza la luz del conjunto."""
    along = unit(along)
    side = unit(np.cross(along, up))
    normal = np.cross(side, along)
    x, y, z = leaf.points.T
    vertices = places[:, None] + (side[:, None] * x[None, :, None] + along[:, None] * y[None, :, None] + normal[:, None] * z[None, :, None]) * sizes[:, None, None]
    facing = np.where(np.sum(normal * crown, axis=1, keepdims=True) < 0, -normal, normal)
    normals = unit(facing[:, None] * 0.6 + side[:, None] * (np.sign(x) * 0.22)[None, :, None] + crown[:, None] * 0.55)
    shade = random.integers(0, SHADES, size=(len(places), 2))
    uv = leaf.uv[None] + shade[:, None]
    extra = np.repeat(np.column_stack([depth, sway])[:, None], len(leaf.points), axis=1)
    faces = [tuple(int(i) + k * len(leaf.points) for i in face) for k in range(len(places)) for face in leaf.faces]
    return Mesh(name, material, vertices.reshape(-1, 3), faces, normals.reshape(-1, 3), uv.reshape(-1, 2), extra.reshape(-1, 2))


def dress(tree: Skeleton, leaf: Leaf, count: int, size: float, droop: float, center: Array, crown: Array, random: np.random.Generator, material: str, fixed: int) -> Mesh:
    """Reparte las hojas por las ramillas, que empiezan en el nudo `fixed`, mirando hacia la luz."""
    points, parents, radii = tree
    nodes = np.arange(fixed, len(points))
    favour = random.uniform(0.35, 1.0, len(nodes))
    picked = random.choice(nodes, size=count, p=favour / favour.sum())
    ahead = unit(points[picked] - points[parents[picked]])
    places = points[parents[picked]] + (points[picked] - points[parents[picked]]) * random.uniform(0, 1.15, (count, 1))
    out = (places - center) / crown
    depth = np.clip(np.linalg.norm(out, axis=1), 0, 1)
    out = unit(out)
    around = unit(np.cross(ahead, random.normal(size=(count, 3))))
    along = ahead * 0.55 + around * 0.85 + out * 0.35 + np.array([0, 0, 0.15 - droop])
    up = unit(np.array([0, 0, 1.0]) + out * 0.55 + random.normal(scale=0.42, size=(count, 3)))
    sizes = size * random.uniform(0.68, 1.18, count)
    sway = np.clip(0.35 + 0.65 * depth, 0, 1)
    return spread(leaf, places + around * radii[picked][:, None], along, up, sizes, out, depth, sway, random, "Copa", material)
