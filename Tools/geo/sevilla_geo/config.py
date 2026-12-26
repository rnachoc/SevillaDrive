"""Zona de trabajo, sistema de coordenadas y rutas del pipeline."""

from pathlib import Path
from typing import NamedTuple


class Box(NamedTuple):
    """Recuadro en EPSG:25830, en metros."""

    min_x: float
    min_y: float
    max_x: float
    max_y: float

    def expanded(self, margin: float) -> "Box":
        return Box(self.min_x - margin, self.min_y - margin, self.max_x + margin, self.max_y + margin)


EPSG = 25830
AREA = Box(233650.0, 4140890.0, 235300.0, 4142390.0)
# Punto de EPSG:25830 que coincide con el origen del mapa de Unreal.
ORIGIN = (234500.0, 4141600.0)

GEO_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = GEO_DIR / "data" / "raw"
OUT_DIR = GEO_DIR / "data" / "out"
