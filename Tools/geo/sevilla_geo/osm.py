"""Lee osm.json y extrae calles, río, puentes y el recorrido del circuito.

Las coordenadas de salida son locales, en metros: x hacia el este, y hacia el norte.
"""

import heapq
import json
import math
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path
from typing import Any, NamedTuple

import numpy as np
import shapely
from pyproj import Transformer
from shapely.geometry import LineString, MultiPolygon, Polygon
from shapely.ops import polygonize, unary_union

from .config import EPSG, ORIGIN

Point = tuple[float, float]
Tags = dict[str, str]

# Ancho de calzada en metros cuando OSM no da ni ancho ni carriles.
DEFAULT_WIDTH_M = {
    "primary": 10.0,
    "secondary": 9.0,
    "tertiary": 7.0,
    "primary_link": 5.0,
    "secondary_link": 5.0,
    "tertiary_link": 5.0,
    "unclassified": 6.0,
    "residential": 5.5,
    "living_street": 4.5,
    "service": 4.0,
}
LANE_WIDTH_M = 3.25
MIN_WIDTH_M = 4.0


class Way(NamedTuple):
    id: int
    nodes: tuple[int, ...]
    tags: Tags


class OsmData(NamedTuple):
    nodes: dict[int, Point]
    ways: dict[int, Way]
    relations: list[dict[str, Any]]


class Road(NamedTuple):
    id: int
    name: str
    kind: str
    width: float
    bridge: bool
    line: LineString


class Bridge(NamedTuple):
    name: str
    deck: Polygon
    axis: LineString


def parse(document: dict[str, Any]) -> OsmData:
    elements = document["elements"]
    to_local = Transformer.from_crs(4326, EPSG, always_xy=True)
    raw_nodes = [e for e in elements if e["type"] == "node"]
    xs, ys = to_local.transform([n["lon"] for n in raw_nodes], [n["lat"] for n in raw_nodes])
    nodes = {n["id"]: (x - ORIGIN[0], y - ORIGIN[1]) for n, x, y in zip(raw_nodes, xs, ys)}
    ways = {e["id"]: Way(e["id"], tuple(e["nodes"]), e.get("tags", {})) for e in elements if e["type"] == "way"}
    return OsmData(nodes, ways, [e for e in elements if e["type"] == "relation"])


def load(path: Path) -> OsmData:
    return parse(json.loads(path.read_text(encoding="utf-8")))


def tagged(document: dict[str, Any]) -> list[tuple[Any, Tags]]:
    """Centro y etiquetas de cada elemento de una consulta pedida con `out center`."""
    elements = [e for e in document["elements"] if "tags" in e]
    spots = [e.get("center", e) for e in elements]
    xs, ys = Transformer.from_crs(4326, EPSG, always_xy=True).transform([s["lon"] for s in spots], [s["lat"] for s in spots])
    return [(np.array([x - ORIGIN[0], y - ORIGIN[1]]), e["tags"]) for x, y, e in zip(xs, ys, elements)]


def road_width(tags: Tags) -> float:
    try:
        return max(float(tags["width"]), MIN_WIDTH_M)
    except (KeyError, ValueError):
        pass
    default = DEFAULT_WIDTH_M[tags["highway"]]
    if not tags.get("lanes", "").isdigit():
        return default
    # Con un solo carril la calzada real incluye aparcamiento: manda el ancho por defecto.
    return max(int(tags["lanes"]) * LANE_WIDTH_M, min(default, DEFAULT_WIDTH_M["residential"]))


def drivable_ways(data: OsmData) -> list[Way]:
    return [
        way
        for way in data.ways.values()
        if way.tags.get("highway") in DEFAULT_WIDTH_M and way.tags.get("area") != "yes" and len(way.nodes) > 1
    ]


def roads(data: OsmData) -> list[Road]:
    return [
        Road(
            way.id,
            way.tags.get("name", ""),
            way.tags["highway"],
            road_width(way.tags),
            way.tags.get("bridge", "no") != "no",
            LineString([data.nodes[n] for n in way.nodes]),
        )
        for way in drivable_ways(data)
    ]


def _ring(data: OsmData, way: Way) -> Polygon | None:
    if len(way.nodes) < 4 or way.nodes[0] != way.nodes[-1]:
        return None
    return shapely.make_valid(Polygon([data.nodes[n] for n in way.nodes]))


def _relation_area(data: OsmData, relation: dict[str, Any]) -> Any:
    """Superficie de un multipolígono: anillos exteriores menos interiores."""

    def rings(role: str) -> Any:
        lines = [
            LineString([data.nodes[n] for n in data.ways[m["ref"]].nodes])
            for m in relation["members"]
            if m["type"] == "way" and m["ref"] in data.ways and (m.get("role") == "inner") == (role == "inner")
        ]
        return unary_union(list(polygonize(unary_union(lines)))) if lines else MultiPolygon()

    return rings("outer").difference(rings("inner"))


def water(data: OsmData, min_area: float) -> Any:
    """Láminas de agua de más de min_area metros cuadrados; descarta fuentes y estanques."""
    areas = [_ring(data, w) for w in data.ways.values() if w.tags.get("natural") == "water"]
    areas += [_relation_area(data, r) for r in data.relations if r.get("tags", {}).get("natural") == "water"]
    return unary_union([a for a in areas if a is not None and a.area >= min_area])


def bridges(data: OsmData) -> list[Bridge]:
    """Tableros que llevan alguna calle, con el eje de la calle más ancha que los cruza."""
    crossing = [road for road in roads(data) if road.bridge]
    result = []
    for way in data.ways.values():
        deck = _ring(data, way) if way.tags.get("man_made") == "bridge" else None
        if deck is None:
            continue
        over = [r for r in crossing if r.line.intersection(deck).length > 0.5 * r.line.length]
        if over:
            axis = max(over, key=lambda r: (r.width, r.line.length)).line
            result.append(Bridge(way.tags.get("name", ""), deck, axis))
    return result


def shortest_path(data: OsmData, stops: Iterable[Point]) -> list[Point]:
    """Recorrido por calles que pasa por las paradas en orden. Ignora los sentidos de circulación."""
    graph: dict[int, list[tuple[int, float]]] = defaultdict(list)
    for way in drivable_ways(data):
        for a, b in zip(way.nodes, way.nodes[1:]):
            length = math.dist(data.nodes[a], data.nodes[b])
            graph[a].append((b, length))
            graph[b].append((a, length))
    keys = [min(graph, key=lambda n: math.dist(data.nodes[n], stop)) for stop in stops]
    path = [keys[0]]
    for start, goal in zip(keys, keys[1:]):
        path += _dijkstra(graph, start, goal)[1:]
    return [data.nodes[n] for n in path]


def _dijkstra(graph: dict[int, list[tuple[int, float]]], start: int, goal: int) -> list[int]:
    queue = [(0.0, start, start)]
    previous: dict[int, int] = {}
    while queue:
        cost, node, parent = heapq.heappop(queue)
        if node in previous:
            continue
        previous[node] = parent
        if node == goal:
            break
        for neighbour, length in graph[node]:
            if neighbour not in previous:
                heapq.heappush(queue, (cost + length, neighbour, node))
    if goal not in previous:
        raise ValueError(f"No hay calle entre los nodos {start} y {goal}")
    path = [goal]
    while path[-1] != start:
        path.append(previous[path[-1]])
    return path[::-1]
