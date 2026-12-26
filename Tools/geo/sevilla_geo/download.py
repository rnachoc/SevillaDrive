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

LOG = logging.getLogger(__name__)
TIMEOUT_S = 180
HEADERS = {"User-Agent": "geodata-client/1.0"}
TERRAIN_MARGIN_M = 50.0
ORTHO_SPLIT = 2
ORTHO_M_PER_PIXEL = 0.25

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
CATASTRO_URL = "https://www.catastro.hacienda.gob.es/INSPIRE/Buildings/41/41900-SEVILLA/A.ES.SDGC.BU.41900.zip"
WCS_URL = "https://servicios.idee.es/wcs-inspire/mdt"
WMS_URL = "https://www.ign.es/wms-inspire/pnoa-ma"


class Source(NamedTuple):
    file: str
    product: str
    url: str
    epsg: int
    magic: bytes
    body: bytes | None = None


def osm_source(area: Box) -> Source:
    to_wgs84 = Transformer.from_crs(EPSG, 4326, always_xy=True)
    west, south, east, north = to_wgs84.transform_bounds(*area)
    box = f"{south:.6f},{west:.6f},{north:.6f},{east:.6f}"
    query = (
        "[out:json][timeout:120];("
        f'way["highway"]({box});way["natural"="water"]({box});relation["natural"="water"]({box});'
        f'way["man_made"="bridge"]({box});relation["man_made"="bridge"]({box});'
        ");(._;>;);out body;"
    )
    body = urlencode({"data": query}).encode()
    return Source("osm.json", "OpenStreetMap", OVERPASS_URL, 4326, b"{", body)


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


def all_sources(area: Box) -> list[Source]:
    catastro = Source("catastro_bu_41900.zip", "Catastro INSPIRE, edificios", CATASTRO_URL, EPSG, b"PK")
    return [osm_source(area), catastro, terrain_source(area), *ortho_sources(area)]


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
    if manifest_path.exists() and "--force" not in sys.argv:
        LOG.info("Los datos ya están descargados. Usa --force para repetir la descarga.")
        return
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        entries = list(pool.map(lambda source: fetch(source, RAW_DIR), all_sources(AREA)))
    manifest_path.write_text(json.dumps(entries, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
