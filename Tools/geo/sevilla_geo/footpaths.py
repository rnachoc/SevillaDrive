"""Recorridos de los peatones: líneas junto al bordillo, unidas por los pasos de OSM."""

from collections.abc import Callable, Sequence
from typing import Any, NamedTuple

import numpy as np
import shapely

from .mesh import polygons
from .terrain import Array
from .traffic import STEP_M, Network

# Distancia del que camina al bordillo.
KERB_GAP_M = 1.5
NEAR_M = 45.0
MIN_WALK_M = 25.0
# Hasta dónde se busca la acera al otro lado del paso.
SIDE_M = 5.0
# Un semáforo regula el paso si su línea de detención queda a menos de esta distancia por delante.
GUARDED_M = 22.0
# Los coches paran a esta distancia del centro del paso.
STOP_GAP_M = 3.5


class Crossing(NamedTuple):
    """Paso de peatones: extremos sobre dos recorridos, carriles que corta y semáforos que lo regulan."""

    ends: tuple[tuple[int, float], tuple[int, float]]
    line: Array
    lanes: tuple[tuple[int, float], ...]
    signals: tuple[tuple[int, int], ...]


def walks(paved: Any, footway: Any, near: Any) -> list[Array]:
    """Líneas por las aceras, a KERB_GAP_M del bordillo."""
    border = shapely.union_all([shapely.get_exterior_ring(p) for p in polygons([paved.buffer(KERB_GAP_M, quad_segs=3)])] + [shapely.LineString(r.coords) for p in polygons([paved.buffer(KERB_GAP_M, quad_segs=3)]) for r in p.interiors])
    kept = shapely.line_merge(shapely.intersection(shapely.intersection(border, footway.buffer(-0.4)), near))
    lines = [line.simplify(0.08) for line in shapely.get_parts(kept) if line.length > MIN_WALK_M]
    result = []
    for line in sorted(lines, key=lambda l: (l.bounds, l.length)):
        count = max(int(np.ceil(line.length / STEP_M)), 1)
        result.append(shapely.get_coordinates(line.interpolate(np.linspace(0.0, line.length, count + 1))))
    return result


def _across(spot: Array, axis: Any, reach: float) -> Array:
    s = axis.project(shapely.Point(spot))
    a, b = (np.array(axis.interpolate(np.clip(s + d, 0.0, axis.length)).coords[0]) for d in (-0.8, 0.8))
    along = (b - a) / max(float(np.linalg.norm(b - a)), 1e-9)
    side = np.array([along[1], -along[0]])
    return np.array([spot - side * reach, spot + side * reach])


def _landing(line: Any, tree: shapely.STRtree, paths: Sequence[Any], spot: Any) -> list[tuple[float, int, float]]:
    """Cortes de la línea del paso con los recorridos: distancia a su centro, recorrido y punto de él."""
    middle, hits = line.project(spot), []
    for k in tree.query(line, predicate="intersects"):
        for x, y in shapely.get_coordinates(shapely.intersection(line, paths[k])):
            point = shapely.Point(x, y)
            hits.append((line.project(point) - middle, int(k), paths[k].project(point)))
    return hits


def crossings(spots: Array, axes: Sequence[Any], widths: Sequence[float], routes: Sequence[Array], net: Network) -> list[Crossing]:
    paths, lanes = [shapely.LineString(r) for r in routes], [shapely.LineString(l.points) for l in net.lanes]
    walk_tree, lane_tree, axis_tree = shapely.STRtree(paths), shapely.STRtree(lanes), shapely.STRtree(axes)
    result = []
    for spot in spots:
        point = shapely.Point(spot)
        k = int(axis_tree.nearest(point))
        if axes[k].distance(point) > 1.0:
            continue
        line = shapely.LineString(_across(spot, axes[k], widths[k] / 2 + SIDE_M))
        hits = _landing(line, walk_tree, paths, point)
        left, right = max((h for h in hits if h[0] < 0), default=None), min((h for h in hits if h[0] > 0), default=None)
        if not left or not right:
            continue
        ends = [np.array(paths[h[1]].interpolate(h[2]).coords[0]) for h in (left, right)]
        path = shapely.LineString(ends)
        cut = [(int(i), lanes[i].project(shapely.Point(shapely.get_coordinates(shapely.intersection(path, lanes[i]))[0]))) for i in lane_tree.query(path, predicate="intersects")]
        result.append(Crossing((left[1:], right[1:]), np.array(ends), tuple(sorted((i, round(at, 2)) for i, at in cut)), ()))
    return result


def regulated(passes: Sequence[Crossing], net: Network) -> tuple[list[Crossing], Network]:
    """Une cada paso con sus semáforos. OSM pone un solo nodo para los dos sentidos: la detención se adelanta al paso."""
    cuts: dict[int, list[float]] = {}
    for crossing in passes:
        for i, at in crossing.lanes:
            cuts.setdefault(i, []).append(at)
    lanes = []
    for i, lane in enumerate(net.lanes):
        stops = []
        for stop in lane.stops:
            ahead = [at for at in cuts.get(i, []) if stop.distance - GUARDED_M < at < stop.distance + STOP_GAP_M]
            stops.append(stop._replace(distance=max(min(ahead) - STOP_GAP_M, 0.5) if ahead else stop.distance))
        lanes.append(lane._replace(stops=tuple(sorted(set(stops)))))
    signals = [{(s.controller, s.phase) for i, at in c.lanes for s in lanes[i].stops if 0.0 < at - s.distance < GUARDED_M} for c in passes]
    return [c._replace(signals=tuple(sorted(found))) for c, found in zip(passes, signals)], net._replace(lanes=lanes)


def document(routes: Sequence[Array], passes: Sequence[Crossing], height: Callable[[Array, Array], Array]) -> dict[str, Any]:
    def place(points: Array) -> list[list[float]]:
        return np.round(np.column_stack([points[:, 0], -points[:, 1], height(*points.T)]) * 100.0, 1).tolist()

    return {"walks": [{"points": place(r), "loop": bool(np.hypot(*(r[0] - r[-1])) < 0.1)} for r in routes],
            "crossings": [{"ends": [[k, round(s * 100.0, 1)] for k, s in c.ends], "line": place(c.line), "lanes": [[i, round(s * 100.0, 1)] for i, s in c.lanes], "signals": c.signals} for c in passes]}
