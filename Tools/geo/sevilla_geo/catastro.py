"""Volúmenes de edificios a partir de Catastro INSPIRE, del LiDAR y del MDT. No usa datos de OSM."""

import zlib
import re
import zipfile
from collections import defaultdict
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any, NamedTuple

import numpy as np
import shapely
from PIL import Image
from shapely.geometry import Polygon

from .config import AREA, ORIGIN, Box
from .mesh import TILE_M, Part, extrude
from .terrain import Grid

PART_FILE = "A.ES.SDGC.BU.41900.buildingpart.gml"
FEATURE_END = b"</gml:featureMember>"
CHUNK_BYTES = 1 << 24
# Recta ajustada en la zona entre plantas del Catastro y altura LiDAR (651 volúmenes, desviación típica 1,8 m).
HEIGHT_FIT_M = (3.24, 2.66)
MIN_CELLS = 4
# Colores del resto de la ciudad, repartidos por parcela. Son inventados.
PAINTS = ("Blanco", "Blanco", "Blanco", "Crema", "Crema", "Albero")
# Diferencia a partir de la cual se da por mala la altura LiDAR (obra nueva, árboles o volúmenes mezclados).
MAX_GAP_M = 4.5
FOUNDATION_M = 3.0
MIN_FOOTPRINT_M2 = 2.0

SRS_PATTERN = re.compile(rb'srsName="[^"]*?(\d+)"')
RING_PATTERN = re.compile(rb"<gml:(exterior|interior)>.*?<gml:posList[^>]*>([^<]+)<", re.S)
FLOORS_PATTERN = re.compile(rb"numberOfFloorsAboveGround>(\d+)<")
FIRST_POINT_PATTERN = re.compile(rb"<gml:posList[^>]*>\s*([\d.]+) ([\d.]+)")
PARCEL_PATTERN = re.compile(rb'gml:id="ES\.SDGC\.BU\.(\w{14})')
SEARCH_MARGIN_M = 200.0


class Building(NamedTuple):
    footprint: Any
    floors: int
    parcel: str = ""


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
    parcel = PARCEL_PATTERN.search(feature)
    return Building(footprint, int(floors[1]), parcel[1].decode() if parcel else "") if inside and footprint.area >= MIN_FOOTPRINT_M2 else None


def load(path: Path, area: Box = AREA) -> list[Building]:
    with zipfile.ZipFile(path) as archive, archive.open(PART_FILE) as file:
        chunks = iter(lambda: file.read(CHUNK_BYTES), b"")
        return [b for b in (parse_feature(f, area) for f in features(chunks)) if b is not None]


def load_surface(path: Path) -> Grid:
    """Altura de los edificios sobre el terreno (MDS normalizado del IGN), en metros enteros."""
    with Image.open(path) as image:
        step = float(image.tag_v2[33550][0])
        _, _, _, west, north, _ = image.tag_v2[33922]
        values = np.asarray(image, dtype=np.float64)[::-1]
    return Grid(west + step / 2 - ORIGIN[0], north - step * (len(values) - 0.5) - ORIGIN[1], step, values)


def measured_height(building: Building, surface: Grid) -> float | None:
    """Mediana LiDAR dentro de la huella, si hay celdas suficientes y cuadra con las plantas."""
    x0, y0, x1, y1 = building.footprint.bounds
    columns = np.arange(max(0, int((x0 - surface.x0) / surface.step)), min(surface.values.shape[1], int((x1 - surface.x0) / surface.step) + 2))
    rows = np.arange(max(0, int((y0 - surface.y0) / surface.step)), min(surface.values.shape[0], int((y1 - surface.y0) / surface.step) + 2))
    if not len(columns) or not len(rows):
        return None
    j, i = (grid.ravel() for grid in np.meshgrid(rows, columns, indexing="ij"))
    inside = shapely.contains_xy(building.footprint, surface.x0 + i * surface.step, surface.y0 + j * surface.step)
    values = surface.values[j[inside], i[inside]]
    values = values[values > 0]
    if len(values) < MIN_CELLS:
        return None
    height = float(np.median(values))
    return height if abs(height - expected_height(building.floors)) <= MAX_GAP_M else None


def expected_height(floors: int) -> float:
    return HEIGHT_FIT_M[0] + HEIGHT_FIT_M[1] * floors


class Heights:
    """Cota de cubierta de cada edificio: medida con LiDAR o, si no, estimada por las plantas."""

    def __init__(self, dtm: Grid, surface: Grid | None = None) -> None:
        self.dtm, self.surface = dtm, surface

    def measured(self, building: Building) -> float | None:
        return None if self.surface is None else measured_height(building, self.surface)

    def top(self, building: Building) -> float:
        points = shapely.get_coordinates(building.footprint)
        return float(np.median(self.dtm.sample(points[:, 0], points[:, 1]))) + (self.measured(building) or expected_height(building.floors))


def building_parts(buildings: Iterable[Building], heights: Heights) -> list[Part]:
    """Un bloque de edificios por tesela y color de pintura."""
    blocks: dict[tuple[int, int, str], list[Any]] = defaultdict(list)
    for building in buildings:
        points = shapely.get_coordinates(building.footprint)
        ground = heights.dtm.sample(points[:, 0], points[:, 1])
        center = building.footprint.centroid
        paint = PAINTS[zlib.crc32(building.parcel.encode()) % len(PAINTS)]
        key = (int(center.x // TILE_M), int(center.y // TILE_M), paint)
        blocks[key].append(extrude(building.footprint, float(ground.min()) - FOUNDATION_M, heights.top(building)))
    return [
        Part(f"SM_Edificios_{c}_{r}_{paint}".replace("-", "m"), f"Edificio{paint}", np.concatenate(blocks[c, r, paint]))
        for c, r, paint in sorted(blocks)
    ]
