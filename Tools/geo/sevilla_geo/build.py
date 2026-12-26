"""Genera los datos que importa Unreal. Uso: python -m sevilla_geo.build"""

import json
import logging
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely

from . import catastro, ground, osm, terrain
from .config import AREA, ORIGIN, OUT_DIR, RAW_DIR
from .mesh import M_TO_CM, write_parts

LOG = logging.getLogger(__name__)
MIN_WATER_M2 = 5000.0
CIRCUIT_STEP_M = 4.0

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


def build_ground() -> str:
    """Escribe ground.svq y circuit.json, derivados de OSM y del IGN."""
    data = osm.load(RAW_DIR / "osm.json")
    dtm = terrain.load(RAW_DIR / "mdt05.asc")
    area = local_area()
    river = osm.water(data, MIN_WATER_M2)
    roads, bridges = osm.roads(data), osm.bridges(data)
    heights = ground.surface_heights(dtm, roads, bridges, river)
    level = ground.water_level(dtm, river)
    regions = ground.partition(area, roads, bridges, river)
    count = write_parts(OUT_DIR / "ground.svq", ground.ground_parts(regions, heights, level, area))

    line = shapely.LineString(osm.shortest_path(data, CIRCUIT_STOPS.values()))
    points = shapely.get_coordinates(line.interpolate(np.arange(0.0, line.length, CIRCUIT_STEP_M)))
    xs, ys = points.T
    deck = shapely.union_all([regions.deck_road, regions.deck_side])
    on_deck = shapely.intersects(deck, shapely.points(points))
    z = np.where(on_deck, heights.on_deck(xs, ys), heights.on_ground(xs, ys))
    route = np.round(np.column_stack([xs, -ys, z]) * M_TO_CM, 1)
    document = {"length_m": round(line.length, 1), "water_level_cm": level * M_TO_CM, "points_cm": route.tolist()}
    (OUT_DIR / "circuit.json").write_text(json.dumps(document), encoding="utf-8")
    return f"suelo: {count} mallas, puentes: {[b.name for b in bridges]}, circuito: {line.length:.0f} m"


def build_buildings() -> str:
    """Escribe buildings.svq, derivado del Catastro y del IGN."""
    buildings = catastro.load(RAW_DIR / "catastro_bu_41900.zip")
    dtm = terrain.load(RAW_DIR / "mdt05.asc")
    count = write_parts(OUT_DIR / "buildings.svq", catastro.building_parts(buildings, dtm))
    return f"edificios: {len(buildings)} volúmenes en {count} mallas"


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=2) as pool:
        for job in [pool.submit(build_ground), pool.submit(build_buildings)]:
            LOG.info(job.result())


if __name__ == "__main__":
    main()
