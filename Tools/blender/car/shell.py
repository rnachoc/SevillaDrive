"""Corta la carrocería en piezas independientes, con hueco, canto redondeado y pestaña hacia dentro.

Trabaja con media carrocería sobre una rejilla (fila, columna). Las juntas se dibujan en una vista, se
llevan a la rejilla y se triangula en el plano desarrollado; las normales salen siempre de la superficie.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
from mathutils.kdtree import KDTree

from .panels import RAY_START, View

Array = np.ndarray
SEAM_STEP = 0.004
ANCHOR_COLUMN = 204
SHIFT_STEPS = 24
RELAX_STEPS = 60
FILLET_ROWS = (0.0, 0.25, 0.60, 1.0)
TRIM_POINTS = 32
BACKING = "FondoJuntas"
BACKING_DEPTH = 0.011


@dataclass(frozen=True)
class Seam:
    """Junta o borde de abertura: puntos (fila, columna), ancho del hueco y radio del canto.

    Tras las juntas se pone un fondo oscuro; tras el borde de una abertura (`opening`), no. Una junta `exact` no se recorta donde cruza a otras.
    """

    grid: Array
    gap: float = 0.0035
    radius: float = 0.0025
    opening: bool = False
    exact: bool = False


@dataclass(frozen=True)
class Piece:
    name: str
    vertices: Array
    faces: list[tuple[int, ...]]
    normals: Array
    centered: bool


class Sheet:
    def __init__(self, points: Array) -> None:
        self.points = points
        along, across = np.gradient(points, axis=0), np.gradient(points, axis=1)
        normals = np.cross(along, across)
        self.normals = normals / np.maximum(np.linalg.norm(normals, axis=-1, keepdims=True), 1e-12)
        run = lambda axis: np.concatenate([np.zeros_like(np.take(points[..., :1], [0], axis)[..., 0]), np.cumsum(np.linalg.norm(np.diff(points, axis=axis), axis=-1), axis=axis)], axis=axis)
        self.u = run(0)[:, ANCHOR_COLUMN]
        self.v = run(1)
        self.v -= self.v[:, [ANCHOR_COLUMN]]
        rows, columns = points.shape[:2]
        r, c = (a.ravel() for a in np.meshgrid(np.arange(rows - 1), np.arange(columns - 1), indexing="ij"))
        faces = np.stack([r * columns + c, r * columns + c + 1, (r + 1) * columns + c + 1, (r + 1) * columns + c], axis=-1)
        self.tree = BVHTree.FromPolygons(points.reshape(-1, 3).tolist(), faces.tolist())

    def sample(self, field: Array, grid: Array) -> Array:
        """Valor interpolado de `field` en posiciones (fila, columna)."""
        low = np.minimum(np.floor(grid).astype(int), np.array(field.shape[:2]) - 2)
        low = np.maximum(low, 0)
        (r, c), (s, t) = low.T, (grid - low).T[..., None]
        return (field[r, c] * (1 - s) * (1 - t) + field[r + 1, c] * s * (1 - t) + field[r, c + 1] * (1 - s) * t + field[r + 1, c + 1] * s * t)

    def place(self, grid: Array) -> tuple[Array, Array]:
        normals = self.sample(self.normals, grid)
        return self.sample(self.points, grid), normals / np.linalg.norm(normals, axis=1, keepdims=True)

    def flatten(self, grid: Array) -> Array:
        """Posiciones en el plano desarrollado: distancia a lo largo del costado y distancia desde él siguiendo la sección."""
        return np.column_stack([np.interp(grid[:, 0], np.arange(len(self.u)), self.u), self.sample(self.v[..., None], grid)[:, 0]])

    def unflatten(self, plane: Array) -> Array:
        rows = np.interp(plane[:, 0], self.u, np.arange(len(self.u)))
        low = np.minimum(rows.astype(int), len(self.u) - 2)
        share = (rows - low)[:, None]
        lines = self.v[low] * (1 - share) + self.v[low + 1] * share
        return np.column_stack([rows, [np.interp(v, line, np.arange(len(line))) for v, line in zip(plane[:, 1], lines)]])

    def shift(self, grid: Array, move: Array) -> Array:
        """Desplaza posiciones de la rejilla el vector 3D dado, medido sobre la superficie."""
        limit = np.array(self.points.shape[:2]) - 1.0
        target = self.sample(self.points, grid) + move
        for _ in range(SHIFT_STEPS):
            low, high = np.clip(grid - 0.01, 0, limit), np.clip(grid + 0.01, 0, limit)
            slope = lambda k: (self.sample(self.points, np.where(np.arange(2) == k, high, grid)) - self.sample(self.points, np.where(np.arange(2) == k, low, grid))) / (high - low)[:, [k]]
            basis = np.stack([slope(0), slope(1)], axis=-1)
            advance = np.einsum("nij,nj->ni", np.linalg.pinv(basis, rcond=1e-3), target - self.sample(self.points, grid))
            grid = np.clip(grid + np.clip(advance, -1.0, 1.0), 0, limit)
        return grid

    def hit(self, origin: Sequence[float], direction: Sequence[float]) -> Array:
        """Posición (fila, columna) donde un rayo toca la superficie."""
        place, _, face, _ = self.tree.ray_cast(Vector(origin), Vector(direction))
        if place is None:
            raise ValueError(f"El rayo desde {tuple(round(v, 3) for v in origin)} no toca la carrocería")
        return self.near(np.array(place), face)

    def near(self, place: Array, face: int) -> Array:
        base = np.array(divmod(face, self.points.shape[1] - 1), dtype=float)
        grid = base + 0.5
        for _ in range(4):
            r, c = base.astype(int)
            corners = self.points[[r, r + 1, r, r + 1], [c, c, c + 1, c + 1]]
            s, t = grid - base
            error = place - (corners[0] * (1 - s) * (1 - t) + corners[1] * s * (1 - t) + corners[2] * (1 - s) * t + corners[3] * s * t)
            basis = np.column_stack([(corners[1] - corners[0]) * (1 - t) + (corners[3] - corners[2]) * t, (corners[2] - corners[0]) * (1 - s) + (corners[3] - corners[1]) * s])
            grid = np.clip(grid + np.linalg.pinv(basis) @ error, base, base + 1)
        return grid

    def draw(self, view: View, path: Sequence[tuple[float, float]]) -> Array:
        """Lleva un trazo dibujado en una vista a posiciones de la rejilla."""
        return np.array([self.hit(view.u * a + view.v * b - view.inward * RAY_START, view.inward) for a, b in path])

    def refine(self, grid: Array, step: float = SEAM_STEP) -> Array:
        """Puntos repartidos cada `step` metros a lo largo de un trazo."""
        dense = np.concatenate([np.linspace(a, b, 9)[:-1] for a, b in zip(grid, grid[1:])] + [grid[-1:]])
        lengths = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(self.sample(self.points, dense), axis=0), axis=1))])
        at = np.linspace(0, lengths[-1], max(int(lengths[-1] / step), 2) + 1)
        return np.column_stack([np.interp(at, lengths, dense[:, k]) for k in (0, 1)])


class _Edges:
    """Distancia de cualquier punto a la junta más cercana."""

    def __init__(self, sheet: Sheet, seams: Sequence[Seam]) -> None:
        lines = [sheet.sample(sheet.points, seam.grid) for seam in seams]
        self.points = np.concatenate(lines)
        self.gap = np.concatenate([np.full(len(p), s.gap) for p, s in zip(lines, seams)])
        self.radius = np.concatenate([np.full(len(p), s.radius) for p, s in zip(lines, seams)])
        self.opening = np.concatenate([np.full(len(p), s.opening) for p, s in zip(lines, seams)])
        starts = np.cumsum([0] + [len(p) for p in lines])
        index = np.arange(len(self.points))
        self.before = np.where(np.isin(index, starts[:-1]), index, index - 1)
        self.after = np.where(np.isin(index, starts[1:] - 1), index, index + 1)
        self.tree = KDTree(len(self.points))
        for k, point in enumerate(self.points.tolist()):
            self.tree.insert(point, k)
        self.tree.balance()

    def measure(self, points: Array) -> tuple[Array, Array, Array]:
        """Hueco restante hasta el borde de la pieza, índice de la junta y punto más cercano de ella."""
        best, found, foot = np.full(len(points), np.inf), np.zeros(len(points), int), np.zeros((len(points), 3))
        hits = np.array([[h[1] for h in self.tree.find_n(p, 6)] for p in points.tolist()])
        for index in hits.T:
            for other in (self.before[index], self.after[index]):
                a, b = self.points[index], self.points[other]
                length = np.maximum(((b - a) ** 2).sum(1), 1e-12)
                t = np.clip(((points - a) * (b - a)).sum(1) / length, 0, 1)[:, None]
                place = a + (b - a) * t
                margin = np.linalg.norm(points - place, axis=1) - self.gap[index] / 2
                closer = margin < best
                best, found = np.where(closer, margin, best), np.where(closer, index, found)
                foot = np.where(closer[:, None], place, foot)
        return best, found, foot


def cut(sheet: Sheet, seams: Sequence[Seam], creases: Sequence[Array], names: dict[str, Array], step: float = 0.015,
        sink: dict[str, float] | None = None, depth: Callable[[str], float] = lambda name: 0.014, copies: dict[str, str] | None = None) -> dict[str, Piece]:
    """Devuelve las piezas; `names` da un punto de la rejilla dentro de cada una y `copies`, piezas con el contorno de otra."""
    seams = _trim(sheet, [replace(s, grid=sheet.refine(s.grid)) for s in seams])
    edges = _Edges(sheet, seams)
    grid, faces = _triangulate(sheet, seams, creases, edges, step)
    points, normals = sheet.place(grid)
    margin, index, _ = edges.measure(points[faces].mean(axis=1))
    gaps, faces = faces[(margin <= -1e-5) & ~edges.opening[index]], faces[margin > -1e-5]
    label = _components(faces, len(points))
    seeds = KDTree(len(faces))
    for k, point in enumerate(points[faces].mean(axis=1).tolist()):
        seeds.insert(point, k)
    seeds.balance()
    owner = {name: int(label[faces[seeds.find(sheet.place(place[None])[0][0].tolist())[1]][0]]) for name, place in names.items()}
    joined = [[n for n in owner if owner[n] == chosen] for chosen in sorted(set(owner.values()))]
    if any(len(group) > 1 for group in joined):
        raise ValueError(f"Piezas sin separar: {[group for group in joined if len(group) > 1]}")
    owner |= {name: owner[source] for name, source in (copies or {}).items()}
    last, sink = sheet.points.shape[1] - 1, sink or {}
    result = {name: _finish(name, faces[label[faces[:, 0]] == chosen], grid, points, normals, edges, sink.get(name, 0.0), depth(name), last) for name, chosen in owner.items()}
    return {**result, BACKING: _backing(gaps, grid, points, normals, last)}


def _backing(faces: Array, grid: Array, points: Array, normals: Array, last: int) -> Piece:
    """Fondo de las juntas, entre las pestañas de las piezas vecinas."""
    used, faces = np.unique(faces, return_inverse=True)
    faces, normal, central = faces.reshape(-1, 3), normals[used], (grid[used, 1] < 1e-3) | (grid[used, 1] > last - 1e-3)
    place = points[used] - normal * BACKING_DEPTH
    place[central, 1] = 0.0
    a, b, c = (place[faces[:, k]] for k in range(3))
    faces = np.where((np.cross(b - a, c - a) * normal[faces].sum(1)).sum(1)[:, None] < 0, faces[:, ::-1], faces)
    return Piece(BACKING, place, [tuple(f) for f in faces.tolist()], normal, True)


def _trim(sheet: Sheet, seams: Sequence[Seam]) -> list[Seam]:
    """Quita lo que sobra cuando una junta cruza a otra cerca de su extremo."""
    flat = [sheet.flatten(s.grid) for s in seams]
    result = []
    for k, seam in enumerate(seams):
        grid = seam.grid
        if not seam.exact and not np.allclose(grid[0], grid[-1]):
            hits = _crossings(flat[k], np.concatenate([np.stack([f[:-1], f[1:]], axis=1) for n, f in enumerate(flat) if n != k]))
            after = [h for h in hits if h > len(grid) - TRIM_POINTS]
            before = [h for h in hits if h < TRIM_POINTS]
            place = lambda at: grid[int(at)] + (grid[int(at) + 1] - grid[int(at)]) * (at - int(at))
            first, final = before[:1], after[-1:]
            grid = np.vstack([*[place(h)[None] for h in first], grid[int(first[0]) + 1 if first else 0:int(final[0]) + 1 if final else None], *[place(h)[None] for h in final]])
        result.append(replace(seam, grid=grid))
    return result


def _crossings(path: Array, segments: Array) -> list[float]:
    """Posiciones de `path` (índice con decimales) donde corta a algún segmento, en orden."""
    cross = lambda p, q: p[..., 0] * q[..., 1] - p[..., 1] * q[..., 0]
    start, step = path[:-1, None], np.diff(path, axis=0)[:, None]
    other, along = segments[None, :, 0], (segments[:, 1] - segments[:, 0])[None]
    scale = cross(step, along)
    scale = np.where(np.abs(scale) < 1e-15, np.inf, scale)
    t, s = cross(other - start, along) / scale, cross(other - start, step) / scale
    row, column = np.nonzero((scale != np.inf) & (t >= 0) & (t < 1) & (s >= 0) & (s <= 1))
    return sorted((row + t[row, column]).tolist())


def _triangulate(sheet: Sheet, seams: Sequence[Seam], creases: Sequence[Array], edges: _Edges, step: float) -> tuple[Array, Array]:
    loose, lines = [_lattice(sheet, step)], []
    for crease in creases:
        lines.append(sheet.refine(crease, step * 0.6))
    for line in lines[:]:
        point, normal = sheet.place(line)
        side = np.cross(normal, np.gradient(point, axis=0))
        side /= np.linalg.norm(side, axis=1, keepdims=True)
        loose += [sheet.shift(line, side * offset) for offset in (-0.012, -0.005, 0.005, 0.012)]
    loose = [p[edges.measure(sheet.sample(sheet.points, p))[0] > 0.45 * step] for p in [*loose, *lines]]
    rails, last = [], sheet.points.shape[1] - 1.0
    for seam in seams:
        point, normal = sheet.place(seam.grid)
        side = np.cross(normal, np.gradient(point, axis=0))
        side /= np.linalg.norm(side, axis=1, keepdims=True)
        for sign in (1, -1):
            for row in FILLET_ROWS:
                rail = sheet.shift(seam.grid, sign * side * (seam.gap / 2 + seam.radius * row))
                for end in (0, -1):
                    if seam.grid[end, 1] in (0.0, last):
                        rail[end, 1] = seam.grid[end, 1]
                if row:
                    loose.append(rail[edges.measure(sheet.sample(sheet.points, rail))[0] > seam.radius * row * 0.8])
                else:
                    rails.append(rail)
    starts = np.cumsum([0] + [len(r) for r in rails])
    border = [(int(s + k), int(s + k + 1)) for s, r in zip(starts, rails) for k in range(len(r) - 1)]
    grid = np.concatenate(rails + loose)
    border += _outline(grid, len(sheet.points) - 1.0, last)
    points, sides, faces, _, origin, _ = delaunay_2d_cdt([Vector(p) for p in sheet.flatten(grid).tolist()], border, [], 1, 1e-6, True)
    grid = sheet.unflatten(np.array([tuple(p) for p in points]))
    fixed = np.array([side for side, source in zip(sides, origin) if source])
    return grid, _relax(sheet.sample(sheet.points, grid), np.array(faces), fixed)


def _relax(points: Array, faces: Array, fixed: Array) -> Array:
    """Gira diagonales hasta que los triángulos son buenos en 3D: el plano desarrollado los deforma en los extremos del coche."""
    size = len(points)
    code = lambda pairs: pairs.min(axis=1) * size + pairs.max(axis=1)
    locked = np.unique(code(fixed))
    faces = faces.copy()
    for _ in range(RELAX_STEPS):
        sides = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
        apex, owner, key = np.concatenate([faces[:, 2], faces[:, 0], faces[:, 1]]), np.tile(np.arange(len(faces)), 3), code(sides)
        order = np.argsort(key, kind="stable")
        pair = np.flatnonzero(key[order][1:] == key[order][:-1])
        one, two = order[pair], order[pair + 1]
        free = ~np.isin(key[one], locked)
        one, two = one[free], two[free]
        (a, b), c, d = sides[one].T, apex[one], apex[two]
        excess = _angle(points, a, c, b) + _angle(points, a, d, b) - np.pi
        bad = np.flatnonzero((excess > 1e-3) & (c != d))
        bad = bad[np.argsort(-excess[bad])]
        both = np.column_stack([owner[one[bad]], owner[two[bad]]])
        first = np.full(len(faces), len(bad))
        np.minimum.at(first, both.ravel(), np.repeat(np.arange(len(bad)), 2))
        chosen = (first[both] == np.arange(len(bad))[:, None]).all(axis=1)
        if not chosen.any():
            break
        k, (f, g) = bad[chosen], both[chosen].T
        faces[f], faces[g] = np.column_stack([a[k], d[k], c[k]]), np.column_stack([d[k], b[k], c[k]])
    return faces


def _angle(points: Array, start: Array, corner: Array, end: Array) -> Array:
    one, two = points[start] - points[corner], points[end] - points[corner]
    return np.arctan2(np.linalg.norm(np.cross(one, two), axis=1), (one * two).sum(axis=1))


def _outline(grid: Array, end_row: float, end_column: float) -> list[tuple[int, int]]:
    """Aristas del contorno de la rejilla, que en el plano desarrollado no es convexo."""
    result = []
    for axis, limit in ((1, end_column), (0, end_row)):
        for value in (0.0, limit):
            index = np.flatnonzero(np.abs(grid[:, axis] - value) < 1e-9)
            index = index[np.argsort(grid[index, 1 - axis])]
            result += [(int(a), int(b)) for a, b in zip(index, index[1:])]
    return result


def _lattice(sheet: Sheet, step: float) -> Array:
    """Puntos casi equidistantes sobre toda la superficie, con los bordes de la rejilla incluidos."""
    last = sheet.points.shape[1] - 1
    result = []
    for row in np.interp(np.linspace(0, sheet.u[-1], int(sheet.u[-1] / step)), sheet.u, np.arange(len(sheet.u))):
        line = sheet.sample(sheet.points, np.column_stack([np.full(last + 1, row), np.arange(last + 1)]))
        lengths = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
        columns = np.interp(np.linspace(0, lengths[-1], max(int(lengths[-1] / step), 3)), lengths, np.arange(last + 1))
        result.append(np.column_stack([np.full(len(columns), row), columns]))
    return np.concatenate(result)


def _components(faces: Array, count: int) -> Array:
    label = np.arange(count)
    pairs = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]]])
    while True:
        low = np.minimum(label[pairs[:, 0]], label[pairs[:, 1]])
        after = label.copy()
        np.minimum.at(after, pairs[:, 0], low)
        np.minimum.at(after, pairs[:, 1], low)
        after = after[after]
        if np.array_equal(after, label):
            return label
        label = after


def _finish(name: str, faces: Array, grid: Array, points: Array, normals: Array, edges: _Edges, sink: float, depth: float, last: int) -> Piece:
    """Redondea el canto, añade la pestaña interior y orienta las caras hacia fuera."""
    used, faces = np.unique(faces, return_inverse=True)
    faces = faces.reshape(-1, 3)
    grid, base, normal = grid[used], points[used], normals[used]
    central = (grid[:, 1] < 1e-3) | (grid[:, 1] > last - 1e-3)
    margin, index, foot = edges.measure(base)
    radius = edges.radius[index]
    lack = np.clip(radius - np.maximum(margin, 0), 0, radius)
    outward = foot - base
    outward -= (outward * normal).sum(1, keepdims=True) * normal
    outward /= np.maximum(np.linalg.norm(outward, axis=1, keepdims=True), 1e-9)
    sine = (lack / radius)[:, None]
    place = base - normal * (radius - np.sqrt(radius**2 - lack**2) + sink)[:, None]
    shade = normal * np.sqrt(1 - sine**2 * 0.998) + outward * sine
    place[central, 1], shade[central, 1] = 0.0, 0.0
    shade /= np.linalg.norm(shade, axis=1, keepdims=True)
    a, b, c = (place[faces[:, k]] for k in range(3))
    faces = np.where((np.cross(b - a, c - a) * shade[faces].sum(1)).sum(1)[:, None] < 0, faces[:, ::-1], faces)

    sides = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    keys = np.sort(sides, axis=1)
    _, inverse, count = np.unique(keys, axis=0, return_inverse=True, return_counts=True)
    border = sides[(count[inverse.ravel()] == 1) & ~central[sides].all(axis=1)]
    rim, order = np.unique(border, return_inverse=True)
    order = order.reshape(-1, 2) + len(place)
    lower = place[rim] - normal[rim] * depth
    lower[central[rim], 1] = 0.0
    flange = [(int(p), int(q), int(q) + len(rim), int(p) + len(rim)) for q, p in order]
    vertices = np.concatenate([place, place[rim], lower])
    facing = outward[rim] * np.sign(depth)
    shading = np.concatenate([shade, facing, facing])
    return Piece(name, vertices, [tuple(f) for f in faces.tolist()] + flange, shading, bool(central.any()))


def whole(piece: Piece) -> list[tuple[str, Array, list[tuple[int, ...]], Array]]:
    """Pieza completa: una sola si cruza el centro del coche, o izquierda y derecha si no."""
    flip = np.array([1.0, -1.0, 1.0])
    other = [f[::-1] for f in piece.faces]
    if not piece.centered:
        return [(f"{piece.name}_L", piece.vertices, piece.faces, piece.normals), (f"{piece.name}_R", piece.vertices * flip, other, piece.normals * flip)]
    size = len(piece.vertices)
    twin = np.where(np.abs(piece.vertices[:, 1]) < 1e-9, np.arange(size), np.arange(size) + size)
    vertices = np.concatenate([piece.vertices, piece.vertices * flip])
    faces = piece.faces + [tuple(int(twin[i]) for i in f) for f in other]
    return [(piece.name, vertices, faces, np.concatenate([piece.normals, piece.normals * flip]))]
