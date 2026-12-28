"""Sólidos de color con la luz calculada en los vértices, para los interiores que se ven tras un escaparate.

El color ya iluminado viaja en las coordenadas de textura: (rojo, verde) en la primera, y (azul, acabado) en la segunda.
El acabado va de 0 a 1 para el brillo de la superficie; por encima de 1 es una lámpara.
"""

from collections.abc import Sequence
from typing import NamedTuple

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from car.parts import Array, Solid

from .leaves import Mesh

Color = tuple[float, float, float]
LAMP_FINISH = 2.0
AMBIENT, REACH_M, RAYS = 0.42, 0.9, 14
CREASE = np.cos(np.radians(38))
SKIN_M = 0.004


class Item(NamedTuple):
    solid: Solid
    color: Color
    gloss: float = 0.3
    glow: bool = False


class Light(NamedTuple):
    place: tuple[float, float, float]
    power: float


def outward(data: Solid) -> Solid:
    """Orienta un sólido cerrado con las caras hacia fuera."""
    points, faces = np.asarray(data[0], dtype=float), data[1]
    center = points.mean(axis=0)
    volume = sum(float(np.dot(points[f[0]] - center, np.cross(points[f[k]] - center, points[f[k + 1]] - center))) for f in faces for k in range(1, len(f) - 1))
    return (points, faces) if volume >= 0 else (points, [tuple(f[::-1]) for f in faces])


def _directions(count: int) -> Array:
    """Direcciones repartidas por la media esfera, con el eje en +Z."""
    k = np.arange(count) + 0.5
    height, turn = np.sqrt(1 - k / count), np.pi * (1 + 5**0.5) * k
    flat = np.sqrt(1 - height**2)
    return np.column_stack([flat * np.cos(turn), flat * np.sin(turn), height])


def _corners(item: Item) -> tuple[Array, Array, list[tuple[int, ...]]]:
    """Vértices repetidos por cara, con la normal suavizada salvo en las aristas vivas."""
    points, faces = item.solid
    normals = np.array([np.cross(points[f[1]] - points[f[0]], points[f[2]] - points[f[0]]) if len(f) == 3 else np.cross(points[f[2]] - points[f[0]], points[f[3]] - points[f[1]]) if len(f) == 4 else sum(np.cross(points[f[k]] - points[f[0]], points[f[k + 1]] - points[f[0]]) for k in range(1, len(f) - 1)) for f in faces])
    size = np.linalg.norm(normals, axis=1, keepdims=True)
    unit = normals / np.maximum(size, 1e-12)
    around: list[list[int]] = [[] for _ in points]
    for k, face in enumerate(faces):
        for corner in face:
            around[corner].append(k)
    places, smooth, result = [], [], []
    seen: dict[tuple[int, tuple[float, ...]], int] = {}
    for k, face in enumerate(faces):
        if size[k] < 1e-10:
            continue
        row = []
        for corner in face:
            near = [j for j in around[corner] if unit[j] @ unit[k] > CREASE]
            normal = normals[near].sum(axis=0)
            normal = normal / max(np.linalg.norm(normal), 1e-12)
            key = (corner, tuple(np.round(normal, 3)))
            if key not in seen:
                seen[key] = len(places)
                places.append(points[corner])
                smooth.append(normal)
            row.append(seen[key])
        result.append(tuple(row))
    return np.array(places), np.array(smooth), result


def _shine(tree: BVHTree, place: Array, normal: Array, lights: Sequence[Light], sphere: Array) -> float:
    """Luz que llega a un punto: lámparas con sombra más un ambiente que se apaga en los rincones."""
    origin = Vector(place + normal * SKIN_M)
    total = 0.0
    for spot in lights:
        way = np.array(spot.place) - place
        distance = float(np.linalg.norm(way))
        facing = float(normal @ way) / max(distance, 1e-6)
        if facing > 0 and tree.ray_cast(origin, Vector(way / distance), distance - 0.12)[0] is None:
            total += spot.power * facing / max(distance, 0.35) ** 2
    side = np.cross(normal, [0.31, 0.95, 0.05] if abs(normal[2]) > 0.9 else [0.0, 0.0, 1.0])
    side /= np.linalg.norm(side)
    basis = np.array([side, np.cross(normal, side), normal])
    open_sky = sum(1.0 if (hit := tree.ray_cast(origin, Vector(way), REACH_M))[0] is None else 0.45 * hit[3] / REACH_M for way in sphere @ basis)
    return total + AMBIENT * open_sky / len(sphere)


def bake(name: str, material: str, items: Sequence[Item], lights: Sequence[Light], tint: Color = (1.0, 0.93, 0.82)) -> Mesh:
    """Une los sólidos en una malla con el color ya iluminado."""
    rows = [_corners(item) for item in items]
    starts = np.cumsum([0, *(len(r[0]) for r in rows)])
    places, normals = np.vstack([r[0] for r in rows]), np.vstack([r[1] for r in rows])
    faces = [tuple(i + int(start) for i in face) for (_, _, own), start in zip(rows, starts) for face in own]
    hides = [face for (_, _, own), start, item in zip(rows, starts, items) if not item.glow for face in (tuple(i + int(start) for i in f) for f in own)]
    tree = BVHTree.FromPolygons([tuple(p) for p in places], hides)
    sphere = _directions(RAYS)
    color, finish = np.zeros((len(places), 3)), np.zeros(len(places))
    for item, start, stop in zip(items, starts[:-1], starts[1:]):
        shine = np.ones(stop - start) if item.glow else np.array([_shine(tree, places[k], normals[k], lights, sphere) for k in range(start, stop)])
        color[start:stop] = np.clip(np.outer(shine, np.array(item.color) * tint), 0.0, 1.0)
        finish[start:stop] = LAMP_FINISH if item.glow else item.gloss
    return Mesh(name, material, places, faces, normals, color[:, :2], np.column_stack([color[:, 2], finish]))
