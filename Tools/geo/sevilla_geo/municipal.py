"""Cartografía de la Gerencia de Urbanismo de Sevilla (shapefile). No usa datos de OSM ni del Catastro."""

import struct
import zipfile
from collections import defaultdict
from collections.abc import Collection, Iterable, Iterator, Mapping
from pathlib import Path
from typing import NamedTuple

import numpy as np
from numpy.typing import NDArray

from .config import ORIGIN

SHEETS = ("T06-01", "T01-08", "T01-07", "T11-01")
SHEET_FILE = "municipal_{}.zip"
SPOT_HEIGHTS = "028112"
LAYER_FIELD = "Layer"
CODE_LENGTH = 6
# Las cotas del archivo vienen en metros por 1e-16.
HEIGHT_SCALE = 1e16
LINES = (3, 5, 13, 15)


class Shape(NamedTuple):
    """Trazo de una capa, en metros locales. `z` es la cota del primer punto, sin escalar."""

    code: str
    points: NDArray[np.float64]
    z: float


def _field(header: bytes, name: str) -> slice:
    offset, position = 1, 32
    while header[position] != 0x0D:
        length = header[position + 16]
        if header[position : position + 11].split(b"\0")[0].decode() == name:
            return slice(offset, offset + length)
        offset, position = offset + length, position + 32
    raise ValueError(f"El archivo municipal no tiene el campo {name}")


def shapes(path: Path, codes: Collection[str]) -> Iterator[Shape]:
    """Trazos de las capas pedidas, por el código con que empieza su nombre."""
    with zipfile.ZipFile(path) as archive:
        names = {Path(name).suffix: name for name in archive.namelist()}
        geometry, table = archive.read(names[".shp"]), archive.read(names[".dbf"])
    header, width = struct.unpack("<HH", table[8:12])
    layer = _field(table, LAYER_FIELD)
    position, row = 100, 0
    while position < len(geometry):
        length = struct.unpack(">I", geometry[position + 4 : position + 8])[0] * 2
        record = table[header + row * width : header + (row + 1) * width]
        code = record[layer][:CODE_LENGTH].decode()
        if code in codes:
            yield from _lines(code, geometry[position + 8 : position + 8 + length])
        position, row = position + 8 + length, row + 1


def _lines(code: str, body: bytes) -> Iterator[Shape]:
    kind = struct.unpack("<I", body[:4])[0]
    if kind not in LINES:
        return
    parts, total = struct.unpack("<II", body[36:44])
    starts = [*struct.unpack(f"<{parts}I", body[44 : 44 + 4 * parts]), total]
    offset = 44 + 4 * parts
    points = np.frombuffer(body, "<f8", total * 2, offset).reshape(-1, 2) - ORIGIN
    heights = np.frombuffer(body, "<f8", total, offset + 16 * total + 16) if kind > 10 else np.zeros(total)
    for a, b in zip(starts[:-1], starts[1:]):
        yield Shape(code, points[a:b], float(heights[a]))


def symbols(paths: Iterable[Path], codes: Mapping[str, float]) -> dict[str, NDArray[np.float64]]:
    """Centro de cada símbolo por capa: x, y y cota. `codes` da el tamaño del símbolo, que son varios trazos."""
    found: dict[str, dict[tuple[int, int], list[tuple[float, float, float]]]] = {code: defaultdict(list) for code in codes}
    for path in paths:
        for shape in shapes(path, codes):
            x, y = (shape.points.min(axis=0) + shape.points.max(axis=0)) / 2
            size, cells = codes[shape.code], found[shape.code]
            column, row = int(x // size), int(y // size)
            around = (known for i in (-1, 0, 1) for j in (-1, 0, 1) for known in cells.get((column + i, row + j), ()))
            if all((x - a) ** 2 + (y - b) ** 2 > size**2 for a, b, _ in around):
                cells[column, row].append((float(x), float(y), shape.z * HEIGHT_SCALE))
    return {code: np.array([spot for rows in cells.values() for spot in rows]).reshape(-1, 3) for code, cells in found.items()}


def sheet_paths(folder: Path) -> list[Path]:
    return [folder / SHEET_FILE.format(sheet) for sheet in SHEETS]
