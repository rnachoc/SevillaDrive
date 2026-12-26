"""Alturas del terreno: lee el MDT del IGN y suaviza calles y orillas."""

from collections.abc import Iterable
from pathlib import Path
from typing import Any, NamedTuple

import numpy as np
import shapely
from numpy.typing import NDArray
from PIL import Image, ImageDraw

from .config import ORIGIN

Array = NDArray[np.float64]

FINE_STEP_M = 1.0
ROAD_SIGMA_M = 7.0
LAND_SIGMA_M = 3.0
ROAD_AXIS_HALF_WIDTH_M = 1.0
ROAD_MEDIAN_REACH_M = 20.0
# Franja en la que la acera pasa de la altura de la calle a la del terreno.
SHOULDER_STEPS_M = (1.0, 2.0, 3.0, 4.0, 5.0)
MIN_BANK_M = 0.8


class Grid(NamedTuple):
    """Malla regular; values[fila, columna] con la fila 0 al sur y (x0, y0) en el centro de la primera celda."""

    x0: float
    y0: float
    step: float
    values: Array

    def sample(self, xs: Array, ys: Array) -> Array:
        rows, columns = self.values.shape
        u = np.clip((np.asarray(xs) - self.x0) / self.step, 0.0, columns - 1.000001)
        v = np.clip((np.asarray(ys) - self.y0) / self.step, 0.0, rows - 1.000001)
        i, j = u.astype(int), v.astype(int)
        fu, fv = u - i, v - j
        south = self.values[j, i] * (1 - fu) + self.values[j, i + 1] * fu
        north = self.values[j + 1, i] * (1 - fu) + self.values[j + 1, i + 1] * fu
        return south * (1 - fv) + north * fv

    def with_values(self, values: Array) -> "Grid":
        return self._replace(values=values)


def parse_asc(text: str) -> Grid:
    """Lee un ArcGrid. El servicio WCS lo envuelve en una cabecera multiparte que se descarta."""
    tokens = text[text.index("ncols") :].split()
    header = {tokens[i].lower(): float(tokens[i + 1]) for i in range(0, 10, 2)}
    start = 10
    if tokens[start].lower() == "nodata_value":
        header["nodata"] = float(tokens[start + 1])
        start += 2
    columns, rows = int(header["ncols"]), int(header["nrows"])
    values = np.array(tokens[start : start + rows * columns], dtype=np.float64).reshape(rows, columns)[::-1]
    if "nodata" in header and np.any(values == header["nodata"]):
        raise ValueError("El MDT tiene celdas sin datos en la zona")
    step = header["cellsize"]
    x0 = header["xllcorner"] + step / 2 - ORIGIN[0]
    y0 = header["yllcorner"] + step / 2 - ORIGIN[1]
    return Grid(x0, y0, step, values)


def load(path: Path) -> Grid:
    return parse_asc(path.read_text(encoding="latin-1"))


def refine(grid: Grid, step: float) -> Grid:
    rows, columns = grid.values.shape
    xs = grid.x0 + np.arange(int((columns - 1) * grid.step / step) + 1) * step
    ys = grid.y0 + np.arange(int((rows - 1) * grid.step / step) + 1) * step
    return Grid(grid.x0, grid.y0, step, grid.sample(*np.meshgrid(xs, ys)))


def rasterize(geometry: Any, grid: Grid) -> NDArray[np.bool_]:
    """Celdas de la malla cuyo centro cae dentro de la geometría, con error de una celda en el borde."""
    rows, columns = grid.values.shape
    image = Image.new("1", (columns, rows))
    draw = ImageDraw.Draw(image)
    for polygon in shapely.get_parts(geometry):
        if polygon.geom_type != "Polygon":
            continue
        rings = [(polygon.exterior, 1), *((ring, 0) for ring in polygon.interiors)]
        for ring, fill in rings:
            pixels = (shapely.get_coordinates(ring) - (grid.x0, grid.y0)) / grid.step
            draw.polygon([tuple(p) for p in pixels], fill=fill)
    return np.array(image, dtype=bool)


def blur(values: Array, sigma: float) -> Array:
    radius = max(1, int(3 * sigma))
    offsets = np.arange(-radius, radius + 1)
    kernel = np.exp(-0.5 * (offsets / sigma) ** 2)
    result = values
    for axis in (0, 1):
        padded = np.pad(result, [(radius, radius) if a == axis else (0, 0) for a in (0, 1)])
        size = values.shape[axis]
        result = sum(w * np.take(padded, range(k, k + size), axis=axis) for k, w in enumerate(kernel))
    return result


def masked_blur(values: Array, mask: NDArray[np.bool_], sigma: float) -> Array:
    """Media gaussiana que solo usa las celdas de la máscara. Fuera de su alcance deja NaN."""
    weight = blur(mask.astype(np.float64), sigma)
    total = blur(np.where(mask, values, 0.0), sigma)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(weight > 1e-6, total / weight, np.nan)


def masked_median(values: Array, mask: NDArray[np.bool_], reach: int) -> Array:
    """Mediana de las celdas de la máscara a menos de reach celdas. Solo cambia las de la máscara."""
    size = 2 * reach + 1
    padded = np.pad(np.where(mask, values, np.nan), reach, constant_values=np.nan)
    windows = np.lib.stride_tricks.sliding_window_view(padded, (size, size))
    steps = np.arange(-reach, reach + 1)
    disc = np.add.outer(steps**2, steps**2) <= reach**2
    result = values.copy()
    result[mask] = np.nanmedian(windows[mask][:, disc], axis=1)
    return result


def water_level(dtm: Grid, water: Any) -> float:
    return float(np.median(dtm.values[rasterize(water, dtm)]))


def ground_heights(dtm: Grid, water: Any, road_axes: Iterable[Any], road_area: Any) -> Grid:
    """Altura final del suelo.

    En la calle manda el perfil del eje, para que un muelle o un talud cercano no la incline.
    La mediana quita antes los hoyos cortos que deja en la malla de 5 m un muelle o una escalera al lado.
    Alrededor de la calle la altura pasa poco a poco a la del terreno.
    """
    fine = refine(dtm, FINE_STEP_M)
    level = water_level(dtm, water)
    land = masked_blur(fine.values, ~rasterize(water, fine), LAND_SIGMA_M / FINE_STEP_M)
    land = np.where(np.isnan(land), fine.values, land)
    land = np.maximum(land, level + MIN_BANK_M)

    axes = shapely.union_all([shapely.buffer(axis, ROAD_AXIS_HALF_WIDTH_M) for axis in road_axes])
    near_axes = rasterize(shapely.buffer(axes, dtm.step), dtm)
    street = refine(dtm.with_values(masked_median(dtm.values, near_axes, round(ROAD_MEDIAN_REACH_M / dtm.step))), FINE_STEP_M)
    road = masked_blur(street.values, rasterize(axes, fine), ROAD_SIGMA_M / FINE_STEP_M)
    road = np.where(np.isnan(road), land, road)

    masks = [rasterize(shapely.buffer(road_area, d), fine) for d in SHOULDER_STEPS_M]
    blend = np.mean([m.astype(np.float64) for m in masks], axis=0)
    return fine.with_values(blend * road + (1.0 - blend) * land)
