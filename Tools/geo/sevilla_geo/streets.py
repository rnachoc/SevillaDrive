"""Calles fuera de Betis y del puente: calzada llevada al bordillo medido, aceras elevadas, zonas verdes y marcas viales. No usa datos del Catastro."""

from collections import defaultdict
from collections.abc import Iterable, Sequence
from typing import Any

import numpy as np
import shapely
import shapely.ops

from .betis import KERB_M, smooth
from .ground import SurfaceHeights
from .mesh import SNAP_M, Array, HeightFn, cut, drape, meet, polygons
from .osm import OsmData, Road, _relation_area, _ring

KERB_LINES = ("160101",)
PLANTERS = "197221"
MARKS = "197149"
# Lo que se busca el bordillo municipal a cada lado del borde que da OSM.
REACH_M = 4.0
SAMPLE_M = 1.0
# Tramo en el que el ajuste se va apagando al acercarse a lo que ya está medido aparte.
BLEND_M = 8.0
SPIKE_M = 0.45
CORNER_M = 1.6
CORNER_SHARE = 0.8
SMOOTH_SAMPLES = 9
PARALLEL = 0.9
MIN_SHIFT_SHARE = 0.55
KERB_WIDTH_M = 0.16
RAMP_M = 1.6
CROSSING_RADIUS_M = 2.2
# Calles de plataforma única, sin bordillo.
FLUSH_KINDS = ("living_street", "service")
PATH_HALF_M = {"footway": 1.1, "path": 0.8, "cycleway": 1.2, "pedestrian": 2.0, "steps": 1.5}
PAINT_M = 0.012
LINE_M = 0.12
DASH_M = (4.0, 9.5)
ZEBRA_LENGTH_M = 4.0
ZEBRA_STRIPE_M = 0.5
EDGE_GAP_M = 0.35
MIN_GREEN_M2 = 6.0
# Tamaño de los trozos en que se parten las zonas llanas, para buscar deprisa la más cercana.
# Franjas de un paso: distancia entre los dos extremos sin cerrar y superficie.
STRIPE_GAP_M = (0.3, 0.8)
STRIPE_M2 = (0.4, 4.0)
PIECE_M = 40.0


def _directions(points: Array) -> Array:
    along = np.roll(points, -1, axis=0) - np.roll(points, 1, axis=0)
    return along / np.maximum(np.linalg.norm(along, axis=1), 1e-9)[:, None]


def _shifts(points: Array, along: Array, segments: Array, tree: Any) -> Array:
    """Distancia con signo de cada punto al bordillo más próximo que corre paralelo; NaN si no hay."""
    normals = np.column_stack([along[:, 1], -along[:, 0]])
    rays = shapely.linestrings(np.stack([points - normals * REACH_M, points + normals * REACH_M], axis=1))
    ray, line = tree.query(rays, predicate="intersects")
    result = np.full(len(points), np.nan)
    if len(ray) == 0:
        return result
    ends = shapely.get_coordinates(segments[line]).reshape(-1, 2, 2)
    way = ends[:, 1] - ends[:, 0]
    way /= np.linalg.norm(way, axis=1)[:, None]
    aligned = np.abs((way * along[ray]).sum(1)) > PARALLEL
    ray, ends, way = ray[aligned], ends[aligned], way[aligned]
    across = np.column_stack([way[:, 1], -way[:, 0]])
    shift = ((ends[:, 0] - points[ray]) * across).sum(1) / (normals[ray] * across).sum(1)
    for k in np.argsort(-np.abs(shift)):
        result[ray[k]] = shift[k]
    return result


def _settle(shift: Array) -> Array:
    """Mediana móvil: un hueco suelto toma el valor de sus vecinos y un tramo sin bordillo se queda como está."""
    half = SMOOTH_SAMPLES // 2
    window = np.stack([np.roll(shift, k) for k in range(-half, half + 1)])
    known = np.isfinite(window).mean(axis=0)
    with np.errstate(all="ignore"):
        middle = np.array([np.nanmedian(row) if np.isfinite(row).any() else 0.0 for row in window.T])
    result = np.where(known >= MIN_SHIFT_SHARE, middle, 0.0)
    kernel = np.array([0.25, 0.5, 0.25])
    return np.convolve(np.r_[result[-1], result, result[0]], kernel, "valid")


def without_spikes(area: Any) -> Any:
    """Quita del borde los picos y las rendijas más estrechos que dos veces SPIKE_M."""
    for step in (SPIKE_M, -2 * SPIKE_M, SPIKE_M):
        area = area.buffer(step, join_style="mitre", mitre_limit=2.0)
    return area


def round_corners(area: Any) -> Any:
    """Redondea las esquinas de las manzanas. Las medianas e isletas, que perderían demasiado, se quedan como están."""
    result = []
    for polygon in polygons(area):
        holes = [shapely.Polygon(ring) for ring in polygon.interiors]
        rounded = [hole.buffer(-CORNER_M).buffer(CORNER_M, quad_segs=4) for hole in holes]
        kept = [new if new.area > CORNER_SHARE * hole.area else hole for hole, new in zip(holes, rounded)]
        shell = shapely.Polygon(polygon.exterior).buffer(CORNER_M).buffer(-CORNER_M, quad_segs=4)
        result.append(shell.difference(shapely.union_all(kept)) if kept else shell)
    return shapely.union_all(result)


def to_kerb(road: Any, kerbs: Sequence[Array], fixed: Any) -> Any:
    """Lleva el borde de la calzada al bordillo municipal cuando lo hay cerca. `fixed` no se toca."""
    segments = shapely.linestrings(np.concatenate([np.stack([line[:-1], line[1:]], axis=1) for line in kerbs]))
    segments = segments[shapely.length(segments) > 0.05]
    tree = shapely.STRtree(segments)
    moved = []
    for polygon in polygons(road):
        rings = []
        for ring in (polygon.exterior, *polygon.interiors):
            points = shapely.get_coordinates(ring.segmentize(SAMPLE_M))[:-1]
            along = _directions(points)
            shift = _settle(_shifts(points, along, segments, tree))
            if not fixed.is_empty:
                shift = shift * smooth((shapely.distance(fixed, shapely.points(points)) - REACH_M) / BLEND_M)
            rings.append(points + np.column_stack([along[:, 1], -along[:, 0]]) * shift[:, None])
        shell = shapely.make_valid(shapely.Polygon(rings[0]))
        holes = [shapely.make_valid(shapely.Polygon(r)) for r in rings[1:]]
        moved.append(shapely.difference(shell, shapely.union_all(holes)) if holes else shell)
    joined = round_corners(without_spikes(shapely.union_all(moved))).simplify(0.04)
    joined = shapely.union_all([joined, shapely.intersection(road, fixed.buffer(SPIKE_M))])
    return shapely.set_precision(shapely.union_all([p for p in polygons(joined) if p.area > 1.0]), SNAP_M)


def crossings(data: OsmData, document: dict[str, Any]) -> Array:
    """Pasos de peatones marcados en OSM, en metros locales."""
    spots = [data.nodes[e["id"]] for e in document["elements"] if e["type"] == "node" and (e.get("tags") or {}).get("highway") == "crossing" and e["tags"].get("crossing") not in ("no", "unmarked")]
    return np.array(spots).reshape(-1, 2)


def _pieces(areas: Iterable[Any]) -> list[Any]:
    result = []
    for area in polygons(list(areas)):
        x0, y0, x1, y1 = area.bounds
        gx, gy = (g.ravel() for g in np.meshgrid(np.arange(x0, x1, PIECE_M), np.arange(y0, y1, PIECE_M)))
        result += list(polygons(shapely.intersection(area, shapely.box(gx, gy, gx + PIECE_M, gy + PIECE_M))))
    return result


def footway_height(base: HeightFn, roads: Iterable[Road], ramps: Array, level: Any) -> HeightFn:
    """Cota de la acera: un bordillo por encima de la calzada, rebajada en los pasos, en las calles de plataforma única y junto a `level`."""
    low = [r.line.buffer(r.width / 2 + 0.5) for r in roads if r.kind in FLUSH_KINDS]
    low += [shapely.Point(p).buffer(CROSSING_RADIUS_M) for p in ramps] + list(shapely.get_parts(level))
    tree = shapely.STRtree(_pieces(low))

    def height(xs: Array, ys: Array) -> Array:
        points = shapely.points(np.asarray(xs).ravel(), np.asarray(ys).ravel())
        away = np.full(len(points), RAMP_M)
        index, distance = tree.query_nearest(points, max_distance=RAMP_M, return_distance=True, all_matches=False)
        away[index[0]] = distance
        return base(xs, ys) + KERB_M * smooth(away / RAMP_M).reshape(np.shape(xs))
    return height


def green(data: OsmData, planters: Sequence[Array], streets: OsmData) -> tuple[Any, Any]:
    """Césped y albero. En los parques, los paseos de OSM se quedan en albero."""
    lawns, parks = [], []
    areas = [(way.tags, _ring(data, way)) for way in data.ways.values()] + [(r.get("tags", {}), _relation_area(data, r)) for r in data.relations]
    for tags, area in areas:
        if area is None or not tags:
            continue
        if tags.get("leisure") == "park":
            parks.append(area)
        elif tags.get("landuse") or tags.get("leisure") == "garden" or tags.get("natural"):
            lawns.append(area)
    lawns += [p for line in planters if len(line) > 3 and np.allclose(line[0], line[-1], atol=0.05) and (p := shapely.make_valid(shapely.Polygon(line))).area > MIN_GREEN_M2]
    paths = [shapely.LineString([streets.nodes[n] for n in way.nodes]).buffer(PATH_HALF_M[way.tags["highway"]]) for way in streets.ways.values() if way.tags.get("highway") in PATH_HALF_M and len(way.nodes) > 1]
    walks = shapely.union_all(paths)
    grass = shapely.union_all(lawns).difference(walks)
    return grass, shapely.union_all(parks).difference(grass)


def split_land(land: Any, road: Any, grass: Any, sand: Any) -> tuple[Any, list[tuple[str, str, Any]]]:
    """Separa del suelo el bordillo, el césped y el albero."""
    kerb = meet(land, road.buffer(KERB_WIDTH_M, join_style="mitre", mitre_limit=2.0))
    rest = cut(land, kerb)
    lawn = meet(rest, shapely.set_precision(grass, SNAP_M))
    rest = cut(rest, lawn)
    park = meet(rest, shapely.set_precision(sand, SNAP_M))
    return cut(rest, park), [("Bordillos", "Granito", kerb), ("Cesped", "Cesped", lawn), ("Albero", "Albero", park)]


def lane_count(tags: dict[str, str], width: float) -> int:
    lanes = tags.get("lanes", "")
    return int(lanes) if lanes.isdigit() else max(int(width // 3.2), 1)


def _dashes(line: Any, offset: float) -> list[Any]:
    paths = shapely.get_parts(line.offset_curve(offset) if abs(offset) > 0.01 else line)
    return [shapely.ops.substring(path, a, a + DASH_M[0]).buffer(LINE_M / 2, cap_style="flat") for path in paths for a in np.arange(2.0, path.length - DASH_M[0], DASH_M[1])]


def junctions(data: OsmData, roads: Iterable[Road]) -> Any:
    """Superficie de los cruces, que no lleva separación de carriles."""
    meets: dict[int, list[float]] = defaultdict(list)
    for road in roads:
        nodes = data.ways[road.id].nodes
        for k, node in enumerate(nodes):
            meets[node] += [road.width] * (1 if k in (0, len(nodes) - 1) else 2)
    return shapely.union_all([shapely.Point(data.nodes[n]).buffer(max(w) / 2 + 1.5) for n, w in meets.items() if len(w) > 2])


def lane_lines(data: OsmData, roads: Iterable[Road], near: Any) -> list[Any]:
    """Separación de carriles: doble continua entre sentidos y discontinua entre carriles. El número de carriles es de OSM."""
    strips = []
    for road in roads:
        lanes = lane_count(data.ways[road.id].tags, road.width)
        if lanes < 2 or road.kind in FLUSH_KINDS or not road.line.intersects(near):
            continue
        lane, both = road.width / lanes, not {data.ways[road.id].tags.get("oneway"), data.ways[road.id].tags.get("junction")} & {"yes", "roundabout"}
        for k in range(1, lanes):
            offset = (k - lanes / 2) * lane
            if both and lanes % 2 == 0 and k == lanes // 2:
                strips += [road.line.offset_curve(s * 0.14).buffer(LINE_M / 2, cap_style="flat") for s in ((-1, 1) if lanes > 2 else (0.01,))]
            else:
                strips += _dashes(road.line, offset)
    return strips


def zebras(spots: Array, roads: Sequence[Road], near: Any) -> tuple[list[Any], list[Any]]:
    """Franjas de cada paso de peatones y la zona que dejan libre las demás líneas."""
    tree = shapely.STRtree([r.line for r in roads])
    stripes, clear = [], []
    for spot in shapely.points(spots):
        if not near.contains(spot):
            continue
        index = int(tree.nearest(spot))
        line, width = roads[index].line, roads[index].width
        if line.distance(spot) > 1.0 or roads[index].kind in FLUSH_KINDS:
            continue
        s = line.project(spot)
        a, b = (np.array(line.interpolate(np.clip(s + d, 0, line.length)).coords[0]) for d in (-0.6, 0.6))
        along = (b - a) / max(float(np.linalg.norm(b - a)), 1e-9)
        across, middle = np.array([along[1], -along[0]]), np.array(spot.coords[0])
        box = lambda t, n, half, wide: shapely.Polygon([middle + along * (t + i * half) + across * (n + j * wide) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        reach = width / 2 + REACH_M
        stripes += [box(0.0, n, ZEBRA_LENGTH_M / 2, ZEBRA_STRIPE_M / 2) for n in np.arange(-reach, reach, 2 * ZEBRA_STRIPE_M)]
        clear.append(box(0.0, 0.0, ZEBRA_LENGTH_M / 2 + 1.2, reach))
    return stripes, clear


def closed_stripe(points: Array) -> Array:
    """Cierra las franjas de los pasos de peatones, que la cartografía dibuja con un extremo abierto."""
    if len(points) < 4 or not STRIPE_GAP_M[0] < np.linalg.norm(points[0] - points[-1]) < STRIPE_GAP_M[1]:
        return points
    ring = np.vstack([points, points[:1]])
    return ring if STRIPE_M2[0] < shapely.Polygon(ring).area < STRIPE_M2[1] else points


def measured_marks(lines: Iterable[Array]) -> tuple[list[Any], Any]:
    """Marcas de la cartografía municipal: los contornos cerrados son manchas de pintura y el resto, líneas."""
    shapes = []
    single = [shapely.LineString(points) for points in lines if len(points) > 1 and np.ptp(points, axis=0).max() > 0.05]
    joined = shapely.get_parts(shapely.line_merge(shapely.set_precision(shapely.union_all(single, grid_size=SNAP_M), SNAP_M))) if single else []
    for points in (closed_stripe(shapely.get_coordinates(line)) for line in joined):
        closed = len(points) > 3 and np.allclose(points[0], points[-1], atol=0.05)
        shape = shapely.make_valid(shapely.Polygon(points)) if closed else shapely.LineString(points)
        shapes.append(shape if closed and shape.area < 12.0 else (shape.boundary if closed else shape).buffer(LINE_M / 2, cap_style="flat"))
    return shapes, shapely.union_all(shapes).buffer(6.0) if shapes else shapely.Polygon()


def paint(data: OsmData, roads: Sequence[Road], spots: Array, measured: Iterable[Array], road: Any, own: Any, near: Any, deck: Any, heights: SurfaceHeights) -> Array:
    """Todas las marcas de la calzada. `own` es lo que ya pintan Betis y el puente, y `deck`, la calzada de los puentes."""
    drawn, known = measured_marks(measured)
    stripes, clear = zebras(spots, roads, near)
    free = shapely.union_all([known, *clear, junctions(data, roads)])
    lines = shapely.union_all(lane_lines(data, roads, near)).difference(free)
    walks = shapely.union_all(stripes).difference(known)
    marks = shapely.union_all([*drawn, lines, walks]).difference(own)
    inside = shapely.union_all([road, deck]).buffer(-EDGE_GAP_M).intersection(near)
    layers = ((shapely.difference(inside, deck), heights.on_ground), (shapely.intersection(inside, deck), heights.on_deck))
    return np.concatenate([drape(shapely.set_precision(marks.intersection(region), SNAP_M), lambda xs, ys, z=height: z(xs, ys) + PAINT_M) for region, height in layers])
