"""Formas básicas del mobiliario y las fachadas. X a la derecha, -Y hacia la calle, Z arriba, en metros."""

from collections.abc import Sequence

import numpy as np

from car.parts import Array, Part, Solid, join, lathe, sweep

Point = Sequence[float]


def block(x: tuple[float, float], y: tuple[float, float], z: tuple[float, float], chamfer: float = 0.0) -> Solid:
    """Caja con las aristas verticales y horizontales achaflanadas."""
    c = chamfer
    if c <= 0:
        ring = np.array([(x[0], y[0]), (x[1], y[0]), (x[1], y[1]), (x[0], y[1])])
        return sweep([np.column_stack([ring, np.full(4, h)]) for h in z])
    def ring(inset: float, height: float) -> Array:
        x0, x1, y0, y1 = x[0] + inset, x[1] - inset, y[0] + inset, y[1] - inset
        points = [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]
        return np.column_stack([np.array(points), np.full(8, height)])
    return sweep([ring(c, z[0]), ring(0.0, z[0] + c), ring(0.0, z[1] - c), ring(c, z[1])])


def tube(path: Sequence[Point], radius: float, sides: int = 8, closed: bool = False) -> Solid:
    """Barra redonda a lo largo de una línea."""
    points = np.array(path, dtype=float)
    ahead = np.roll(points, -1, axis=0) - np.roll(points, 1, axis=0) if closed else np.gradient(points, axis=0)
    ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
    reference = np.array([0.0, 0.0, 1.0]) if np.abs(ahead[:, 2]).max() < 0.95 else np.array([0.31, 0.95, 0.05])
    side = np.cross(reference, ahead)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    up = np.cross(ahead, side)
    turns = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    return sweep([p + radius * (np.outer(np.cos(turns), s) + np.outer(np.sin(turns), u)) for p, s, u in zip(points, side, up)], closed)


def curved(path: Sequence[Point], rounds: int = 3) -> Array:
    """Redondea una línea quebrada conservando los extremos."""
    points = np.array(path, dtype=float)
    for _ in range(rounds):
        a, b = points[:-1], points[1:]
        points = np.vstack([points[:1], np.stack([a * 0.75 + b * 0.25, a * 0.25 + b * 0.75], axis=1).reshape(-1, 3), points[-1:]])
    return points


def bar(a: Point, b: Point, width: float, depth: float) -> Solid:
    """Pletina recta entre dos puntos; `depth` va en Y."""
    a, b = np.array(a, dtype=float), np.array(b, dtype=float)
    along = (b - a) / np.linalg.norm(b - a)
    across = np.cross(along, [0.0, 1.0, 0.0])
    across = across / np.linalg.norm(across) * width / 2
    out = np.array([0.0, depth / 2, 0.0])
    ring = np.array([-across - out, across - out, across + out, -across + out])
    return sweep([a + ring, b + ring])


def ring(center: Point, radius: float, width: float, depth: float, segments: int = 48) -> Solid:
    """Aro de pletina en el plano XZ."""
    return lathe([(radius - width, -depth / 2), (radius, -depth / 2), (radius, depth / 2), (radius - width, depth / 2)], center, (0, 1, 0), segments)


def column(profile: Sequence[tuple[float, float]], base: Point = (0, 0, 0), segments: int = 20) -> Solid:
    """Cuerpo torneado vertical: `profile` da (radio, altura) de abajo arriba."""
    turns = np.linspace(0, 2 * np.pi, segments, endpoint=False)
    unit = np.column_stack([np.cos(turns), np.sin(turns)])
    return sweep([np.column_stack([unit * r + np.array(base)[:2], np.full(segments, h + base[2])]) for r, h in profile])


def moved(data: Solid, offset: Point) -> Solid:
    return np.asarray(data[0], dtype=float) + np.array(offset), data[1]


def turned(data: Solid, degrees: float) -> Solid:
    angle = np.radians(degrees)
    matrix = np.array([[np.cos(angle), np.sin(angle), 0], [-np.sin(angle), np.cos(angle), 0], [0, 0, 1]])
    return np.asarray(data[0], dtype=float) @ matrix, data[1]


def part(name: str, material: str, *solids: Solid) -> Part:
    return Part(name, material, *join(solids))
