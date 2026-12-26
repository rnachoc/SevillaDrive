"""Piezas que se dibujan en plano y se proyectan sobre la carrocería."""

from collections.abc import Sequence
from typing import TYPE_CHECKING, NamedTuple

import bmesh
import numpy as np
from mathutils import Vector

if TYPE_CHECKING:
    from .shell import Sheet

Point = tuple[float, float]
MeshData = tuple[list[Vector], list[tuple[int, ...]], list[Vector]]
RAY_START = 5.0


class View(NamedTuple):
    """Plano de dibujo: `u` y `v` son sus ejes y `inward` apunta hacia el coche."""

    u: Vector
    v: Vector
    inward: Vector


UP = Vector((0, 0, 1))
SIDE = View(Vector((1, 0, 0)), UP, Vector((0, -1, 0)))
TOP = View(Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, -1)))
FRONT = View(Vector((0, 1, 0)), UP, Vector((-1, 0, 0)))
REAR = View(Vector((0, 1, 0)), UP, Vector((1, 0, 0)))


def corner_view(degrees: float, front: bool) -> View:
    """Vista de una esquina izquierda; `u` crece hacia el lateral del coche."""
    angle = np.radians(degrees)
    along = 1 if front else -1
    outward = Vector((along * np.cos(angle), np.sin(angle), 0))
    return View(Vector((-along * np.sin(angle), np.cos(angle), 0)), UP, -outward)


class Projector:
    """Proyecta dibujos sobre la carrocería; la hoja solo tiene el lado izquierdo y el derecho sale por simetría."""

    def __init__(self, sheet: "Sheet") -> None:
        self.sheet = sheet

    def hit(self, view: View, point: Point) -> tuple[Vector, Vector]:
        origin, inward = view.u * point[0] + view.v * point[1] - view.inward * RAY_START, view.inward.copy()
        side = -1 if origin.y < 0 else 1
        origin.y, inward.y = origin.y * side, inward.y * side
        place, normal = self.sheet.place(self.sheet.hit(origin, inward)[None])
        return Vector(place[0] * [1, side, 1]), Vector(normal[0] * [1, side, 1])

    def patch(self, view: View, polygon: Sequence[Point], offset: float, resolution: float = 0.02, depth: float = 0.006) -> MeshData:
        """Pieza con la forma del polígono, pegada a la chapa y con el canto metido hacia dentro."""
        points, faces, border = _fill(polygon, resolution)
        hits = [self.hit(view, p) for p in points]
        vertices = [place + normal * offset for place, normal in hits]
        normals = [normal for _, normal in hits]
        first = faces[0]
        facing = (vertices[first[1]] - vertices[first[0]]).cross(vertices[first[2]] - vertices[first[0]])
        if facing.dot(normals[first[0]]) < 0:
            faces = [f[::-1] for f in faces]
        for a, b in border:
            start = len(vertices)
            for index in (a, b):
                vertices += [vertices[index], vertices[index] - normals[index] * depth]
                normals += [normals[index]] * 2
            faces += [(start, start + 1, start + 3, start + 2)]
        return vertices, faces, normals


def _fill(polygon: Sequence[Point], resolution: float) -> tuple[list[Point], list[tuple[int, ...]], list[tuple[int, int]]]:
    """Malla plana y fina del polígono: puntos, caras y aristas del borde."""
    mesh = bmesh.new()
    mesh.faces.new([mesh.verts.new((x, y, 0)) for x, y in resample([*polygon, polygon[0]], resolution)[:-1]])
    bmesh.ops.triangulate(mesh, faces=mesh.faces[:])
    low, high = np.min(polygon, axis=0), np.max(polygon, axis=0)
    for axis in (0, 1):
        for value in np.arange(low[axis] + resolution, high[axis], resolution):
            place, normal = [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]
            place[axis], normal[axis] = value, 1.0
            bmesh.ops.bisect_plane(mesh, geom=mesh.verts[:] + mesh.edges[:] + mesh.faces[:], dist=1e-5, plane_co=place, plane_no=normal)
    mesh.verts.index_update()
    points = [(v.co.x, v.co.y) for v in mesh.verts]
    faces = [tuple(v.index for v in f.verts) for f in mesh.faces]
    border = [(e.verts[0].index, e.verts[1].index) for e in mesh.edges if e.is_boundary]
    mesh.free()
    return points, faces, border


def resample(path: Sequence[Point], step: float) -> np.ndarray:
    points = np.array(path, dtype=float)
    lengths = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
    at = np.linspace(0, lengths[-1], max(int(lengths[-1] / step), 2) + 1)
    return np.column_stack([np.interp(at, lengths, points[:, k]) for k in (0, 1)])


def rounded(polygon: Sequence[Point], radius: float | Sequence[float], steps: int = 6) -> list[Point]:
    """Redondea las esquinas de un polígono con curvas de Bézier."""
    points = [np.array(p, dtype=float) for p in polygon]
    radii = [radius] * len(points) if isinstance(radius, (int, float)) else list(radius)
    result: list[Point] = []
    for i, corner in enumerate(points):
        before, after = points[i - 1] - corner, points[(i + 1) % len(points)] - corner
        cut = [corner + side / np.linalg.norm(side) * min(radii[i], 0.48 * np.linalg.norm(side)) for side in (before, after)]
        for t in np.linspace(0, 1, steps):
            result.append(tuple((1 - t) ** 2 * cut[0] + 2 * t * (1 - t) * corner + t**2 * cut[1]))
    return result


def path_with_corners(path: Sequence[Point], radius: float) -> list[Point]:
    """Trazo abierto con las esquinas redondeadas."""
    points = [np.array(p, dtype=float) for p in path]
    result = [tuple(points[0])]
    for before, corner, after in zip(points, points[1:], points[2:]):
        cuts = [corner + side / np.linalg.norm(side) * min(radius, 0.45 * np.linalg.norm(side)) for side in (before - corner, after - corner)]
        result += [tuple((1 - t) ** 2 * cuts[0] + 2 * t * (1 - t) * corner + t**2 * cuts[1]) for t in np.linspace(0, 1, 8)]
    return [*result, tuple(points[-1])]
