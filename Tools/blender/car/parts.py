"""Herramientas para modelar piezas sueltas: barridos, tornos, cintas sobre la chapa y rejillas con agujeros."""

from collections.abc import Callable, Sequence
from typing import NamedTuple

import numpy as np
from mathutils import Vector

from .shell import Sheet

Array = np.ndarray
Solid = tuple[Array, list[tuple[int, ...]]]


class Part(NamedTuple):
    name: str
    material: str
    vertices: Sequence
    faces: Sequence
    normals: Sequence | None = None


def solid(name: str, material: str, data: Solid) -> Part:
    return Part(name, material, *data)


def pair(name: str, material: str, data: Solid) -> list[Part]:
    """Pieza izquierda y su simétrica."""
    vertices, faces = data
    return [Part(f"{name}_L", material, vertices, faces), Part(f"{name}_R", material, np.asarray(vertices) * [1, -1, 1], [f[::-1] for f in faces])]


def sweep(sections: Sequence[Array], closed: bool = False) -> Solid:
    """Une secciones cerradas con el mismo número de puntos; tapa los extremos salvo que el barrido sea un anillo."""
    size, count = len(sections[0]), len(sections)
    faces = [(size * r + i, size * r + (i + 1) % size, size * ((r + 1) % count) + (i + 1) % size, size * ((r + 1) % count) + i)
             for r in range(count if closed else count - 1) for i in range(size)]
    if not closed:
        faces += [tuple(range(size))[::-1], tuple(range(size * (count - 1), size * count))]
    return np.vstack(sections), faces


def join(solids: Sequence[Solid]) -> Solid:
    """Varios sólidos en una sola malla."""
    faces, start = [], 0
    for vertices, own in solids:
        faces += [tuple(i + start for i in f) for f in own]
        start += len(vertices)
    return np.vstack([v for v, _ in solids]), faces


def pebble(center: Sequence[float], size: Sequence[float], power: float = 2.6) -> Solid:
    """Volumen redondeado (superelipsoide)."""
    signed = lambda v: np.sign(v) * np.abs(v) ** (2 / power)
    rings = []
    for a in np.linspace(-np.pi / 2 + 0.02, np.pi / 2 - 0.02, 20):
        b = np.linspace(0, 2 * np.pi, 32, endpoint=False)
        rings.append(np.column_stack([np.full(32, signed(np.sin(a))), signed(np.cos(a)) * signed(np.cos(b)), signed(np.cos(a)) * signed(np.sin(b))]) * size + center)
    return sweep(rings)


def capsule(width: float, height: float, corner: float, steps: int = 5) -> Array:
    """Rectángulo de esquinas redondas centrado en el origen."""
    result = []
    for k, (a, b) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        turn = np.linspace(0, np.pi / 2, steps) + k * np.pi / 2
        result.append(np.column_stack([a * (width / 2 - corner) + corner * np.cos(turn), b * (height / 2 - corner) + corner * np.sin(turn)]))
    return np.vstack(result)


def frame(axis: Sequence[float]) -> tuple[Array, Array, Array]:
    """Base ortonormal (lado, arriba, eje)."""
    axis = np.array(axis, dtype=float) / np.linalg.norm(axis)
    side = np.cross([0, 0, 1], axis)
    side /= np.linalg.norm(side)
    return side, np.cross(axis, side), axis


def lathe(profile: Sequence[tuple[float, float]], center: Sequence[float], axis: Sequence[float], segments: int = 48) -> Solid:
    """Cuerpo de revolución: `profile` da (radio, avance por el eje) y se cierra sobre sí mismo."""
    side, up, axis = frame(axis)
    turns = np.linspace(0, 2 * np.pi, segments, endpoint=False)
    rows = np.array([[np.array(center) + (side * np.cos(a) + up * np.sin(a)) * r + axis * d for a in turns] for r, d in profile])
    size = len(rows)
    faces = [(k * segments + i, k * segments + (i + 1) % segments, ((k + 1) % size) * segments + (i + 1) % segments, ((k + 1) % size) * segments + i) for k in range(size) for i in range(segments)]
    return rows.reshape(-1, 3), faces


def snapped(sheet: Sheet, path: Sequence[Sequence[float]], step: float = 0.006) -> tuple[Array, Array]:
    """Puntos y normales de la chapa a lo largo de un trazo 3D aproximado."""
    points = np.array([tuple(p) for p in path], dtype=float)
    lengths = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
    at = np.linspace(0, lengths[-1], max(int(lengths[-1] / step), 2) + 1)
    grid = []
    for point in np.column_stack([np.interp(at, lengths, points[:, k]) for k in range(3)]).tolist():
        place, _, face, _ = sheet.tree.find_nearest(point)
        grid.append(sheet.near(np.array(place), face))
    return sheet.place(np.array(grid))


def ribbon(sheet: Sheet, path: Sequence[Sequence[float]], profile: Array, lift: float = 0.0, scale: Callable[[Array], Array] | None = None, step: float = 0.006, soften: int = 0) -> Solid:
    """Barre un perfil (ancho, alto) sobre la chapa; `scale` lo estrecha según el avance de 0 a 1 y `soften` alisa el recorrido."""
    points, normals = snapped(sheet, path, step)
    if soften:
        points, normals = _softened(points, soften), _softened(normals, soften)
        normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    along = np.gradient(points, axis=0)
    side = np.cross(normals, along)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    factor = np.ones(len(points)) if scale is None else scale(np.linspace(0, 1, len(points)))
    return sweep([p + np.outer(profile[:, 0] * f, s) + np.outer(profile[:, 1] * f + lift, n) for p, n, s, f in zip(points, normals, side, factor)])


def _softened(rows: Array, reach: int) -> Array:
    """Media móvil que conserva los extremos."""
    ends = np.vstack([2 * rows[:1] - rows[reach:0:-1], rows, 2 * rows[-1:] - rows[-2:-reach - 2:-1]])
    return np.column_stack([np.convolve(column, np.ones(2 * reach + 1) / (2 * reach + 1), mode="valid") for column in ends.T])


def tapered(ends: float) -> Callable[[Array], Array]:
    """Afila los dos extremos de una cinta en la fracción dada."""
    return lambda t: np.maximum(np.clip(np.minimum(t, 1 - t) / ends, 0, 1) ** 0.5, 0.08)


def relief(hits: Sequence[Vector]) -> Callable[[Array, Array], Array]:
    """Superficie suave x = f(y, z) ajustada a puntos de la chapa."""
    x, y, z = np.array([tuple(h) for h in hits]).T
    terms = lambda y, z: np.stack([np.ones_like(y), y, z, y * y, y * z, z * z, y**3, y * y * z], axis=-1)
    weights = np.linalg.lstsq(terms(y, z), x, rcond=None)[0]
    return lambda y, z: terms(y, z) @ weights


def honeycomb(outline: Sequence[tuple[float, float]], depth: Callable[[Array, Array], Array], cell: float = 0.013, web: float = 0.0022, thickness: float = 0.005) -> Solid:
    """Chapa perforada en panal, en el plano (y, z), con `depth` como posición en X."""
    outline = np.array(outline)
    low, high = outline.min(axis=0) - cell, outline.max(axis=0) + cell
    height = cell * np.sqrt(3) / 2
    centers = np.array([(y + (row % 2) * cell / 2, low[1] + row * height) for row in range(int((high[1] - low[1]) / height) + 1) for y in np.arange(low[0], high[0], cell)])
    centers = centers[_inside(centers, outline, cell * 0.6)]
    turns = np.arange(6) * np.pi / 3 + np.pi / 6
    unit = np.column_stack([np.cos(turns), np.sin(turns)]) / np.sqrt(3)
    rings = np.stack([centers[:, None] + unit * cell, centers[:, None] + unit * (cell - 2 * web), centers[:, None] + unit * (cell - 2 * web)], axis=1)
    x = depth(rings[..., 0], rings[..., 1])
    x = x - np.array([0.0, 0.0, thickness])[None, :, None]
    vertices = np.concatenate([x[..., None], rings], axis=-1).reshape(-1, 3)
    faces = [(18 * c + 6 * r + i, 18 * c + 6 * r + (i + 1) % 6, 18 * c + 6 * r + 6 + (i + 1) % 6, 18 * c + 6 * r + 6 + i) for c in range(len(centers)) for r in range(2) for i in range(6)]
    return vertices, faces


def _inside(points: Array, outline: Array, margin: float) -> Array:
    """Puntos dentro del contorno o a menos de `margin` de él."""
    a, b = outline, np.roll(outline, -1, axis=0)
    y, z = points[:, None, 0], points[:, None, 1]
    span = np.where(b[:, 1] == a[:, 1], 1e-12, b[:, 1] - a[:, 1])
    crossed = ((a[:, 1] > z) != (b[:, 1] > z)) & (y < a[:, 0] + (z - a[:, 1]) / span * (b[:, 0] - a[:, 0]))
    along = b - a
    t = np.clip(((points[:, None] - a) * along).sum(-1) / np.maximum((along**2).sum(-1), 1e-12), 0, 1)
    distance = np.linalg.norm(points[:, None] - a - t[..., None] * along, axis=-1).min(axis=1)
    return (crossed.sum(axis=1) % 2 == 1) | (distance < margin)
