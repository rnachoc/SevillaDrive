"""Mobiliario urbano junto al circuito, cada pieza en el sitio que marca la cartografía municipal. No usa datos del Catastro.

La cartografía dice qué es cada símbolo, pero no el modelo de farola ni el tipo de señal: eso es una estimación.
"""

import zlib
from collections import defaultdict
from collections.abc import Callable, Mapping, Sequence
from typing import Any, NamedTuple

import numpy as np
import shapely

from .betis import Place
from .mesh import Array
from .osm import OsmData, Road

LAMP, SIGN, RAIL = "168116", "198174", "190326"
# Pieza de cada capa y separación mínima entre dos símbolos, en metros.
CODES = {LAMP: ("Farola", 2.0), "198171": ("Bolardo", 0.7), "168122": ("Semaforo", 1.5), SIGN: ("Senal", 1.2), "198172": ("Papelera", 1.2), "198106": ("Banco", 1.6), "168155": ("Buzon", 1.5), "198149": ("Noray", 1.5),
         "168136": ("TapaRedonda", 0.8), "168137": ("Imbornal", 0.8), "168127": ("Arqueta", 0.6), "168123": ("Arqueta", 0.6), "168112": ("Arqueta", 0.6), "168131": ("Arqueta", 0.6), "168128": ("Arqueta", 0.6), "168138": ("Arqueta", 0.6)}
FLAT = {"TapaRedonda", "Imbornal", "Arqueta", "Alcorque"}
REACH_M = 110.0
# Una farola a menos de esta distancia de una calzada ancha es de avenida.
AVENUE_REACH_M = 6.0
AVENUE_WIDTH_M = 9.0
CROSSING_SIGN_M = 9.0
RAIL_M = 2.0
GRASS_REACH_M = 70.0
MIN_RAIL_M = 0.8
CLEARANCE_M = 0.25


class Site(NamedTuple):
    """Superficies y alturas de la zona. `skip` ya tiene su propio mobiliario; `wet` no lleva ninguno."""

    road: Any
    skip: Any
    wet: Any
    on_road: Callable[[Array, Array], Array]
    on_walk: Callable[[Array, Array], Array]


def _nearest(points: Array, roads: Sequence[Road], data: OsmData) -> tuple[Array, Array, Array, Array]:
    """De la calle más próxima a cada punto: dirección hacia ella, sentido de quien la recorre por ese lado, separación del borde y ancho."""
    tree = shapely.STRtree([r.line for r in roads])
    toward, travel, gap, width = np.zeros((len(points), 2)), np.zeros((len(points), 2)), np.zeros(len(points)), np.zeros(len(points))
    for k, (point, index) in enumerate(zip(points, tree.nearest(shapely.points(points)))):
        road = roads[int(index)]
        s = road.line.project(shapely.Point(point))
        a, foot, b = (np.array(road.line.interpolate(np.clip(s + d, 0, road.line.length)).coords[0]) for d in (-0.5, 0.0, 0.5))
        along = (b - a) / max(float(np.linalg.norm(b - a)), 1e-9)
        away = point - foot
        distance = float(np.linalg.norm(away))
        toward[k] = -away / distance if distance > 1e-6 else (along[1], -along[0])
        right = away @ np.array([along[1], -along[0]]) > 0
        travel[k] = along if right or data.ways[road.id].tags.get("oneway") == "yes" else -along
        gap[k], width[k] = distance - road.width / 2, road.width
    return toward, travel, gap, width


def _yaw(way: Array) -> float:
    return round(float(np.degrees(np.arctan2(way[1], way[0]))), 2)


def sign_model(point: Array, crossings: Any) -> str:
    """Paso de peatones si hay uno cerca; si no, un reparto fijo entre las dos señales más corrientes."""
    if not crossings.is_empty and shapely.distance(crossings, shapely.Point(point)) < CROSSING_SIGN_M:
        return "SenalPaso"
    return "SenalAparcar" if zlib.crc32(np.round(point, 1).tobytes()) % 3 else "SenalVelocidad"


def _model(piece: str, point: Array, gap: float, width: float, crossings: Any) -> str:
    if piece == "Farola":
        return "FarolaAlta" if width >= AVENUE_WIDTH_M and gap < AVENUE_REACH_M else "Farola"
    return sign_model(point, crossings) if piece == "Senal" else piece


def rails(lines: Sequence[Array], circuit: Any, site: Site) -> list[Place]:
    """Módulos de barandilla a lo largo de cada trazo municipal."""
    result = []
    for line in lines:
        path = shapely.LineString(line)
        if path.length < MIN_RAIL_M or path.distance(circuit) > REACH_M or path.intersects(site.skip) or path.intersects(site.wet):
            continue
        for a, b in zip(line[:-1], line[1:]):
            length = float(np.linalg.norm(b - a))
            if length < MIN_RAIL_M:
                continue
            count = max(round(length / RAIL_M), 1)
            middles = a + (b - a) * ((np.arange(count) + 0.5) / count)[:, None]
            across = np.array([b[1] - a[1], a[0] - b[0]])
            heights = site.on_walk(middles[:, 0], middles[:, 1])
            result += [Place(*p.round(3).tolist(), round(float(z), 3), _yaw(across), round(length / count / RAIL_M, 4)) for p, z in zip(middles, heights)]
    return result


def places(symbols: Mapping[str, Array], roads: Sequence[Road], data: OsmData, crossings: Any, circuit: Any, site: Site) -> dict[str, list[Place]]:
    """Piezas sueltas por modelo. Lo que cae en la calzada, salvo tapas y rejillas, se descarta."""
    result: dict[str, list[Place]] = defaultdict(list)
    drivable = [r for r in roads if not r.bridge]
    roadway, wet, skip = site.road.buffer(-CLEARANCE_M), site.wet, site.skip
    for area in (roadway, wet, skip):
        shapely.prepare(area)
    for code, (piece, _) in CODES.items():
        spots = symbols[code][:, :2]
        marks = shapely.points(spots)
        paved = shapely.contains(site.road, marks)
        kept = (shapely.distance(circuit, marks) < REACH_M) & ~shapely.intersects(skip, marks) & ~shapely.intersects(wet, marks)
        if piece not in FLAT:
            kept &= ~shapely.contains(roadway, marks)
        spots, paved = spots[kept], paved[kept]
        if len(spots) == 0:
            continue
        toward, travel, gap, width = _nearest(spots, drivable, data)
        heights = np.where(paved, site.on_road(*spots.T), site.on_walk(*spots.T))
        for k, point in enumerate(spots):
            face = -travel[k] if piece in ("Semaforo", "Senal") else toward[k]
            result[_model(piece, point, gap[k], width[k], crossings)].append(Place(*point.round(3).tolist(), round(float(heights[k]), 3), _yaw(face)))
    return dict(result)


def tufts(region: Any, step: float, circuit: Any, height: Callable[[Array, Array], Array], scale: tuple[float, float]) -> list[Place]:
    """Cuadros de hierba que cubren una zona, cada uno con su giro y su altura."""
    near = region.intersection(circuit.buffer(GRASS_REACH_M)).buffer(-step * 0.45)
    if near.is_empty:
        return []
    x0, y0, x1, y1 = near.bounds
    random = np.random.default_rng(7)
    xs, ys = (g.ravel() for g in np.meshgrid(np.arange(x0, x1, step), np.arange(y0, y1, step)))
    xs, ys = xs + random.uniform(-0.15, 0.15, len(xs)) * step, ys + random.uniform(-0.15, 0.15, len(ys)) * step
    shapely.prepare(near)
    inside = shapely.contains(near, shapely.points(xs, ys))
    xs, ys = xs[inside], ys[inside]
    return [Place(round(float(x), 3), round(float(y), 3), round(float(z), 3), float(w), round(float(k), 3)) for x, y, z, w, k in zip(xs, ys, height(xs, ys), random.uniform(0, 360, len(xs)).round(1), random.uniform(*scale, len(xs)))]


def tree_pits(grove: Mapping[str, Sequence[Place]], soft: Any, circuit: Any) -> list[Place]:
    """Alcorque bajo cada árbol plantado en pavimento."""
    shapely.prepare(soft)
    trees = [p for items in grove.values() for p in items]
    marks = shapely.points([(p.x, p.y) for p in trees])
    kept = (shapely.distance(circuit, marks) < REACH_M) & ~shapely.intersects(soft, marks)
    return [Place(p.x, p.y, p.z, p.yaw) for p, ok in zip(trees, kept) if ok]
