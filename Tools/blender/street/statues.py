"""Estatuas de bronce sobre pedestal. Figuras propias y genéricas: no copian las esculturas de Sevilla, que tienen autor."""

from collections.abc import Sequence

import bpy
import numpy as np

from car.parts import Part, Solid, join, pebble, sweep
from car.scene import add_mesh

from .shapes import block, column, part

Joint = tuple[float, float, float, float]
VOXEL_M, KEEP = 0.016, 0.28
SIDES = 14


def limb(joints: Sequence[Joint], flat: float = 1.0) -> Solid:
    """Miembro redondeado que pasa por (x, y, z, radio); `flat` lo aplasta en horizontal."""
    points, radii = np.array([j[:3] for j in joints], dtype=float), np.array([j[3] for j in joints], dtype=float)
    t, fine = np.arange(len(points)), np.linspace(0, len(points) - 1, 6 * (len(points) - 1) + 1)
    path, width = np.column_stack([np.interp(fine, t, points[:, k]) for k in range(3)]), np.interp(fine, t, radii)
    for _ in range(5):
        path[1:-1], width[1:-1] = (path[:-2] + 2 * path[1:-1] + path[2:]) / 4, (width[:-2] + 2 * width[1:-1] + width[2:]) / 4
    first, last = path[0] - path[1], path[-1] - path[-2]
    caps = lambda end, away, r: [(end + away / np.linalg.norm(away) * r * np.sin(a), r * np.cos(a)) for a in np.radians([25, 50, 72, 88])]
    rows = [*caps(path[0], first, width[0])[::-1], *zip(path, width), *caps(path[-1], last, width[-1])]
    centers = np.array([row[0] for row in rows])
    along = np.gradient(centers, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    side = np.cross(along, (0.0, 1.0, 0.0))
    side = np.where(np.linalg.norm(side, axis=1, keepdims=True) > 0.05, side, (1.0, 0.0, 0.0))
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    other = np.cross(along, side)
    turns = np.linspace(0, 2 * np.pi, SIDES, endpoint=False)
    return sweep([c + r * (np.outer(np.cos(turns), s) + flat * np.outer(np.sin(turns), o)) for (c, r), s, o in zip(rows, side, other)])


def both(joints: Sequence[Joint]) -> list[Solid]:
    return [limb([(x, side * y, z, r) for x, y, z, r in joints]) for side in (1, -1)]


def cast(solids: Sequence[Solid]) -> Solid:
    """Funde los volúmenes en una sola piel lisa, como una pieza de fundición."""
    raw = add_mesh("Molde", *join(solids))
    remesh = raw.modifiers.new("Fundir", "REMESH")
    remesh.mode, remesh.voxel_size = "VOXEL", VOXEL_M
    smooth = raw.modifiers.new("Alisar", "SMOOTH")
    smooth.factor, smooth.iterations = 0.5, 8
    raw.modifiers.new("Aligerar", "DECIMATE").ratio = KEEP
    done = raw.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    vertices, faces = np.array([v.co[:] for v in done.vertices]), [tuple(p.vertices) for p in done.polygons]
    bpy.data.objects.remove(raw, do_unlink=True)
    return vertices, faces


def pedestal(half: tuple[float, float], height: float) -> list[Solid]:
    x, y = half
    return [block((-x - 0.22, x + 0.22), (-y - 0.22, y + 0.22), (-0.3, 0.18), 0.02), block((-x - 0.08, x + 0.08), (-y - 0.08, y + 0.08), (0.18, 0.42), 0.03),
            block((-x, x), (-y, y), (0.42, height - 0.16), 0.012), block((-x - 0.09, x + 0.09), (-y - 0.09, y + 0.09), (height - 0.16, height), 0.03)]


def _horse() -> list[Solid]:
    """Caballo al paso, con la cabeza hacia +X y la cruz a 1,6 m."""
    hind = lambda y, back: limb([(-0.62, y * 0.8, 1.18, 0.25), (-0.58 - back / 2, y, 0.86, 0.15), (-0.84 - back, y, 0.56, 0.075), (-0.80 - back, y, 0.26, 0.050), (-0.78 - back, y, 0.11, 0.058), (-0.71 - back, y, 0.05, 0.068)])
    return [limb([(-0.72, 0, 1.24, 0.29), (-0.42, 0, 1.20, 0.35), (0.02, 0, 1.15, 0.35), (0.42, 0, 1.19, 0.34), (0.70, 0, 1.27, 0.25)], 0.86),
            limb([(0.58, 0, 1.33, 0.28), (0.86, 0, 1.66, 0.19), (1.03, 0, 1.96, 0.13)], 0.72), limb([(1.04, 0, 2.00, 0.135), (1.22, 0, 1.86, 0.115), (1.38, 0, 1.69, 0.075), (1.44, 0, 1.63, 0.066)], 0.80),
            limb([(0.42, 0, 1.60, 0.05), (0.66, 0, 1.82, 0.06), (0.88, 0, 2.05, 0.06), (1.05, 0, 2.15, 0.045)], 0.8), *both([(1.02, 0.065, 2.10, 0.034), (1.05, 0.075, 2.24, 0.012)]),
            limb([(0.55, 0.16, 1.10, 0.16), (0.58, 0.17, 0.78, 0.088), (0.57, 0.17, 0.54, 0.066), (0.58, 0.17, 0.24, 0.046), (0.57, 0.17, 0.11, 0.056), (0.63, 0.17, 0.05, 0.068)]),
            limb([(0.57, -0.16, 1.10, 0.16), (0.84, -0.17, 0.90, 0.088), (0.92, -0.17, 0.82, 0.068), (0.80, -0.17, 0.56, 0.046), (0.75, -0.17, 0.48, 0.056), (0.77, -0.17, 0.40, 0.064)]),
            hind(0.18, 0.0), hind(-0.18, 0.20), limb([(-0.94, 0, 1.38, 0.06), (-1.10, 0, 1.18, 0.085), (-1.14, 0, 0.80, 0.095), (-1.08, 0, 0.44, 0.035)])]


def _hat(x: float, z: float) -> list[Solid]:
    """Sombrero de ala ancha."""
    return [column([(0.0, z - 0.012), (0.215, z - 0.012), (0.225, z + 0.012), (0.12, z + 0.018), (0.112, z + 0.115), (0.0, z + 0.12)], (x, 0, 0), 24)]


def _rider() -> list[Solid]:
    return [limb([(-0.04, 0, 1.60, 0.19), (-0.03, 0, 1.84, 0.145), (0.0, 0, 2.08, 0.175), (0.0, 0, 2.17, 0.12)], 1.15), limb([(0.01, 0, 2.18, 0.066), (0.03, 0, 2.36, 0.062)]), pebble((0.045, 0, 2.43), (0.105, 0.085, 0.13), 2.0), *_hat(0.035, 2.50),
            *both([(0.0, 0.20, 2.10, 0.078), (0.05, 0.28, 1.86, 0.058), (0.33, 0.09, 1.74, 0.044)]), *both([(-0.02, 0.14, 1.58, 0.13), (0.30, 0.33, 1.40, 0.098), (0.20, 0.38, 1.02, 0.062), (0.24, 0.39, 0.93, 0.052), (0.36, 0.40, 0.92, 0.040)])]


def _raised(data: Solid, z: float) -> Solid:
    return data[0] + (0, 0, z), data[1]


def rider_statue() -> list[Part]:
    """Figura a caballo, de perfil a la calle."""
    base = [block((-1.15, 0.95), (-0.36, 0.36), (1.90, 2.0), 0.02)]
    return [part("Pedestal", "Sillar", *pedestal((1.35, 0.55), 1.9)), part("Base", "Fundicion", *base), part("Figura", "Fundicion", _raised(cast([*_horse(), *_rider()]), 1.99))]


def _body() -> list[Solid]:
    """Cabeza, cuello y torso de una figura de 1,85 m que mira a −Y."""
    return [limb([(0, 0, 0.95, 0.155), (0, 0.01, 1.14, 0.135), (0, 0, 1.38, 0.17), (0, 0, 1.47, 0.12)], 0.78), limb([(-0.17, 0, 1.45, 0.07), (0.17, 0, 1.45, 0.07)]), limb([(0, 0, 1.48, 0.060), (0, -0.015, 1.64, 0.056)]), pebble((0, -0.025, 1.73), (0.082, 0.10, 0.125), 2.0)]


def man_statue() -> list[Part]:
    """Hombre de pie con una mano en la cadera y una capa doblada en la otra."""
    legs = [limb([(0.10 * s, 0, 0.94, 0.11), (0.12 * s, -0.02 - 0.05 * (s > 0), 0.50, 0.075), (0.13 * s, 0.02 - 0.09 * (s > 0), 0.10, 0.050), (0.14 * s, -0.10 - 0.09 * (s > 0), 0.05, 0.045)]) for s in (1, -1)]
    arms = [limb([(-0.20, 0, 1.43, 0.072), (-0.40, 0.04, 1.20, 0.056), (-0.20, -0.06, 1.04, 0.045)]), limb([(0.20, 0, 1.43, 0.072), (0.27, 0.02, 1.16, 0.056), (0.29, -0.12, 0.93, 0.046)])]
    cape = [limb([(0.30, -0.13, 0.95, 0.07), (0.33, -0.12, 0.62, 0.12), (0.34, -0.10, 0.30, 0.13), (0.34, -0.09, 0.10, 0.10)], 0.45)]
    return [part("Pedestal", "Granito", *pedestal((0.42, 0.42), 1.25)), part("Base", "Fundicion", block((-0.36, 0.42), (-0.34, 0.30), (1.25, 1.31), 0.01)), part("Figura", "Fundicion", _raised(cast([*_body(), *legs, *arms, *cape]), 1.30))]


def lady_statue() -> list[Part]:
    """Mujer de pie con falda larga y mantón."""
    skirt = [column([(0.0, 0.0), (0.36, 0.0), (0.38, 0.05), (0.27, 0.35), (0.20, 0.70), (0.13, 1.02), (0.0, 1.05)], segments=28)]
    arms = [limb([(-0.19, 0, 1.43, 0.062), (-0.36, 0.03, 1.20, 0.048), (-0.15, -0.08, 1.05, 0.040)]), limb([(0.19, 0, 1.43, 0.062), (0.29, 0.0, 1.18, 0.048), (0.10, -0.19, 1.22, 0.040)])]
    shawl = [limb([(-0.24, 0.05, 1.36, 0.085), (0, 0.11, 1.28, 0.10), (0.24, 0.05, 1.36, 0.085)], 0.9), limb([(0, 0.13, 1.25, 0.12), (0, 0.17, 0.85, 0.05)], 1.4)]
    return [part("Pedestal", "Granito", *pedestal((0.42, 0.42), 1.1)), part("Figura", "Fundicion", _raised(cast([*_body(), *skirt, *arms, *shawl, pebble((0, 0.075, 1.80), (0.055, 0.055, 0.055), 2.0)]), 1.09))]
