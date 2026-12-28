"""Mobiliario urbano junto al circuito, cada pieza en el sitio que marca la cartografía municipal. No usa datos del Catastro.

La cartografía dice qué es cada símbolo, pero no su modelo. En Altozano y en el paseo de Colón sale de fotos (docs/REFERENCIAS.md); en el resto es una estimación.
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
CODES = {LAMP: ("Farola", 2.0), "198171": ("Bolardo", 0.7), "168122": ("Semaforo", 1.5), SIGN: ("Senal", 1.2), "198172": ("Papelera", 1.2), "198106": ("Banco", 1.6), "168155": ("Buzon", 1.5), "168148": ("Mupi", 2.5), "198149": ("Noray", 1.5),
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
# El mismo símbolo municipal marca soportes sueltos y, en el muelle, los diez mástiles en fila que se ven en las fotos.
FLAGPOLE_GAP_M = 8.0
ALTOZANO = shapely.Point(-380, 250).buffer(50)
COLON, COLON_REACH_M = "Paseo de Cristóbal Colón", 40.0
# Los bolardos finos se ven en las fotos del tramo entre Santander y la Torre del Oro.
SLIM_BOLLARDS = shapely.box(60, -160, 330, 140)
# Un semáforo lleva brazo sobre la calzada si la calle es ancha y no hay otro con brazo a menos de esta distancia.
GANTRY_GAP_M, GANTRY_REACH_M = 12.0, 4.0
# Pieza de cada tipo de mobiliario de OSM, y lo que se aparta del circuito si está en la calzada.
AMENITIES = {"recycling": "Reciclaje", "waste_disposal": "Contenedor", "bicycle_rental": "EstacionBici", "bicycle_parking": "Aparcabicis", "bus_stop": "PosteParada", "kiosk": "Quiosco"}
# Todas las estatuas de OSM llevan una figura genérica del mismo tipo: las esculturas reales tienen autor.
STATUES = {"Monumento a la Condesa de Barcelona": "EstatuaEcuestre", "Momuento a Carmen": "EstatuaDama"}
# Los contenedores van en grupos de tres: un solo grupo por punto de recogida.
AMENITY_GAP_M, GROUP_GAP_M, LANE_GAP_M = 1.5, {"Reciclaje": 6.0, "EstacionBici": 7.0}, 5.0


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


def lamp_model(spot: shapely.Point, gap: float, width: float, avenue: Any) -> str:
    """Fernandina en Altozano, mástil junto a las avenidas y farola de dos campanas en las aceras de Colón."""
    if ALTOZANO.contains(spot):
        return "FarolaAltozano"
    if width >= AVENUE_WIDTH_M and gap < AVENUE_REACH_M:
        return "FarolaAlta"
    return "FarolaDoble" if avenue.distance(spot) < COLON_REACH_M else "Farola"


def light_model(point: Array, toward: Array, travel: Array, gap: float, width: float, armed: list[Array]) -> str:
    """Báculo si la calle lo pide; el brazo sale hacia la calzada, a la izquierda o a la derecha de quien se acerca."""
    if width < AVENUE_WIDTH_M or gap > GANTRY_REACH_M or any(np.hypot(*(point - other)) < GANTRY_GAP_M for other in armed):
        return "Semaforo"
    armed.append(point)
    return "SemaforoBaculoD" if toward @ np.array([travel[1], -travel[0]]) > 0 else "SemaforoBaculo"


def _model(piece: str, point: Array, gap: float, width: float, crossings: Any, avenue: Any) -> str:
    if piece == "Farola":
        return lamp_model(shapely.Point(point), gap, width, avenue)
    if piece == "Bolardo" and SLIM_BOLLARDS.contains(shapely.Point(point)):
        return "BolardoFino"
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
    avenue = shapely.union_all([r.line for r in roads if r.name == COLON])
    armed: list[Array] = []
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
            model = light_model(point, toward[k], travel[k], gap[k], width[k], armed) if piece == "Semaforo" else _model(piece, point, gap[k], width[k], crossings, avenue)
            result[model].append(Place(*point.round(3).tolist(), round(float(heights[k]), 3), _yaw(face)))
    return dict(result) | flagpoles(result.get("Mupi", []))


def flagpoles(rows: Sequence[Place]) -> dict[str, list[Place]]:
    """Separa los mástiles, que van en fila, de los soportes publicitarios sueltos."""
    spots = np.array([(p.x, p.y) for p in rows]).reshape(-1, 2)
    gaps = np.hypot(*(spots[:, None] - spots[None]).transpose(2, 0, 1)) + np.diag(np.full(len(spots), np.inf))
    row = gaps.min(axis=1, initial=np.inf) < FLAGPOLE_GAP_M
    poles = [p for p, found in zip(rows, row) if found]
    return {"Mupi": [p for p, found in zip(rows, row) if not found], "Mastil": poles[::2], "MastilRojo": poles[1::2]}


def amenity(tags: Mapping[str, str]) -> str | None:
    """Pieza que corresponde a un elemento de OSM."""
    if tags.get("shelter") == "yes":
        return "Marquesina"
    if tags.get("artwork_type") == "statue":
        return STATUES.get(tags.get("name", ""), "EstatuaHombre")
    return next((AMENITIES[tags[key]] for key in ("amenity", "shop", "building", "highway") if tags.get(key) in AMENITIES), None)


def amenities(items: Sequence[tuple[Array, Mapping[str, str]]], roads: Sequence[Road], data: OsmData, circuit: Any, site: Site) -> dict[str, list[Place]]:
    """Contenedores, paradas, bicicletas y quioscos en su sitio de OSM. Se descarta lo que estorba en un carril o pisa a otro igual."""
    result: dict[str, list[Place]] = defaultdict(list)
    drivable = [r for r in roads if not r.bridge]
    for point, tags in items:
        piece, spot = amenity(tags), shapely.Point(point)
        paved = site.road.contains(spot)
        if piece is None or circuit.distance(spot) > REACH_M or site.wet.contains(spot) or (paved and circuit.distance(spot) < LANE_GAP_M):
            continue
        if any(np.hypot(p.x - point[0], p.y - point[1]) < GROUP_GAP_M.get(piece, AMENITY_GAP_M) for p in result[piece]):
            continue
        toward = _nearest(point[None], drivable, data)[0][0]
        height = (site.on_road if paved else site.on_walk)(point[:1], point[1:])
        result[piece].append(Place(*point.round(3).tolist(), round(float(height[0]), 3), _yaw(toward)))
    return {piece: rows for piece, rows in result.items() if rows}


def split_rails(rows: Sequence[Place]) -> dict[str, list[Place]]:
    """La barandilla del Altozano tiene su propio dibujo."""
    near = [ALTOZANO.contains(shapely.Point(p.x, p.y)) for p in rows]
    return {"BarandillaAltozano": [p for p, inside in zip(rows, near) if inside], "BarandillaPaseo": [p for p, inside in zip(rows, near) if not inside]}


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
