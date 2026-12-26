"""Rueda completa: neumático, llanta, disco y pinza. Eje en Y y cara exterior hacia +Y, con el centro en el origen."""

from collections.abc import Sequence

import numpy as np

Array = np.ndarray
Mesh = tuple[Array, list[tuple[int, ...]]]

SPOKES = 10
TYRE = [(-0.110, 0.258), (-0.128, 0.274), (-0.134, 0.296), (-0.131, 0.318), (-0.119, 0.337), (-0.100, 0.344), (-0.071, 0.345), (-0.069, 0.337),
        (-0.060, 0.337), (-0.058, 0.345), (-0.021, 0.345), (-0.019, 0.337), (-0.010, 0.337), (-0.008, 0.345), (0.008, 0.345), (0.010, 0.337),
        (0.019, 0.337), (0.021, 0.345), (0.058, 0.345), (0.060, 0.337), (0.069, 0.337), (0.071, 0.345), (0.100, 0.344), (0.119, 0.337),
        (0.131, 0.318), (0.134, 0.296), (0.128, 0.274), (0.110, 0.258)]
BARREL = [(0.112, 0.264), (0.121, 0.264), (0.123, 0.259), (0.118, 0.252), (0.098, 0.246), (0.060, 0.240), (-0.050, 0.228), (-0.100, 0.236), (-0.116, 0.262)]
HUB = [(0.030, 0.0), (0.030, 0.074), (0.058, 0.074), (0.066, 0.066), (0.068, 0.036), (0.074, 0.033), (0.077, 0.024), (0.078, 0.0)]
DISC = [(-0.030, 0.075), (-0.030, 0.186), (0.000, 0.186), (0.000, 0.075)]


def lathe(profile: Sequence[tuple[float, float]], segments: int = 96) -> Mesh:
    angles = np.linspace(0, 2 * np.pi, segments, endpoint=False)
    vertices = np.array([(r * np.sin(a), y, r * np.cos(a)) for y, r in profile for a in angles])
    faces = [(row * segments + i, row * segments + (i + 1) % segments, (row + 1) * segments + (i + 1) % segments, (row + 1) * segments + i)
             for row in range(len(profile) - 1) for i in range(segments)]
    return vertices, faces


def _turn(points: Array, angle: float) -> Array:
    c, s = np.cos(angle), np.sin(angle)
    return points @ np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])


def _blade(spread: float) -> Mesh:
    """Radio que sale del buje y se abre `spread` radianes al llegar a la llanta."""
    rings = []
    for t in np.linspace(0, 1, 10):
        radius = 0.050 + (0.250 - 0.050) * t
        angle = spread * t**1.3
        half = 0.0125 - 0.0045 * np.sin(np.pi * t * 0.75)
        face = 0.062 + 0.042 * t**1.8
        section = np.array([(-half * 0.75, face, 0), (half * 0.75, face, 0), (half, face - 0.006, 0), (half, face - 0.034, 0), (-half, face - 0.034, 0), (-half, face - 0.006, 0)])
        rings.append(_turn(section + [0, 0, radius], angle))
    faces = [(6 * r + i, 6 * r + (i + 1) % 6, 6 * r + 6 + (i + 1) % 6, 6 * r + 6 + i) for r in range(9) for i in range(6)]
    return np.vstack(rings), faces


def join(parts: Sequence[Mesh]) -> Mesh:
    vertices, faces, start = [], [], 0
    for points, polygons in parts:
        vertices.append(points)
        faces += [tuple(i + start for i in f) for f in polygons]
        start += len(points)
    return np.vstack(vertices), faces


def rim() -> Mesh:
    blades = []
    for k in range(SPOKES):
        for spread in (-0.20, 0.20):
            points, faces = _blade(spread)
            blades.append((_turn(points, 2 * np.pi * k / SPOKES), faces))
    nuts = []
    for k in range(5):
        points, faces = lathe([(0.055, 0.0095), (0.072, 0.0095), (0.074, 0.007), (0.074, 0.0)], 6)
        nuts.append((_turn(points + [0, 0, 0.053], 2 * np.pi * (k + 0.5) / 5), faces))
    return join([lathe(BARREL), lathe(HUB, 48), *blades, *nuts])


def tyre() -> Mesh:
    return lathe(TYRE)


def disc() -> Mesh:
    return lathe(DISC)


def caliper(center: float) -> Mesh:
    """Pinza que abraza el disco; `center` es su ángulo alrededor del eje."""
    profile = np.array([(-0.062, 0.128), (-0.062, 0.196), (-0.050, 0.207), (0.020, 0.207), (0.032, 0.196), (0.032, 0.128)])
    angles = np.linspace(-0.42, 0.42, 14)
    scale = 1 - 0.10 * np.abs(angles / 0.42) ** 6
    rings = [_turn(np.column_stack([np.zeros(6), profile[:, 0] * s, 0.165 + (profile[:, 1] - 0.165) * s]), center + a) for a, s in zip(angles, scale)]
    faces = [(6 * r + i, 6 * r + (i + 1) % 6, 6 * r + 6 + (i + 1) % 6, 6 * r + 6 + i) for r in range(13) for i in range(6)]
    faces += [tuple(range(6))[::-1], tuple(range(78, 84))]
    return np.vstack(rings), faces
