"""Red de tráfico: carriles con su sentido, giros de cada cruce y semáforos, sacados de OSM."""

from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Any, NamedTuple

import numpy as np
import shapely
import shapely.ops

from .osm import OsmData, Tags, Way, drivable_ways, road_width
from .streets import lane_count
from .terrain import Array

# Calles con tráfico simulado. Betis y Pureza no entran: son de un carril y su sentido es el contrario al del circuito.
MAIN = {"primary": 3, "primary_link": 3, "secondary": 2, "secondary_link": 2, "tertiary": 1, "tertiary_link": 1}
# Salida del Altozano para los que vienen del puente: Pureza, en su sentido real.
EXITS = {29471907, 786019235}
REACH_M = 130.0
STEP_M = 2.0
# Los cruces a menos de esta distancia se tratan como uno solo.
CLUSTER_M = 26.0
CLEAR_M = 2.0
RING_LANES = 2
# Lo que un arco de glorieta cede al giro en cada extremo.
RING_TRIM = (6.0, 0.3)
STRAIGHT_DEG = 38.0
BACK_DEG = 150.0
MIN_EDGE_M = 7.0
# Dos giros chocan si sus ejes pasan a menos de un coche de distancia.
CAR_WIDTH_M = 2.0
SIGNAL_AHEAD_M = 45.0
CONTROLLER_M = 48.0
# Un poste modelado obedece a la línea de detención más próxima a la que da la cara.
POST_REACH_M = 45.0
SPEED_KMH = {3: 46.0, 2: 40.0, 1: 34.0}
TURN_KMH = 18.0
ONE_WAY = {"yes", "1", "true"}


class Edge(NamedTuple):
    """Tramo entre dos cruces en un sentido, con sus carriles de derecha a izquierda."""

    nodes: tuple[int, ...]
    line: Array
    lanes: int
    offsets: tuple[float, ...]
    rank: int
    ring: bool
    border: bool


class Stop(NamedTuple):
    distance: float
    controller: int
    phase: int


class Lane(NamedTuple):
    points: Array
    speed: float
    rank: int
    turn: bool
    source: bool = False
    next: tuple[int, ...] = ()
    conflicts: tuple[int, ...] = ()
    stops: tuple[Stop, ...] = ()


class Network(NamedTuple):
    lanes: list[Lane]
    controllers: list[int]
    # Posición y rumbo de cada línea de detención, para emparejar los postes con su fase.
    heads: list[tuple[float, float, float, int, int]]


def resample(points: Array, step: float = STEP_M) -> Array:
    line = shapely.LineString(points)
    count = max(int(np.ceil(line.length / step)), 1)
    return shapely.get_coordinates(line.interpolate(np.linspace(0.0, line.length, count + 1)))


def directions(points: Array) -> Array:
    ahead = np.gradient(points, axis=0)
    return ahead / np.maximum(np.linalg.norm(ahead, axis=1, keepdims=True), 1e-9)


def shift(points: Array, offset: Array | float) -> Array:
    """Desplaza una línea hacia su izquierda."""
    along = directions(points)
    return points + np.column_stack([-along[:, 1], along[:, 0]]) * np.reshape(offset, (-1, 1))


def one_way(tags: Tags) -> bool:
    return tags.get("oneway") in ONE_WAY or tags.get("junction") in ("roundabout", "circular")


def lane_offsets(tags: Tags, forward: bool) -> tuple[float, ...]:
    """Distancia al eje de cada carril del sentido pedido, de derecha a izquierda del que conduce."""
    width = road_width(tags)
    lanes = lane_count(tags, width)
    if one_way(tags):
        size = width / lanes
        if tags.get("junction") in ("roundabout", "circular"):
            return tuple(-width / 2 + (k + 0.5) * size for k in range(min(lanes, RING_LANES)))
        return tuple(-width / 2 + (k + 0.5) * size for k in range(lanes)) if forward else ()
    side = max(lanes // 2, 1)
    size = width / 2 / side
    return tuple(-width / 2 + (k + 0.5) * size for k in range(side))


def main_ways(data: OsmData, near: Any) -> list[Way]:
    return [w for w in drivable_ways(data) if w.id in EXITS or w.tags["highway"] in MAIN and shapely.LineString([data.nodes[n] for n in w.nodes]).intersects(near)]


def _graph(ways: Iterable[Way]) -> dict[int, dict[int, Way]]:
    graph: dict[int, dict[int, Way]] = defaultdict(dict)
    for way in ways:
        for a, b in zip(way.nodes, way.nodes[1:]):
            graph[a][b] = graph[b][a] = way
    return graph


def _same_street(a: Way, b: Way) -> bool:
    return one_way(a.tags) == one_way(b.tags) and a.tags["highway"] == b.tags["highway"] and a.tags.get("junction") == b.tags.get("junction")


def _joints(graph: Mapping[int, Mapping[int, Way]]) -> set[int]:
    """Nodos donde la calle se cruza, acaba o cambia de tipo."""
    return {n for n, near in graph.items() if len(near) != 2 or not _same_street(*near.values())}


def chains(graph: Mapping[int, Mapping[int, Way]], joints: set[int]) -> list[tuple[list[int], list[Way]]]:
    """Tramos entre nudos. Cada uno sale una vez."""
    seen: set[tuple[int, int]] = set()
    result = []
    for start in sorted(joints):
        for step in sorted(graph[start]):
            if (start, step) in seen:
                continue
            nodes, ways = [start, step], [graph[start][step]]
            while nodes[-1] not in joints:
                ahead = next(n for n in graph[nodes[-1]] if n != nodes[-2])
                ways.append(graph[nodes[-1]][ahead])
                nodes.append(ahead)
            seen |= {(nodes[0], nodes[1]), (nodes[-1], nodes[-2])}
            result.append((nodes, ways))
    return result


def _agrees(way: Way, a: int, b: int) -> bool:
    spots = [k for k in range(len(way.nodes) - 1) if way.nodes[k] == a and way.nodes[k + 1] == b]
    return bool(spots)


def edges(data: OsmData, ways: Sequence[Way]) -> list[Edge]:
    graph = _graph(ways)
    result = []
    for nodes, parts in chains(graph, _joints(graph)):
        sizes = [np.hypot(*np.subtract(data.nodes[a], data.nodes[b])) for a, b in zip(nodes, nodes[1:])]
        tags = parts[int(np.argmax([sum(s for s, w in zip(sizes, parts) if w.id == p.id) for p in parts]))].tags
        agrees = _agrees(parts[0], nodes[0], nodes[1])
        ring = tags.get("junction") in ("roundabout", "circular")
        for path, forward in ((nodes, agrees), (nodes[::-1], not agrees)):
            if one_way(tags) and not forward:
                continue
            if offsets := lane_offsets(tags, forward):
                result.append(Edge(tuple(path), np.array([data.nodes[n] for n in path]), len(offsets), offsets, MAIN.get(tags["highway"], 1) + 4 * ring, ring, len(graph[path[0]]) == 1))
    return result


def clusters(items: Sequence[Edge], nodes: Mapping[int, tuple[float, float]]) -> dict[int, int]:
    """Nudo al que pertenece cada nodo. Los unidos por un tramo corto son el mismo, salvo en las glorietas."""
    parent = {n: n for e in items for n in (e.nodes[0], e.nodes[-1])}

    def root(n: int) -> int:
        while parent[n] != n:
            n = parent[n]
        return n

    for edge in items:
        if not edge.ring and shapely.LineString(edge.line).length < CLUSTER_M:
            parent[root(edge.nodes[0])] = root(edge.nodes[-1])
    return {n: root(n) for n in parent}


def _reach(items: Sequence[Edge], group: Mapping[int, int]) -> dict[int, set[int]]:
    """Nodos a los que se llega desde cada uno sin salir de su nudo, respetando los sentidos."""
    inner: dict[int, set[int]] = defaultdict(set)
    for edge in items:
        if group[edge.nodes[0]] == group[edge.nodes[-1]] and not edge.ring:
            inner[edge.nodes[0]].add(edge.nodes[-1])
    result = {}
    for start in group:
        found, queue = {start}, [start]
        while queue:
            for n in inner[queue.pop()] - found:
                found.add(n)
                queue.append(n)
        result[start] = found
    return result


def _trims(items: Sequence[Edge], group: Mapping[int, int], nodes: Mapping[int, tuple[float, float]]) -> dict[int, tuple[Any, float]]:
    """Zona de cada nudo, de la que se retiran los carriles."""
    spots, wide, legs = defaultdict(set), defaultdict(float), defaultdict(set)
    for edge in items:
        for near, far in ((edge.nodes[0], edge.nodes[-1]), (edge.nodes[-1], edge.nodes[0])):
            spots[group[near]].add(nodes[near])
            wide[group[near]] = max(wide[group[near]], abs(edge.offsets[0]) + 1.6)
            legs[group[near]].add(far)
    return {g: shapely.MultiPoint(sorted(spots[g])).convex_hull.buffer(wide[g] + CLEAR_M if len(legs[g]) > 2 else CLEAR_M) for g in spots}


def _cut(edge: Edge, start: Any, end: Any) -> Array | None:
    path = shapely.LineString(edge.line)
    if edge.ring:
        trim = min(RING_TRIM[0], RING_TRIM[1] * path.length)
        return shapely.get_coordinates(shapely.ops.substring(path, trim, path.length - trim))
    inside = [path.project(shapely.Point(c)) for c in shapely.get_coordinates(path.intersection(start.boundary))]
    outside = [path.project(shapely.Point(c)) for c in shapely.get_coordinates(path.intersection(end.boundary))]
    a = max([s for s in inside if s < path.length / 2 + 1.0], default=0.0) if start.contains(path.interpolate(0.0)) else 0.0
    b = min([s for s in outside if s > a], default=path.length) if end.contains(path.interpolate(path.length)) else path.length
    return shapely.get_coordinates(shapely.ops.substring(path, a, b)) if b - a > MIN_EDGE_M else None


def curve(a: Array, b: Array) -> Array:
    """Giro suave entre el final de un carril y el principio de otro."""
    start, end, out, into = a[-1], b[0], directions(a)[-1], directions(b)[0]
    handle = 0.42 * float(np.linalg.norm(end - start))
    t = np.linspace(0.0, 1.0, 25)[:, None]
    points = (1 - t) ** 3 * start + 3 * t * (1 - t) ** 2 * (start + out * handle) + 3 * t**2 * (1 - t) * (end - into * handle) + t**3 * end
    return resample(points, 1.0)


def turn_angle(a: Array, b: Array) -> float:
    """Grados de giro, positivos a la izquierda."""
    u, v = directions(a)[-1], directions(b)[0]
    return float(np.degrees(np.arctan2(u[0] * v[1] - u[1] * v[0], u @ v)))


def pairings(lanes_in: int, lanes_out: int, angle: float) -> list[tuple[int, int]]:
    """Carriles que se unen en un giro; el 0 es el de la derecha."""
    if abs(angle) < STRAIGHT_DEG:
        return [(k, min(k, lanes_out - 1)) for k in range(lanes_in)]
    count = max(min(lanes_in // 2, lanes_out), 1)
    return [(k, k) if angle < 0 else (lanes_in - 1 - k, lanes_out - 1 - k) for k in range(count)]


def _conflicts(turns: Sequence[tuple[int, Array]]) -> list[tuple[int, ...]]:
    shapes = [shapely.LineString(p).buffer(CAR_WIDTH_M / 2, cap_style="flat") for _, p in turns]
    tree = shapely.STRtree(shapes)
    return [tuple(sorted(turns[int(j)][0] for j in tree.query(shape, predicate="intersects") if j != k)) for k, shape in enumerate(shapes)]


def _signal_nodes(data: OsmData, document: Mapping[str, Any]) -> dict[int, str]:
    found = {}
    for element in document["elements"]:
        tags = element.get("tags") or {}
        if element["type"] == "node" and tags.get("highway") == "traffic_signals":
            found[element["id"]] = tags.get("traffic_signals:direction") or tags.get("direction") or ""
    return found


def _groups(points: Array, reach: float) -> list[int]:
    """Agrupa por cercanía encadenada."""
    group = list(range(len(points)))
    for i in range(len(points)):
        for j in range(i):
            if np.hypot(*(points[i] - points[j])) < reach and group[i] != group[j]:
                old, new = group[i], group[j]
                group = [new if g == old else g for g in group]
    order = {g: k for k, g in enumerate(dict.fromkeys(group))}
    return [order[g] for g in group]


def phase_of(yaws: Sequence[float]) -> list[int]:
    """Los accesos enfrentados pasan a la vez y los que se cruzan, en otra fase."""
    if not yaws:
        return []
    axis = np.radians(yaws[0])
    return [0 if abs(np.cos(np.radians(y) - axis)) > np.cos(np.radians(45.0)) else 1 for y in yaws]


def signals(data: OsmData, document: Mapping[str, Any], items: Sequence[Edge], ways: Sequence[Way], kept: Mapping[int, Array]) -> tuple[dict[int, list[Stop]], list[int], list[tuple[float, float, float, int, int]]]:
    """Líneas de detención de cada tramo, número de fases de cada cruce y postes a los que dan servicio."""
    nodes, owners = _signal_nodes(data, document), {(a, b): w for w in ways for a, b in zip(w.nodes, w.nodes[1:])}
    found = []
    for index, line in kept.items():
        edge, path = items[index], shapely.LineString(line)
        whole = shapely.LineString(edge.line)
        for k, node in enumerate(edge.nodes):
            if node not in nodes:
                continue
            forward = (edge.nodes[k - 1], node) in owners if k else (node, edge.nodes[1]) in owners
            s, tag = whole.project(shapely.Point(data.nodes[node])), nodes[node]
            leaving = s < SIGNAL_AHEAD_M and whole.length - s > SIGNAL_AHEAD_M
            if tag in ("forward", "backward") and (tag == "forward") != forward or k == 0 or not tag and leaving and not one_way_edge(edge, items):
                continue
            stop = min(path.project(shapely.Point(data.nodes[node])), path.length)
            if stop > MIN_EDGE_M:
                stop = path.length if path.length - stop < 6.0 else stop
                along = directions(resample(line))[min(int(stop / STEP_M), len(resample(line)) - 1)]
                found.append((index, stop, np.array(path.interpolate(stop).coords[0]), float(np.degrees(np.arctan2(along[1], along[0])))))
    if not found:
        return {}, [], []
    group = _groups(np.array([f[2] for f in found]), CONTROLLER_M)
    stops, heads, phases = defaultdict(list), [], [1] * (max(group) + 1)
    for controller in range(len(phases)):
        mine = [f for f, g in zip(found, group) if g == controller]
        for (index, s, spot, yaw), phase in zip(mine, phase_of([f[3] for f in mine])):
            stops[index].append(Stop(s, controller, phase))
            heads.append((float(spot[0]), float(spot[1]), yaw, controller, phase))
            phases[controller] = max(phases[controller], phase + 1)
    return {k: sorted(set(v)) for k, v in stops.items()}, phases, heads


def one_way_edge(edge: Edge, items: Sequence[Edge]) -> bool:
    return not any(other.nodes == edge.nodes[::-1] for other in items)


def network(data: OsmData, document: Mapping[str, Any], circuit: Any, outside: Any) -> Network:
    """Red completa a menos de REACH_M del circuito, sin las calles de `outside`."""
    ways = main_ways(data, shapely.difference(circuit, outside).buffer(REACH_M))
    items = edges(data, ways)
    group = clusters(items, data.nodes)
    zones, reach = _trims(items, group, data.nodes), _reach(items, group)
    kept = {k: line for k, e in enumerate(items) if (group[e.nodes[0]] != group[e.nodes[-1]] or e.ring or shapely.LineString(e.line).length >= CLUSTER_M) and (line := _cut(e, zones[group[e.nodes[0]]], zones[group[e.nodes[-1]]])) is not None}
    stops, phases, heads = signals(data, document, items, ways, kept)
    lanes: list[Lane] = []
    index: dict[int, list[int]] = {}
    for k, line in kept.items():
        path = resample(line)
        index[k] = list(range(len(lanes), len(lanes) + items[k].lanes))
        lanes += [Lane(shift(path, offset), SPEED_KMH[min(items[k].rank, 3)] if not items[k].ring else TURN_KMH + 8, items[k].rank, False, items[k].border, stops=tuple(stops.get(k, ()))) for offset in items[k].offsets]
    after: dict[int, list[int]] = defaultdict(list)
    turns: list[tuple[int, Array]] = []
    for a in kept:
        ways_out = [b for b in kept if items[b].nodes[0] in reach[items[a].nodes[-1]] and items[b].nodes != items[a].nodes[::-1] and not (items[a].ring and items[b].ring and items[a].nodes[-1] != items[b].nodes[0])]
        angles = {b: turn_angle(lanes[index[a][0]].points, lanes[index[b][0]].points) for b in ways_out}
        chosen = [(b, i, j) for b in ways_out if abs(angles[b]) < BACK_DEG for i, j in pairings(items[a].lanes, items[b].lanes, angles[b])]
        for lost in sorted(set(range(items[a].lanes)) - {i for _, i, _ in chosen}):
            if chosen:
                b, i, j = min(chosen, key=lambda c: abs(c[1] - lost))
                chosen.append((b, lost, j))
        for b, i, j in chosen:
            path = curve(lanes[index[a][i]].points, lanes[index[b][j]].points)
            bend = abs(angles[b])
            speed = TURN_KMH if bend > STRAIGHT_DEG else min(lanes[index[a][i]].speed, lanes[index[b][j]].speed)
            turns.append((len(lanes), path))
            after[index[a][i]].append(len(lanes))
            lanes.append(Lane(path, speed, items[a].rank, True, next=(index[b][j],)))
    for (k, _), hits in zip(turns, _conflicts(turns)):
        lanes[k] = lanes[k]._replace(conflicts=hits)
    lanes = [lane._replace(next=tuple(after[k])) if not lane.turn else lane for k, lane in enumerate(lanes)]
    ends = {n for k in kept if items[k].nodes[-1] in _tips(items) for n in index[k]}
    return pruned(Network(lanes, phases, heads), ends)


def _tips(items: Sequence[Edge]) -> set[int]:
    """Nodos en los que acaba la red."""
    legs = defaultdict(set)
    for edge in items:
        legs[edge.nodes[0]].add(edge.nodes[-1])
        legs[edge.nodes[-1]].add(edge.nodes[0])
    return {n for n, near in legs.items() if len(near) == 1}


def pruned(net: Network, ends: set[int]) -> Network:
    """Deja solo los carriles por los que se puede entrar en la red y salir de ella."""
    before = defaultdict(set)
    for k, lane in enumerate(net.lanes):
        for n in lane.next:
            before[n].add(k)

    def flood(start: Iterable[int], step: Callable[[int], Iterable[int]]) -> set[int]:
        found = set(start)
        queue = list(found)
        while queue:
            fresh = set(step(queue.pop())) - found
            found |= fresh
            queue += fresh
        return found

    keep = sorted(flood((k for k, l in enumerate(net.lanes) if l.source), lambda k: net.lanes[k].next) & flood(ends, lambda k: before[k]))
    new = {old: k for k, old in enumerate(keep)}
    pick = lambda items: tuple(new[i] for i in items if i in new)
    return net._replace(lanes=[net.lanes[k]._replace(next=pick(net.lanes[k].next), conflicts=pick(net.lanes[k].conflicts)) for k in keep])


def posts(places: Mapping[str, Sequence[Any]], net: Network) -> list[tuple[str, int, int, int]]:
    """Semáforo que gobierna cada poste modelado: pieza, número en su lista, cruce y fase."""
    result = []
    for name in sorted(n for n in places if n.startswith("Semaforo")):
        for k, place in enumerate(places[name]):
            facing = [(float(np.hypot(place.x - x, place.y - y)), c, p) for x, y, yaw, c, p in net.heads if np.cos(np.radians(place.yaw - yaw)) < -0.5]
            if facing and min(facing)[0] < POST_REACH_M:
                result.append((name, k, *min(facing)[1:]))
    return result


def _smooth(values: Array, reach: int) -> Array:
    weights = np.hanning(2 * reach + 3)[1:-1]
    return np.convolve(np.pad(values, reach, mode="edge"), weights / weights.sum(), mode="valid")


def driving_line(data: OsmData, circuit: Any, step: float) -> Array:
    """Trazada del circuito por su carril de la derecha: el eje de una calle de doble sentido pisa a los que vienen de frente."""
    points = resample(shapely.get_coordinates(circuit), step)
    ways = drivable_ways(data)
    tree = shapely.STRtree([shapely.LineString([data.nodes[n] for n in w.nodes]) for w in ways])
    along, wanted = directions(points), np.zeros(len(points))
    for k, point in enumerate(points):
        best = [int(i) for i in tree.query(shapely.Point(point).buffer(0.8), predicate="intersects")]
        if not best:
            continue
        way = max((ways[i] for i in best), key=lambda w: road_width(w.tags))
        if not one_way(way.tags):
            offsets = lane_offsets(way.tags, True)
            wanted[k] = offsets[len(offsets) // 2]
        elif way.tags["highway"] in MAIN:
            line = shapely.LineString([data.nodes[n] for n in way.nodes])
            s = line.project(shapely.Point(point))
            ahead = np.subtract(line.interpolate(min(s + 1.0, line.length)).coords[0], line.interpolate(max(s - 1.0, 0.0)).coords[0])
            wanted[k] = lane_offsets(way.tags, True)[0] if ahead @ along[k] > 0 else 0.0
    return shift(points, _smooth(wanted, max(int(14.0 / step), 1)))


def document(net: Network, height: Callable[[Array, Array], Array]) -> dict[str, Any]:
    """Red para Unreal: centímetros y eje Y hacia el sur."""
    def place(points: Array) -> list[list[float]]:
        return np.round(np.column_stack([points[:, 0], -points[:, 1], height(*points.T)]) * 100.0, 1).tolist()

    rows = [{"points": place(l.points), "speed": round(l.speed / 0.036, 1), "rank": l.rank, "turn": l.turn, "source": l.source, "next": l.next, "conflicts": l.conflicts, "stops": [[round(s.distance * 100.0, 1), s.controller, s.phase] for s in l.stops]} for l in net.lanes]
    return {"lanes": rows, "controllers": net.controllers, "heads": [[round(x * 100, 1), round(-y * 100, 1), round(-yaw, 2), c, p] for x, y, yaw, c, p in net.heads]}
