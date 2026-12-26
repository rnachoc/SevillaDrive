"""Volúmenes de edificios a partir de Catastro INSPIRE y del MDT. No usa datos de OSM."""

import re
import zipfile
from collections import defaultdict
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any, NamedTuple

import numpy as np
import shapely
from shapely.geometry import Polygon

from .config import AREA, ORIGIN, Box
from .mesh import TILE_M, Part, extrude
from .terrain import Grid

PART_FILE = "A.ES.SDGC.BU.41900.buildingpart.gml"
FEATURE_END = b"</gml:featureMember>"
CHUNK_BYTES = 1 << 24
FLOOR_HEIGHT_M = 3.2
FOUNDATION_M = 3.0
MIN_FOOTPRINT_M2 = 2.0

SRS_PATTERN = re.compile(rb'srsName="[^"]*?(\d+)"')
RING_PATTERN = re.compile(rb"<gml:(exterior|interior)>.*?<gml:posList[^>]*>([^<]+)<", re.S)
FLOORS_PATTERN = re.compile(rb"numberOfFloorsAboveGround>(\d+)<")
FIRST_POINT_PATTERN = re.compile(rb"<gml:posList[^>]*>\s*([\d.]+) ([\d.]+)")
SEARCH_MARGIN_M = 200.0


class Building(NamedTuple):
    footprint: Any
    floors: int


def features(chunks: Iterable[bytes]) -> Iterator[bytes]:
    rest = b""
    for chunk in chunks:
        *complete, rest = (rest + chunk).split(FEATURE_END)
        yield from complete


def parse_feature(feature: bytes, area: Box) -> Building | None:
    """Parte de edificio dentro de la zona, o None si queda fuera o no tiene plantas sobre rasante."""
    first = FIRST_POINT_PATTERN.search(feature)
    floors = FLOORS_PATTERN.search(feature)
    if not first or not floors or int(floors[1]) == 0:
        return None
    x, y = float(first[1]), float(first[2])
    near = area.expanded(SEARCH_MARGIN_M)
    if not (near.min_x <= x <= near.max_x and near.min_y <= y <= near.max_y):
        return None
    srs = SRS_PATTERN.search(feature)
    if not srs or srs[1] != b"25830":
        raise ValueError(f"Sistema de coordenadas inesperado en el Catastro: {srs and srs[1]!r}")

    outer, inner = [], []
    for role, text in RING_PATTERN.findall(feature):
        points = np.array(text.split(), dtype=np.float64).reshape(-1, 2) - ORIGIN
        (outer if role == b"exterior" else inner).append(shapely.make_valid(Polygon(points)))
    footprint = shapely.union_all(outer).difference(shapely.union_all(inner))
    center = footprint.centroid
    inside = (
        area.min_x <= center.x + ORIGIN[0] <= area.max_x and area.min_y <= center.y + ORIGIN[1] <= area.max_y
        if not footprint.is_empty
        else False
    )
    return Building(footprint, int(floors[1])) if inside and footprint.area >= MIN_FOOTPRINT_M2 else None


def load(path: Path, area: Box = AREA) -> list[Building]:
    with zipfile.ZipFile(path) as archive, archive.open(PART_FILE) as file:
        chunks = iter(lambda: file.read(CHUNK_BYTES), b"")
        return [b for b in (parse_feature(f, area) for f in features(chunks)) if b is not None]


def building_parts(buildings: Iterable[Building], dtm: Grid) -> list[Part]:
    """Un bloque de edificios por tesela. La altura sale del número de plantas."""
    blocks: dict[tuple[int, int], list[Any]] = defaultdict(list)
    for building in buildings:
        points = shapely.get_coordinates(building.footprint)
        ground = dtm.sample(points[:, 0], points[:, 1])
        top = float(np.median(ground)) + building.floors * FLOOR_HEIGHT_M
        center = building.footprint.centroid
        key = (int(center.x // TILE_M), int(center.y // TILE_M))
        blocks[key].append(extrude(building.footprint, float(ground.min()) - FOUNDATION_M, top))
    return [
        Part(f"SM_Edificios_{c}_{r}".replace("-", "m"), "Edificio", np.concatenate(blocks[c, r]))
        for c, r in sorted(blocks)
    ]
