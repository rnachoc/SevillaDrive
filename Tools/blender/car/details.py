"""Cristales, luces, tomas de aire, alerón y demás piezas. Diseño propio, sin emblemas."""

from collections.abc import Callable, Sequence
from typing import NamedTuple

import numpy as np
from mathutils import Vector

from . import body
from .panels import FRONT, REAR, SIDE, TOP, MeshData, Point, Projector, View, bend, corner_view, mirrored, path_with_corners, rounded

Array = np.ndarray
FRONT_CORNER = corner_view(42, front=True)
REAR_CORNER = corner_view(42, front=False)


class Part(NamedTuple):
    name: str
    material: str
    vertices: Sequence
    faces: Sequence
    normals: Sequence | None = None


def _pair(name: str, material: str, data: MeshData) -> list[Part]:
    return [Part(f"{name}_L", material, *data), Part(f"{name}_R", material, *mirrored(data))]


def _corner(view: View, surface: Callable, points: Sequence[Point]) -> list[Point]:
    """Pasa puntos (y, z) del parachoques al plano de la vista de esquina."""
    return [(float(view.u.dot(Vector((float(surface(np.array(y), np.array(z))), y, z)))), z) for y, z in points]


def _symmetric(points: Sequence[Point]) -> list[Point]:
    """Completa un contorno (y, z) dado solo por el lado izquierdo."""
    return [*points, *[(-y, z) for y, z in reversed(points)]]


def sweep(sections: Sequence[Array]) -> tuple[Array, list[tuple[int, ...]]]:
    """Une secciones cerradas con el mismo número de puntos y tapa los extremos."""
    size = len(sections[0])
    faces = [(size * r + i, size * r + (i + 1) % size, size * (r + 1) + (i + 1) % size, size * (r + 1) + i)
             for r in range(len(sections) - 1) for i in range(size)]
    faces += [tuple(range(size)), tuple(range(size * (len(sections) - 1), size * len(sections)))]
    return np.vstack(sections), faces


def pebble(center: Sequence[float], size: Sequence[float], power: float = 2.6) -> tuple[Array, list[tuple[int, ...]]]:
    """Volumen redondeado (superelipsoide) para retrovisores y tiradores."""
    signed = lambda v: np.sign(v) * np.abs(v) ** (2 / power)
    rings = []
    for a in np.linspace(-np.pi / 2 + 0.02, np.pi / 2 - 0.02, 20):
        b = np.linspace(0, 2 * np.pi, 32, endpoint=False)
        unit = np.column_stack([np.full(32, signed(np.sin(a))), signed(np.cos(a)) * signed(np.cos(b)), signed(np.cos(a)) * signed(np.sin(b))])
        rings.append(unit * size + center)
    return sweep(rings)


def _blade(name: str, material: str, sections: list[Array]) -> Part:
    return Part(name, material, *sweep(sections))


def rear_end(p: Projector) -> list[Part]:
    parts = []
    for k, lift in enumerate((0.0, 0.045)):
        bar = _corner(REAR_CORNER, body.rear_x, [(0.560, 0.715 + lift), (0.700, 0.725 + lift), (0.800, 0.755 + lift)])
        parts += _pair(f"LuzRoja_{k}", "LuzRoja", p.line(REAR_CORNER, bend([*bar, (bar[-1][0] + 0.04, 0.785 + lift)]), 0.010, 0.0045))
    parts.append(Part("Matricula", "Matricula", *p.patch(REAR, rounded(_symmetric([(0.260, 0.822), (0.260, 0.712)]), 0.008), -0.020)))
    for k, y in enumerate((-0.27, -0.09, 0.09, 0.27)):
        base = float(body.rear_x(np.array(y), np.array(0.25)))
        fin = np.array([(base + 0.05, 0.330), (base - 0.012, 0.322), (base - 0.040, 0.175), (base + 0.10, 0.160)])
        parts.append(Part(f"Aleta_{k}", "Carbono", *sweep([np.column_stack([fin[:, 0], np.full(4, y + side), fin[:, 1]]) for side in (-0.006, 0.006)])))
    for k, y in enumerate((-0.590, -0.450, 0.450, 0.590)):
        parts += _tailpipe(k, y)
    return parts


def _tailpipe(index: int, y: float) -> list[Part]:
    base = float(body.rear_x(np.array(y), np.array(0.27)))
    outline = np.array(rounded([(-0.058, -0.034), (0.058, -0.034), (0.058, 0.034), (-0.058, 0.034)], 0.024))
    ring = lambda x, k: np.column_stack([np.full(len(outline), x), y + outline[:, 0] * k, 0.268 + outline[:, 1] * k])
    tube = sweep([ring(base + 0.10, 1.0), ring(base - 0.026, 1.0), ring(base - 0.030, 0.95), ring(base - 0.026, 0.86), ring(base + 0.0, 0.84)])
    hole = sweep([ring(base + 0.004, 0.85), ring(base - 0.004, 0.85)])
    return [Part(f"Escape_{index}", "Cromo", *tube), Part(f"FondoEscape_{index}", "Hueco", *hole)]


def spoiler(p: Projector) -> list[Part]:
    """Cola de pato: alta en el centro, con hombros que caen hacia las puntas."""
    sections = []
    for y in np.linspace(-0.665, 0.665, 81):
        lip = float(body.rear_x(np.array(y), np.array(1.0))) - 0.012
        fall = np.clip((0.655 - abs(y)) / 0.42, 0, 1)
        fall = fall**3 * (10 - 15 * fall + 6 * fall**2)
        tip = np.clip((0.670 - abs(y)) / 0.10, 0, 1) ** 0.5
        height = 0.003 + 0.010 * tip + 0.072 * fall
        start = lip + 0.020 + 0.060 * tip + 0.145 * fall
        depth = np.linspace(0, 1, 12)
        xs = start + (lip - start) * depth
        deck = [p.hit(TOP, (max(x, lip + 0.055), y))[0].z for x in xs]
        top = np.column_stack([xs, np.full(12, y), np.array(deck) + 0.001 + height * depth**1.9])
        bottom = np.column_stack([xs[::-1], np.full(12, y), np.array(deck[::-1]) - 0.008 + np.maximum(height - 0.010, 0) * depth[::-1] ** 4])
        sections.append(np.vstack([top, bottom]))
    return [Part("Aleron", "Carbono", *sweep(sections))]


def aero() -> list[Part]:
    """Faldón delantero."""
    lip = []
    for y in np.linspace(-0.86, 0.86, 61):
        x = float(body.front_x(np.array(y), np.array(0.25)))
        reach = 0.034 * min(1.0, (0.86 - abs(y)) / 0.12) ** 0.5
        lip.append(np.array([(x - 0.10, y, 0.180), (x + reach - 0.006, y, 0.168), (x + reach, y, 0.160), (x + reach - 0.006, y, 0.152), (x - 0.10, y, 0.150)]))
    parts = [Part("Faldon", "Carbono", *sweep(lip))]
    return parts


def liners() -> list[Part]:
    """Interior de los pasos de rueda."""
    parts = []
    angles = np.linspace(-0.40, np.pi + 0.40, 60)
    for axle, name in ((body.AXLE_X, "Delantero"), (-body.AXLE_X, "Trasero")):
        rows = [(0.500, 0.0), (0.500, 0.300), (0.520, 0.355), (0.560, 0.372), (0.870, 0.372)]
        points = np.array([(axle + r * np.cos(a), y, body.WHEEL_RADIUS + r * np.sin(a)) for y, r in rows for a in angles])
        size = len(angles)
        faces = [(k * size + i, k * size + i + 1, (k + 1) * size + i + 1, (k + 1) * size + i) for k in range(len(rows) - 1) for i in range(size - 1)]
        for side, letter in ((1, "L"), (-1, "R")):
            inward = np.array([(0.0, side * 0.3, 0.0) if k == 0 else (axle - x, side * 0.15, body.WHEEL_RADIUS - z) for k, (x, _, z) in ((n // size, p) for n, p in enumerate(points))])
            inward /= np.linalg.norm(inward, axis=1, keepdims=True)
            parts.append(Part(f"Pase{name}_{letter}", "Hueco", points * [1, side, 1], [f if side > 0 else f[::-1] for f in faces], inward))
    return parts
