"""Mallas de triángulos: superficies apoyadas en el terreno, faldones y volúmenes."""

import struct
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any, NamedTuple

import numpy as np
import shapely
from numpy.typing import NDArray

Array = NDArray[np.float64]
HeightFn = Callable[[Array, Array], Array]

CELL_M = 5.0
TILE_M = 150.0
SNAP_M = 0.001
MIN_TRIANGLE_M2 = 1e-9
M_TO_CM = 100.0
MAGIC = b"SVQ1"


class Part(NamedTuple):
    """Triángulos sueltos (n, 3, 3) en metros, antihorarios vistos desde fuera, con un solo material."""

    name: str
    material: str
    triangles: Array


def tiles(bounds: tuple[float, float, float, float]) -> list[tuple[int, int, Any]]:
    min_x, min_y, max_x, max_y = bounds
    columns = range(int(np.floor(min_x / TILE_M)), int(np.ceil(max_x / TILE_M)))
    rows = range(int(np.floor(min_y / TILE_M)), int(np.ceil(max_y / TILE_M)))
    return [
        (c, r, shapely.box(c * TILE_M, r * TILE_M, (c + 1) * TILE_M, (r + 1) * TILE_M)) for c in columns for r in rows
    ]


def polygons(geometry: Any) -> Array:
    parts = shapely.get_parts(shapely.get_parts(np.atleast_1d(geometry)))
    return parts[(shapely.get_type_id(parts) == 3) & (shapely.area(parts) > MIN_TRIANGLE_M2)]


def solid(geometry: Any) -> Any:
    """Solo las superficies: quita las líneas y puntos que deja un borde compartido."""
    return shapely.multipolygons(polygons(geometry))


def meet(a: Any, b: Any) -> Any:
    return solid(shapely.intersection(solid(a), solid(b), grid_size=SNAP_M))


def cut(a: Any, b: Any) -> Any:
    return solid(shapely.difference(solid(a), solid(b), grid_size=SNAP_M))


def triangulate(geometry: Any) -> Array:
    """Triángulos 2D antihorarios (n, 3, 2), sin añadir vértices en los bordes."""
    pieces = polygons(geometry)
    if len(pieces) == 0:
        return np.empty((0, 3, 2))
    faces = shapely.get_parts(shapely.constrained_delaunay_triangles(pieces))
    faces = faces[shapely.area(faces) > MIN_TRIANGLE_M2]
    points = shapely.get_coordinates(faces).reshape(-1, 4, 2)[:, :3]
    a, b, c = points[:, 0], points[:, 1], points[:, 2]
    clockwise = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]) < 0
    points[clockwise] = points[clockwise][:, ::-1]
    return points


def drape(region: Any, height: HeightFn, cell: float = CELL_M) -> Array:
    """Corta la región con una rejilla y apoya cada vértice en la función de altura."""
    region = solid(shapely.intersection(region, region.envelope, grid_size=SNAP_M))
    if region.is_empty:
        return np.empty((0, 3, 3))
    min_x, min_y, max_x, max_y = region.bounds
    xs = np.arange(np.floor(min_x / cell), np.ceil(max_x / cell)) * cell
    ys = np.arange(np.floor(min_y / cell), np.ceil(max_y / cell)) * cell
    gx, gy = (g.ravel() for g in np.meshgrid(xs, ys))
    boxes = shapely.box(gx, gy, gx + cell, gy + cell)
    shapely.prepare(region)
    touched = boxes[shapely.intersects(region, boxes)]
    # Una celda que toca el contorno se recorta aunque esté entera dentro: puede tener un vértice vecino en un lado.
    whole = shapely.contains_properly(region, touched)
    cut = shapely.intersection(region, touched[~whole], grid_size=SNAP_M)
    flat = np.concatenate([_split_boxes(touched[whole]), triangulate(cut)])
    return lift(flat, height)


def _split_boxes(boxes: Array) -> Array:
    x0, y0, x1, y1 = shapely.bounds(boxes).reshape(-1, 4).T
    lower = np.stack([np.stack([x0, y0], -1), np.stack([x1, y0], -1), np.stack([x1, y1], -1)], 1)
    upper = np.stack([np.stack([x0, y0], -1), np.stack([x1, y1], -1), np.stack([x0, y1], -1)], 1)
    return np.concatenate([lower, upper])


def lift(flat: Array, height: HeightFn) -> Array:
    z = height(flat[..., 0], flat[..., 1])
    return np.concatenate([flat, z[..., None]], axis=-1)


def boundary_edges(triangles: Array) -> Array:
    """Aristas (n, 2, 3) que solo pertenecen a un triángulo. Son el contorno o un hueco."""
    edges = np.concatenate([triangles[:, [0, 1]], triangles[:, [1, 2]], triangles[:, [2, 0]]])
    keys = np.round(edges / (2 * SNAP_M)).astype(np.int64)
    ordered = np.where(_before(keys[:, 0], keys[:, 1])[:, None], keys.reshape(-1, 6), keys[:, ::-1].reshape(-1, 6))
    _, inverse, counts = np.unique(ordered, axis=0, return_inverse=True, return_counts=True)
    return edges[counts[inverse.ravel()] == 1]


def _before(a: NDArray[np.int64], b: NDArray[np.int64]) -> NDArray[np.bool_]:
    first = np.argmax(a != b, axis=1)
    rows = np.arange(len(a))
    return a[rows, first] <= b[rows, first]


def skirt(edges: Array, bottom: Array) -> Array:
    """Pared vertical hacia fuera que baja desde cada arista hasta la altura bottom, una por vértice (n, 2)."""
    a, b = edges[:, 0], edges[:, 1]
    a_low = np.concatenate([a[:, :2], bottom[:, :1]], axis=1)
    b_low = np.concatenate([b[:, :2], bottom[:, 1:]], axis=1)
    return np.concatenate([np.stack([a, a_low, b_low], 1), np.stack([a, b_low, b], 1)])


def parapet(edges: Array, height: float) -> Array:
    """Muro sin grosor, visible por las dos caras, que sube desde cada arista."""
    raised = edges + (0.0, 0.0, height)
    outside = skirt(raised, edges[..., 2])
    return np.concatenate([outside, outside[:, ::-1]])


def extrude(footprint: Any, bottom: float, top: float) -> Array:
    """Volumen recto con cubierta plana y sin base."""
    roof = lift(triangulate(footprint), lambda xs, ys: np.full_like(xs, top))
    walls = []
    for polygon in polygons(footprint):
        oriented = shapely.geometry.polygon.orient(polygon)
        for ring in (oriented.exterior, *oriented.interiors):
            points = shapely.get_coordinates(ring)
            upper = np.column_stack([points, np.full(len(points), top)])
            edges = np.stack([upper[:-1], upper[1:]], axis=1)
            walls.append(skirt(edges, np.full((len(edges), 2), bottom)))
    return np.concatenate([roof, *walls])


def box_sweep(path: Array, width: float, bottom: float, top: float, absolute_bottom: bool = False) -> Array:
    """Muro de sección rectangular centrado en una línea (n, 3). `bottom` y `top` se miden desde la línea."""
    along = np.gradient(path[:, :2], axis=0)
    along /= np.linalg.norm(along, axis=1)[:, None]
    side = np.column_stack([-along[:, 1], along[:, 0]]) * width / 2
    low = np.full(len(path), bottom) if absolute_bottom else path[:, 2] + bottom
    high = path[:, 2] + top
    left, right = path[:, :2] + side, path[:, :2] - side
    corners = np.stack([np.column_stack([right, low]), np.column_stack([right, high]), np.column_stack([left, high]), np.column_stack([left, low])], axis=1)
    quads = [np.stack([corners[:-1, k], corners[1:, k], corners[1:, k + 1], corners[:-1, k + 1]], axis=1) for k in range(3)]
    quads += [corners[:1, ::-1], corners[-1:]]
    faces = np.concatenate(quads)
    return np.concatenate([faces[:, [0, 1, 2]], faces[:, [0, 2, 3]]])


def write_parts(path: Path, parts: Iterable[Part]) -> int:
    """Formato para el importador de Unreal: centímetros, eje Y hacia el sur, vértices sin repetir."""
    parts = [part for part in parts if len(part.triangles)]
    with path.open("wb") as file:
        file.write(MAGIC + struct.pack("<I", len(parts)))
        for part in parts:
            points = np.round(part.triangles.reshape(-1, 3) * (M_TO_CM, -M_TO_CM, M_TO_CM), 1) + 0.0
            vertices, indices = np.unique(points, axis=0, return_inverse=True)
            for text in (part.name, part.material):
                encoded = text.encode("ascii")
                file.write(struct.pack("<I", len(encoded)) + encoded)
            file.write(struct.pack("<II", len(vertices), len(part.triangles)))
            file.write(vertices.astype("<f4").tobytes() + indices.ravel().astype("<u4").tobytes())
    return len(parts)
