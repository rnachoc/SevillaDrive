"""Genera los datos que importa Unreal. Uso: python -m sevilla_geo.build"""

import json
import logging
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import shapely
import shapely.ops

from . import betis, catastro, facades, fixtures, footpaths, ground, marks, municipal, osm, streets, terrain, traffic, trees
from .config import AREA, ORIGIN, OUT_DIR, RAW_DIR
from .download import FURNITURE_FILE, GREEN_FILE, STATUE_FILE
from .mesh import M_TO_CM, Part, cut, meet, write_parts

LOG = logging.getLogger(__name__)
MIN_WATER_M2 = 5000.0
CIRCUIT_STEP_M = 4.0
MODELLED_BRIDGE = "Puente de Isabel II"
# Hasta dónde se pintan marcas viales a los lados del circuito.
PAINTED_M = 160.0
# Tramo de Betis, Pureza y el Altozano sin tráfico en marcha: es de un carril y va contra el circuito.
QUIET_M = (28.0, 866.0)

# Paradas en metros locales, en el orden del recorrido.
CIRCUIT_STOPS = {
    "Plaza de Cuba": (98.0, -341.0),
    "Calle Betis": (78.0, -323.0),
    "Altozano": (-353.0, 257.0),
    "Puente de Triana, lado Triana": (-365.0, 296.0),
    "Puente de Triana, lado Sevilla": (-265.0, 426.0),
    "Paseo de Colón": (-136.0, 380.0),
    "Torre del Oro": (209.0, -38.0),
    "Puente de San Telmo, lado Sevilla": (275.0, -228.0),
    "Puente de San Telmo, lado Triana": (119.0, -322.0),
    "Plaza de Cuba, llegada": (98.0, -341.0),
}


def local_area() -> shapely.Polygon:
    return shapely.box(
        AREA.min_x - ORIGIN[0], AREA.min_y - ORIGIN[1], AREA.max_x - ORIGIN[0], AREA.max_y - ORIGIN[1]
    )


# Faro de Triana: lo modela Blender con el puente.
MODELLED_PARCELS = {"4220103"}
# Torre del Oro: la modela Blender, con su puerta hacia el paseo.
TOWER_PARCEL = "4818004"
TOWER_DOOR = 32.3
# Cuerpo central de la plaza de toros: extremos de su fachada, según el Catastro. Lo modela Blender.
BULLRING_PARCEL = "4621014"
BULLRING_FRONT = np.array([(-16.7, 281.6), (-5.2, 267.4)])
BULLRING_DEPTH_M = 8.0
# El MDT se hunde bajo la torre: su cota se lee en la acera, a esta distancia del centro por el lado de la puerta.
TOWER_FOOTWAY_M = 13.0


def write_places(path: Path, places: Mapping[str, Sequence[betis.Place]]) -> None:
    """Objetos sueltos para Unreal: centímetros, eje Y hacia el sur y el frente de la pieza en +Y."""
    rows = {name: [[round(p.x * M_TO_CM, 1), round(-p.y * M_TO_CM, 1), round(p.z * M_TO_CM, 1), round(-p.yaw - 90.0, 2), p.scale] for p in items] for name, items in places.items()}
    path.write_text(json.dumps(rows, separators=(",", ":")), encoding="utf-8")


def bridge_frame(heights: ground.SurfaceHeights, level: float) -> dict[str, Any]:
    """Sitio del puente que modela Blender, con el origen en el eje de la calzada y en el lado de Triana."""
    z = heights.on_deck(*marks.AXIS.T)
    return {"origin_cm": np.round([marks.AXIS[0, 0] * M_TO_CM, -marks.AXIS[0, 1] * M_TO_CM, z[0] * M_TO_CM], 1).tolist(), "yaw": round(float(-np.degrees(np.arctan2(marks.ALONG[1], marks.ALONG[0]))), 3),
            "pitch": round(float(np.degrees(np.arctan2(z[1] - z[0], marks.LENGTH_M))), 4), "length_m": round(marks.LENGTH_M, 2), "half_width_m": marks.HALF_WIDTH_M, "water_m": round(level - float(z[0]), 2)}


def plant(symbols: Mapping[str, np.ndarray], regions: ground.Regions, walk: Callable) -> tuple[dict[str, list[betis.Place]], int]:
    """Árboles colocados por modelo y cuántos había en los datos."""
    listed = trees.load(RAW_DIR)
    found = listed + trees.unlisted(np.concatenate([symbols[code] for code in betis.TREES]), listed)
    found = trees.measured(found, catastro.load_surface(RAW_DIR / "mdsn_v025.tif"))
    return trees.places(found, walk, trees.blocked([regions.road, regions.deck_road, regions.deck_side, regions.water])), len(found)


def greenery(surfaces: Sequence[tuple], layers: Sequence[tuple], grove: Mapping[str, Sequence[betis.Place]], circuit: shapely.LineString, heights: ground.SurfaceHeights, walk: Callable) -> dict[str, list[betis.Place]]:
    """Alcorques, césped de los jardines y hierba alta de la ribera."""
    soft = shapely.union_all([region for name, _, region in surfaces if name != "Bordillos"])
    lawn, bank = (shapely.union_all([layer[2] for layer in group if layer[1] == material]) for group, material in ((surfaces, "Cesped"), (layers, "Tierra")))
    return {"Cesped": fixtures.tufts(lawn, 0.60, circuit, walk, (0.75, 1.25)), "Matojo": fixtures.tufts(bank, 1.05, circuit, heights.on_ground, (0.6, 1.4)), "Alcorque": fixtures.tree_pits(grove, soft, circuit)}


def surface(regions: ground.Regions, heights: ground.SurfaceHeights, dry: Callable) -> Callable[[np.ndarray, np.ndarray], np.ndarray]:
    """Cota de lo que se pisa: el tablero en los puentes y `dry` en el resto."""
    deck = shapely.union_all([regions.deck_road, regions.deck_side])
    shapely.prepare(deck)
    return lambda xs, ys: np.where(shapely.intersects_xy(deck, xs, ys), heights.on_deck(xs, ys), dry(xs, ys))


def write_circuit(circuit: shapely.LineString, line: np.ndarray, height: Callable, level: float) -> None:
    points = shapely.get_coordinates(shapely.LineString(line).interpolate(np.linspace(0.0, 1.0, int(circuit.length / CIRCUIT_STEP_M), endpoint=False), normalized=True))
    xs, ys = points.T
    route = np.round(np.column_stack([xs, -ys, height(xs, ys)]) * M_TO_CM, 1)
    document = {"length_m": round(circuit.length, 1), "water_level_cm": level * M_TO_CM, "points_cm": route.tolist()}
    (OUT_DIR / "circuit.json").write_text(json.dumps(document), encoding="utf-8")


def write_traffic(net: traffic.Network, roads: Sequence[osm.Road], spots: np.ndarray, regions: ground.Regions, circuit: shapely.LineString, places: Mapping[str, Sequence[betis.Place]], heights: ground.SurfaceHeights, walk: Callable) -> str:
    """Carriles, semáforos y recorridos de los peatones. Sale de OSM y de las bandas de aparcamiento de Betis; no lleva datos del Catastro."""
    paved = shapely.union_all([regions.road, regions.deck_road], grid_size=ground.SNAP_M)
    routes = footpaths.walks(paved, shapely.union_all([regions.land, regions.deck_side], grid_size=ground.SNAP_M), circuit.buffer(footpaths.NEAR_M))
    passes, net = footpaths.regulated(footpaths.crossings(spots, [r.line for r in roads], [r.width for r in roads], routes, net), net)
    document = traffic.document(net, surface(regions, heights, heights.on_ground)) | footpaths.document(routes, passes, surface(regions, heights, walk))
    document["posts"] = traffic.posts(places, net)
    (OUT_DIR / "traffic.json").write_text(json.dumps(document, separators=(",", ":")), encoding="utf-8")
    return f"tráfico: {len(net.lanes)} carriles, {len(net.controllers)} cruces con semáforo, {len(document['posts'])} postes, {len(routes)} recorridos a pie y {len(passes)} pasos"


def build_ground() -> str:
    """Escribe ground.svq, circuit.json, street.json, trees.json, urban.json, traffic.json y bridge.json, derivados de OSM, el IGN, la cartografía y el inventario de árboles municipales."""
    data = osm.load(RAW_DIR / "osm.json")
    dtm = terrain.load(RAW_DIR / "mdt05.asc")
    area = local_area()
    roads = osm.roads(data)
    bridges = [marks.measured(b) if b.name == MODELLED_BRIDGE else b for b in osm.bridges(data)]
    water = osm.water(data, MIN_WATER_M2)
    level = ground.water_level(dtm, water)
    river = betis.river(water)
    plain = ground.surface_heights(dtm, roads, bridges, water)
    street = betis.Street(plain.ground)
    heights = plain._replace(adjust=lambda xs, ys, z: marks.adjust(xs, ys, street.adjust(xs, ys, z)))
    regions = ground.partition(area, roads, bridges, river, shapely.union_all([betis.road(), marks.road()]), shapely.union_all([betis.footways(), marks.footways()]))
    lines = {code: [shape.points for path in municipal.sheet_paths(RAW_DIR) for shape in municipal.shapes(path, (code,))] for code in (*streets.KERB_LINES, streets.PLANTERS, streets.MARKS, fixtures.RAIL)}
    circuit = shapely.LineString(osm.shortest_path(data, CIRCUIT_STOPS.values()))
    own = shapely.union_all([street.zone, marks.road(), marks.footways(), *(b.deck for b in bridges)])
    dry = shapely.union_all([regions.road, regions.land])
    paved = meet(streets.to_kerb(regions.road, lines[streets.KERB_LINES[0]], own), dry)
    regions = regions._replace(road=paved, land=cut(dry, paved))
    document = json.loads((RAW_DIR / "osm.json").read_text(encoding="utf-8"))
    spots = streets.crossings(data, document)
    walk = streets.footway_height(heights.on_ground, roads, spots, shapely.union_all([own, betis.road(), water]))
    grass, sand = streets.green(osm.load(RAW_DIR / GREEN_FILE), lines[streets.PLANTERS], data)
    land, layers = betis.carve(regions.land, regions.road, street, heights.on_ground)
    land, quays = marks.carve_quays(land)
    triana = next(b for b in bridges if b.name == MODELLED_BRIDGE)
    lanes, layers_deck = marks.split_deck(regions.deck_side, triana)
    land, surfaces = streets.split_land(land, regions.road, grass, sand)
    parts = ground.ground_parts(regions._replace(land=land, deck_side=lanes), heights, level, area, [*layers, *quays, *((*layer, walk) for layer in surfaces), *((*layer, marks.raised(heights)) for layer in layers_deck)], triana.deck, marks.under, walk)
    parts += betis.wall_parts(street)
    parts.append(Part("SM_MarcasBetis", "Acera", betis.bay_paving(heights.on_ground)))
    parts.append(Part("SM_MarcasPuente", "Pintura", marks.bridge_marks(triana, heights)))
    parts.append(Part("SM_MarcasCalles", "Pintura", streets.paint(data, roads, spots, lines[streets.MARKS], regions.road, shapely.union_all([street.zone, marks.road()]), circuit.buffer(PAINTED_M), regions.deck_road, heights)))
    count = write_parts(OUT_DIR / "ground.svq", parts)
    symbols = municipal.symbols(municipal.sheet_paths(RAW_DIR), betis.SYMBOLS | {code: size for code, (_, size) in fixtures.CODES.items()})
    write_places(OUT_DIR / "street.json", betis.furniture(street, symbols, heights.on_ground) | {"Aparcado": betis.parked(street, spots)})
    grove, planted = plant(symbols, regions, walk)
    write_places(OUT_DIR / "trees.json", grove)
    site = fixtures.Site(regions.road, shapely.union_all([own, regions.deck_road, regions.deck_side]), regions.water, heights.on_ground, walk)
    urban = fixtures.places(symbols, roads, data, shapely.multipoints(spots), circuit, site) | fixtures.split_rails(fixtures.rails(lines[fixtures.RAIL], circuit, site))
    urban |= fixtures.amenities([item for file in (FURNITURE_FILE, STATUE_FILE) for item in osm.tagged(json.loads((RAW_DIR / file).read_text(encoding="utf-8")))], roads, data, circuit, site)
    write_places(OUT_DIR / "urban.json", urban | greenery(surfaces, layers, grove, circuit, heights, walk))
    (OUT_DIR / "bridge.json").write_text(json.dumps(bridge_frame(heights, level)), encoding="utf-8")
    write_circuit(circuit, traffic.driving_line(data, circuit, CIRCUIT_STEP_M), surface(regions, heights, heights.on_ground), level)
    net = traffic.network(data, document, circuit, shapely.ops.substring(circuit, *QUIET_M).buffer(12.0))
    LOG.info(write_traffic(net, roads, spots, regions, circuit, urban, heights, walk))
    return f"suelo: {count} mallas, puentes: {[b.name for b in bridges]}, circuito: {circuit.length:.0f} m, árboles: {sum(map(len, grove.values()))} de {planted}"


def bullring(dtm: terrain.Grid) -> tuple[betis.Place, shapely.Polygon]:
    """Sitio de la Puerta del Príncipe y planta del cuerpo que ocupa."""
    a, b = BULLRING_FRONT
    along = (b - a) / np.linalg.norm(b - a)
    outward = np.array([along[1], -along[0]])
    middle = (a + b) / 2
    base = dtm.sample(*(middle + outward)[:, None])
    yaw = float(np.degrees(np.arctan2(outward[1], outward[0])))
    body = shapely.Polygon([a + outward, b + outward, b - outward * (BULLRING_DEPTH_M + 0.5), a - outward * (BULLRING_DEPTH_M + 0.5)])
    return betis.Place(round(float(middle[0]), 3), round(float(middle[1]), 3), round(float(base[0]), 3), round(yaw, 2)), body


def build_buildings() -> str:
    """Escribe buildings.svq y facades.json, derivados del Catastro y del IGN."""
    everything = catastro.load(RAW_DIR / "catastro_bu_41900.zip")
    buildings = [b for b in everything if b.parcel[:7] not in MODELLED_PARCELS | {TOWER_PARCEL}]
    center = shapely.union_all([b.footprint for b in everything if b.parcel[:7] == TOWER_PARCEL]).centroid
    dtm = terrain.load(RAW_DIR / "mdt05.asc")
    heights = catastro.Heights(dtm, catastro.load_surface(RAW_DIR / "mdsn_e025.tif"))
    gate, body = bullring(dtm)
    buildings = [b for b in buildings if b.parcel[:7] != BULLRING_PARCEL or b.footprint.intersection(body).area < 0.6 * b.footprint.area]
    detailed, rest = facades.select(buildings)
    parts, places = facades.facade_parts(detailed, buildings, heights)
    count = write_parts(OUT_DIR / "buildings.svq", [*catastro.building_parts(rest, heights), *parts])
    way = np.radians(TOWER_DOOR)
    base = dtm.sample(np.array([center.x + TOWER_FOOTWAY_M * np.cos(way)]), np.array([center.y + TOWER_FOOTWAY_M * np.sin(way)]))
    tower = betis.Place(round(center.x, 3), round(center.y, 3), round(float(base[0]), 3), TOWER_DOOR)
    write_places(OUT_DIR / "facades.json", places | {"TorreOro": [tower], "PuertaPrincipe": [gate]})
    return f"edificios: {len(buildings)} volúmenes en {count} mallas, {len(detailed)} con fachada y {sum(map(len, places.values()))} piezas; {sum(heights.measured(b) is not None for b in buildings)} con altura LiDAR"


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=2) as pool:
        for job in [pool.submit(build_ground), pool.submit(build_buildings)]:
            LOG.info(job.result())


if __name__ == "__main__":
    main()
