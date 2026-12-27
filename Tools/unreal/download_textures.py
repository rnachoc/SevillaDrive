"""Descarga las texturas CC0 de Poly Haven y comprueba su huella. Uso: python download_textures.py"""

import hashlib
import json
import logging
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

LOG = logging.getLogger(__name__)
API = "https://api.polyhaven.com/files/"
OUT_DIR = Path(__file__).resolve().parents[2] / "Art" / "texturas"
RESOLUTION = "2k"
# Las cortezas, la lona y el metal cubren un metro o menos: con 1K ya hay un punto por milímetro.
SMALL = "1k"
MAPS = ("Diffuse", "nor_dx", "arm")
TEXTURES = (
    "leafy_grass",
    "gravelly_sand",
    "clean_asphalt",
    "granite_tile",
    "cobblestone_floor_08",
    "painted_plaster_wall",
    "white_plaster_02",
    "red_brick_03",
    "clay_roof_tiles_02",
    "sandstone_blocks_05",
    "beige_wall_001",
    "blue_plaster_wall",
    "plastered_wall",
    "concrete_wall_008",
    "concrete_pavement_02",
    "granite_tile_04",
    "asphalt_pit_lane",
    "oak_veneer_01",
)
DETAILS = ("chinese_hackberry_bark", "bark_willow_02", "japanese_camphor_bark", "japanese_sycamore", "palm_bark", "palm_tree_bark", "rough_linen", "green_metal_rust")


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "texture-client/1.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def download(texture: str) -> str:
    resolution = SMALL if texture in DETAILS else RESOLUTION
    files: dict[str, Any] = json.loads(fetch(API + texture))
    for name in MAPS:
        entry = files[name][resolution]["jpg"]
        path = OUT_DIR / f"{texture}_{name.lower()}.jpg"
        if path.exists() and hashlib.md5(path.read_bytes()).hexdigest() == entry["md5"]:
            continue
        data = fetch(entry["url"])
        if hashlib.md5(data).hexdigest() != entry["md5"]:
            raise ValueError(f"Huella incorrecta: {entry['url']}")
        path.write_bytes(data)
    return texture


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        for texture in pool.map(download, TEXTURES + DETAILS):
            LOG.info("%s", texture)


if __name__ == "__main__":
    main()
