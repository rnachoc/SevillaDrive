"""Piezas que se dibujan en plano y se proyectan sobre la carrocería."""

from collections.abc import Sequence
from typing import NamedTuple

import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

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
    def __init__(self, vertices: Sequence, faces: Sequence) -> None:
        self.vertices = [Vector(v) for v in vertices]
        self.faces = [tuple(f) for f in faces]
        self.tree = BVHTree.FromPolygons(self.vertices, self.faces)
        self.normals = [Vector() for _ in self.vertices]
        for face in self.faces:
            if len(face) == 4:
                a, b, c, d = (self.vertices[i] for i in face)
                normal = (d - b).cross(c - a)
                for index in face:
                    self.normals[index] += normal
        for normal in self.normals:
            normal.normalize()

    def normal_at(self, point: Vector, face: int) -> Vector:
        corners = [self.vertices[i] for i in self.faces[face]]
        weights = [1.0 / max((corner - point).length, 1e-6) for corner in corners]
        return sum((self.normals[i] * w for i, w in zip(self.faces[face], weights)), Vector()).normalized()

    def nearest_normal(self, point: Vector) -> Vector:
        place, _, face, _ = self.tree.find_nearest(point)
        return self.normal_at(place, face)

    def hit(self, view: View, point: Point) -> tuple[Vector, Vector]:
        base = view.u * point[0] + view.v * point[1]
        place, _, face, _ = self.tree.ray_cast(base - view.inward * RAY_START, view.inward)
        if place is None:
            raise ValueError(f"El punto {point} no cae sobre la carrocería")
        return place, self.normal_at(place, face)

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

    def cutter(self, view: View, polygon: Sequence[Point], depth: float, outside: float = 0.05) -> tuple[list[Vector], list[tuple[int, ...]]]:
        """Volumen que vacía la chapa con la forma del polígono hasta la profundidad dada."""
        points, faces, border = _fill(polygon, 0.012)
        hits = [self.hit(view, p)[0] for p in points]
        size = len(hits)
        vertices = [h - view.inward * outside for h in hits] + [h + view.inward * depth for h in hits]
        sides = [(a, b, b + size, a + size) for a, b in border]
        return vertices, faces + [tuple(i + size for i in f[::-1]) for f in faces] + sides

    def bar(self, view: View, path: Sequence[Point], width: float, sink: float, thickness: float = 0.020) -> list[np.ndarray]:
        """Secciones de una lama que sigue la curva de la chapa, metida `sink` metros."""
        sections = []
        for u, v in resample(path, 0.02):
            rows = [(self.hit(view, (u, v + side * width / 2))[0], side) for side in (1, -1)]
            near = [place + view.inward * sink for place, _ in rows]
            far = [place + view.inward * (sink + thickness) for place, _ in reversed(rows)]
            sections.append(np.array([tuple(q) for q in near + far]))
        return sections

    def line(self, view: View, path: Sequence[Point], width: float = 0.005, offset: float = 0.0008, step: float = 0.012) -> MeshData:
        """Cinta fina sobre la chapa: juntas entre paneles y líneas de luz."""
        points = resample(path, step)
        tangent = np.gradient(points, axis=0)
        tangent /= np.linalg.norm(tangent, axis=1)[:, None]
        side = np.column_stack([-tangent[:, 1], tangent[:, 0]]) * width / 2
        vertices, normals = [], []
        for left, right in zip(points + side, points - side):
            for point in (left, right):
                place, normal = self.hit(view, tuple(point))
                vertices.append(place + normal * offset)
                normals.append(normal)
        faces = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(points) - 1)]
        facing = (vertices[1] - vertices[0]).cross(vertices[3] - vertices[0])
        return vertices, faces if facing.dot(normals[0]) > 0 else [f[::-1] for f in faces], normals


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


def bend(path: Sequence[Point], steps: int = 40) -> list[Point]:
    """Suaviza un trazo abierto conservando sus extremos."""
    points = np.array(path, dtype=float)
    for _ in range(4):
        cut = np.vstack([points[:1], np.repeat(points[:-1], 2, axis=0) * np.tile([[0.75], [0.25]], (len(points) - 1, 1))
                         + np.repeat(points[1:], 2, axis=0) * np.tile([[0.25], [0.75]], (len(points) - 1, 1)), points[-1:]])
        points = cut
    return [tuple(p) for p in points]


def path_with_corners(path: Sequence[Point], radius: float) -> list[Point]:
    """Trazo abierto con las esquinas redondeadas."""
    points = [np.array(p, dtype=float) for p in path]
    result = [tuple(points[0])]
    for before, corner, after in zip(points, points[1:], points[2:]):
        cuts = [corner + side / np.linalg.norm(side) * min(radius, 0.45 * np.linalg.norm(side)) for side in (before - corner, after - corner)]
        result += [tuple((1 - t) ** 2 * cuts[0] + 2 * t * (1 - t) * corner + t**2 * cuts[1]) for t in np.linspace(0, 1, 8)]
    return [*result, tuple(points[-1])]


def mirrored(data: MeshData) -> MeshData:
    flip = lambda v: Vector((v.x, -v.y, v.z))
    vertices, faces, normals = data
    return [flip(v) for v in vertices], [f[::-1] for f in faces], [flip(n) for n in normals]
