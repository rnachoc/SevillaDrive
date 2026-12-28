"""Descarga los datos originales en data/raw. Uso: python -m sevilla_geo.download [--force]"""

import hashlib
import json
import logging
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import NamedTuple
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from pyproj import Transformer

from .config import AREA, EPSG, RAW_DIR, Box
from .municipal import SHEET_FILE, SHEETS
from .trees import PALM_FILE, TREE_FILES

LOG = logging.getLogger(__name__)
TIMEOUT_S = 180
HEADERS = {"User-Agent": "geodata-client/1.0"}
TERRAIN_MARGIN_M = 50.0
ORTHO_SPLIT = 2
ORTHO_M_PER_PIXEL = 0.25

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
CATASTRO_URL = "https://www.catastro.hacienda.gob.es/INSPIRE/Buildings/41/41900-SEVILLA/A.ES.SDGC.BU.41900.zip"
WCS_URL = "https://servicios.idee.es/wcs-inspire/mdt"
WCS_SURFACE_URL = "https://wcs-mds.idee.es/mds"
# Alturas sobre el suelo de la clase edificación y de la clase vegetación.
SURFACES = {"mdsn_e025": "MDSn edificación 2,5 m PNOA-LiDAR (IGN)", "mdsn_v025": "MDSn vegetación 2,5 m PNOA-LiDAR (IGN)"}
MUNICIPAL_URL = "https://map4.urbanismosevilla.org/IDE.Sevilla/Visor_Cartografia/DataSet/ShapeFile"
WMS_URL = "https://www.ign.es/wms-inspire/pnoa-ma"
TREES_URL = "https://services1.arcgis.com/hcmP7kr0Cx3AcTJk/arcgis/rest/services"
TREE_PAGE_ROWS = 2000
GREEN_FILE = "osm_verde.json"
FURNITURE_FILE = "osm_mobiliario.json"
STATUE_FILE = "osm_estatuas.json"
FURNITURE_TAGS = {"amenity": "recycling|waste_disposal|bicycle_rental|bicycle_parking", "shop": "kiosk", "building": "kiosk", "highway": "bus_stop"}
GREEN_TAGS = {"leisure": "park|garden", "landuse": "grass|flowerbed|village_green|recreation_ground", "natural": "scrub|shrubbery|grassland|wood"}


class Source(NamedTuple):
    file: str
    product: str
    url: str
    epsg: int
    magic: bytes
    body: bytes | None = None


def osm_sources(area: Box) -> list[Source]:
    """Viario y agua, y aparte las zonas verdes y el mobiliario."""
    to_wgs84 = Transformer.from_crs(EPSG, 4326, always_xy=True)
    west, south, east, north = to_wgs84.transform_bounds(*area)
    box = f"{south:.6f},{west:.6f},{north:.6f},{east:.6f}"
    wanted = {"osm.json": ('way["highway"]', 'way["natural"="water"]', 'relation["natural"="water"]', 'way["man_made"="bridge"]', 'relation["man_made"="bridge"]'),
              GREEN_FILE: tuple(f'{kind}["{key}"~"^({values})$"]' for key, values in GREEN_TAGS.items() for kind in ("way", "relation"))}
    query = lambda parts, output: urlencode({"data": f"[out:json][timeout:120];({''.join(f'{part}({box});' for part in parts)});{output}"}).encode()
    furniture = tuple(f'nwr["{key}"~"^({values})$"]' for key, values in FURNITURE_TAGS.items())
    spots = {FURNITURE_FILE: furniture, STATUE_FILE: ('nwr["artwork_type"="statue"]',)}
    return [*(Source(file, "OpenStreetMap", OVERPASS_URL, 4326, b"{", query(parts, "(._;>;);out body;")) for file, parts in wanted.items()),
            *(Source(file, "OpenStreetMap", OVERPASS_URL, 4326, b"{", query(parts, "out center tags;")) for file, parts in spots.items())]


def terrain_source(area: Box) -> Source:
    box = area.expanded(TERRAIN_MARGIN_M)
    params = [
        ("service", "WCS"),
        ("request", "GetCoverage"),
        ("version", "2.0.1"),
        ("coverageId", f"Elevacion{EPSG}_5"),
        ("subset", f"x({box.min_x},{box.max_x})"),
        ("subset", f"y({box.min_y},{box.max_y})"),
        ("format", "application/asc"),
    ]
    return Source("mdt05.asc", "MDT05 PNOA-LiDAR (IGN)", f"{WCS_URL}?{urlencode(params)}", EPSG, b"")


def surface_sources(area: Box) -> list[Source]:
    sources = []
    for coverage, product in SURFACES.items():
        params = [
            ("service", "WCS"),
            ("request", "GetCoverage"),
            ("version", "2.0.1"),
            ("coverageId", coverage),
            ("subset", f"x({area.min_x},{area.max_x})"),
            ("subset", f"y({area.min_y},{area.max_y})"),
            ("format", "image/tiff"),
        ]
        sources.append(Source(f"{coverage}.tif", product, f"{WCS_SURFACE_URL}?{urlencode(params)}", 3042, b"II*\x00"))
    return sources


def ortho_sources(area: Box) -> list[Source]:
    width = (area.max_x - area.min_x) / ORTHO_SPLIT
    height = (area.max_y - area.min_y) / ORTHO_SPLIT
    sources = []
    for row in range(ORTHO_SPLIT):
        for column in range(ORTHO_SPLIT):
            min_x, min_y = area.min_x + column * width, area.min_y + row * height
            params = {
                "service": "WMS",
                "request": "GetMap",
                "version": "1.3.0",
                "layers": "OI.OrthoimageCoverage",
                "styles": "",
                "crs": f"EPSG:{EPSG}",
                "bbox": f"{min_x},{min_y},{min_x + width},{min_y + height}",
                "width": round(width / ORTHO_M_PER_PIXEL),
                "height": round(height / ORTHO_M_PER_PIXEL),
                "format": "image/jpeg",
            }
            url = f"{WMS_URL}?{urlencode(params)}"
            sources.append(Source(f"pnoa_{column}_{row}.jpg", "PNOA máxima actualidad (IGN)", url, EPSG, b"\xff\xd8"))
    return sources


def municipal_sources() -> list[Source]:
    return [Source(SHEET_FILE.format(sheet), f"Cartografía municipal, hoja {sheet} (Gerencia de Urbanismo)", f"{MUNICIPAL_URL}/{sheet}.zip", EPSG, b"PK") for sheet in SHEETS]


def tree_sources(area: Box) -> list[Source]:
    """Inventario municipal de árboles y palmeras, en páginas del tamaño que admite el servicio."""
    sources = []
    for layer, number, files in (("Arboles", 13, TREE_FILES), ("Palmeras", 12, (PALM_FILE,))):
        for page, file in enumerate(files):
            params = {"f": "json", "where": "1=1", "geometry": f"{area.min_x},{area.min_y},{area.max_x},{area.max_y}", "geometryType": "esriGeometryEnvelope", "inSR": EPSG, "outSR": EPSG,
                      "outFields": "ESPECIE,ALTURA,PERIMETRO,GESTION,TIPO_MARRA", "orderByFields": "OBJECTID", "resultOffset": page * TREE_PAGE_ROWS, "resultRecordCount": TREE_PAGE_ROWS}
            url = f"{TREES_URL}/Parques_y_Jardines_Inventario_de_{layer}/FeatureServer/{number}/query?{urlencode(params)}"
            sources.append(Source(file, f"Inventario municipal de {layer.lower()} (Servicio de Parques y Jardines, IDE.Sevilla)", url, EPSG, b"{"))
    return sources


def all_sources(area: Box) -> list[Source]:
    catastro = Source("catastro_bu_41900.zip", "Catastro INSPIRE, edificios", CATASTRO_URL, EPSG, b"PK")
    return [*osm_sources(area), catastro, terrain_source(area), *surface_sources(area), *municipal_sources(), *tree_sources(area), *ortho_sources(area)]


def fetch(source: Source, folder: Path) -> dict[str, str | int]:
    with urlopen(Request(source.url, data=source.body, headers=HEADERS), timeout=TIMEOUT_S) as response:
        content = response.read()
        modified = response.headers.get("Last-Modified", "")
    if not content.startswith(source.magic):
        raise ValueError(f"{source.file}: respuesta inesperada: {content[:200]!r}")
    (folder / source.file).write_bytes(content)
    LOG.info("%s: %d bytes", source.file, len(content))
    return {
        "file": source.file,
        "product": source.product,
        "url": source.url,
        "epsg": source.epsg,
        "downloaded": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "last_modified": modified,
        "bytes": len(content),
        "sha256": hashlib.sha256(content).hexdigest(),
    }


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    manifest_path = RAW_DIR / "manifest.json"
    known = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() and "--force" not in sys.argv else []
    pending = [source for source in all_sources(AREA) if source.file not in {entry["file"] for entry in known}]
    if not pending:
        LOG.info("Los datos ya están descargados. Usa --force para repetir la descarga.")
        return
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        entries = known + list(pool.map(lambda source: fetch(source, RAW_DIR), pending))
    manifest_path.write_text(json.dumps(entries, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
