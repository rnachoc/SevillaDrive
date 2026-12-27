"""Puente de Triana en planta y en alzado: tablero, accesos y marcas viales, medidos en la cartografía municipal 1:1.000."""

from typing import Any

import numpy as np
import shapely

from .betis import Layer, smooth, table
from .ground import SurfaceHeights
from .mesh import SNAP_M, Array, cut, drape, meet
from .osm import Bridge

# Eje del tablero de Triana a Sevilla, en metros locales. A cada lado: borde, bordillo y carril bici, ±0,1 m.
AXIS = np.array([(-364.65, 295.22), (-265.46, 426.77)])
HALF_WIDTH_M = 8.5
ROAD_HALF_M = 3.4
BIKE_LANE_M = (3.7, 5.3)
KERB_M = 0.12
# Cota de la calzada según el avance por el eje; fuera de los extremos manda el MDT.
ROAD_Z = ((-44.0, 11.10), (-40.0, 11.20), (-30.0, 11.65), (-20.0, 12.15), (0.0, 12.45), (140.0, 12.42), (164.7, 12.33), (200.0, 11.12), (212.0, 11.00))
APPROACH_FADE_M = 10.0
CORRIDOR_M = (9.5, 13.0)
# Suelo bajo el tablero: orilla y muelle de Triana, orilla de Sevilla y paso inferior.
UNDER_Z = ((12.0, 2.54), (16.0, 2.2), (138.0, 2.0), (139.9, 2.5), (140.0, 5.05), (165.0, 5.05))
# Muelles bajos junto al estribo de Triana: contorno (avance, separación hacia Betis) y cota.
QUAYS = {
    "MuelleFaro": (((3.0, 8.5), (30.0, 8.5), (30.0, 36.0), (-1.6, 36.0), (-1.6, 22.7), (3.0, 22.7)), 2.30),
    "MuelleCastillo": (((-0.9, -8.5), (30.0, -8.5), (30.0, -42.5), (-2.9, -42.5), (-0.9, -10.0)), 3.00),
}
PAINT_LIFT_M = 0.012
# Franjas continuas: (borde interior, ancho), a los dos lados del eje.
LINES_M = ((0.09, 0.11),)
BIKE_LINES_M = ((3.7, 0.10), (5.2, 0.10))
ZEBRA_M = ((1.0, 5.0), (156.0, 160.0))
ZEBRA_STRIPE_M = 0.5

LENGTH_M = float(np.linalg.norm(AXIS[1] - AXIS[0]))
ALONG = (AXIS[1] - AXIS[0]) / LENGTH_M
ACROSS = np.array([ALONG[1], -ALONG[0]])


def _frame(xs: Array, ys: Array) -> tuple[Array, Array]:
    """Avance por el eje y separación hacia Betis."""
    x, y = xs - AXIS[0, 0], ys - AXIS[0, 1]
    return x * ALONG[0] + y * ALONG[1], x * ACROSS[0] + y * ACROSS[1]


def _outline(points: Any) -> Any:
    return shapely.set_precision(shapely.Polygon([AXIS[0] + ALONG * a + ACROSS * b for a, b in points]), SNAP_M)


def _strip(t: tuple[float, float], n: tuple[float, float]) -> Any:
    return _outline(((t[0], n[0]), (t[1], n[0]), (t[1], n[1]), (t[0], n[1])))


def carve_quays(land: Any) -> tuple[Any, list[Layer]]:
    """Baja el suelo de los muelles junto al estribo, que el MDT mezcla con la calle de arriba."""
    layers = [Layer(name, "Muelle", meet(land, _outline(points)), lambda xs, ys, z=height: np.full_like(xs, z)) for name, (points, height) in QUAYS.items()]
    return cut(land, shapely.union_all([layer.region for layer in layers])), layers


def measured(bridge: Bridge) -> Bridge:
    """El puente de OSM con el tablero y el eje medidos."""
    return bridge._replace(deck=_strip((0.0, LENGTH_M), (-HALF_WIDTH_M, HALF_WIDTH_M)), axis=shapely.LineString(AXIS))


def road() -> Any:
    return _strip((-1.0, LENGTH_M + 1.0), (-ROAD_HALF_M, ROAD_HALF_M))


def footways() -> Any:
    return shapely.union_all([_strip((0.0, LENGTH_M), (s * ROAD_HALF_M, s * HALF_WIDTH_M)) for s in (-1, 1)])


def adjust(xs: Array, ys: Array, z: Array) -> Array:
    """Lleva los accesos a la cota municipal; el MDT los rebaja porque promedia con la calle de abajo."""
    t, n = _frame(xs, ys)
    ends = smooth((t - ROAD_Z[0][0]) / APPROACH_FADE_M) * smooth((ROAD_Z[-1][0] - t) / APPROACH_FADE_M)
    weight = ends * (1.0 - smooth((np.abs(n) - CORRIDOR_M[0]) / (CORRIDOR_M[1] - CORRIDOR_M[0])))
    return z + weight * (table(ROAD_Z, t) - z)


def under(xs: Array, ys: Array) -> Array:
    return table(UNDER_Z, _frame(xs, ys)[0])


def raised(heights: SurfaceHeights) -> Any:
    """Acera del puente, con el bordillo rebajado en los extremos."""
    def height(xs: Array, ys: Array) -> Array:
        t, _ = _frame(xs, ys)
        return heights.on_deck(xs, ys) + KERB_M * smooth(np.minimum(t, LENGTH_M - t) / 2.0)
    return height


def split_deck(side: Any, bridge: Bridge) -> tuple[Any, list[tuple[str, str, Any]]]:
    """Separa el carril bici y la acera del puente del resto de tableros."""
    lanes = shapely.union_all([_strip((-5.0, LENGTH_M + 5.0), (s * BIKE_LANE_M[0], s * BIKE_LANE_M[1])) for s in (-1, 1)])
    mine = meet(side, bridge.deck)
    bike = meet(mine, lanes)
    walk = cut(mine, bike)
    return cut(side, mine), [("CarrilBici", "CarrilBici", bike), ("PuenteLosa", "Acera", walk)]


def _painted(strips: list[Any], bridge: Bridge, height: Any) -> Array:
    paint = shapely.union_all(strips).intersection(bridge.deck, grid_size=SNAP_M)
    return drape(paint, lambda xs, ys: height(xs, ys) + PAINT_LIFT_M)


def _lines(lines: tuple[tuple[float, float], ...], gap: float) -> list[Any]:
    return [_strip((gap, LENGTH_M - gap), (s * inner, s * (inner + width))) for inner, width in lines for s in (-1, 1)]


def bridge_marks(bridge: Bridge, heights: SurfaceHeights) -> Array:
    zebras = [_strip(t, (n, n + ZEBRA_STRIPE_M)) for t in ZEBRA_M for n in np.arange(-3.25, 3.0, 2 * ZEBRA_STRIPE_M)]
    return np.concatenate([_painted(_lines(LINES_M, 9.0) + zebras, bridge, heights.on_deck), _painted(_lines(BIKE_LINES_M, 0.0), bridge, raised(heights))])
