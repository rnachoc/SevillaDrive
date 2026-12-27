"""Suelo, calles, puentes y río a partir de OSM y del MDT. No usa datos del Catastro."""

from collections.abc import Callable, Iterable, Sequence
from typing import Any, NamedTuple

import numpy as np
import shapely
from numpy.typing import NDArray

from .mesh import SNAP_M, Array, Part, boundary_edges, cut, drape, meet, parapet, skirt, tiles
from .osm import Bridge, Road
from .terrain import Grid, ground_heights, water_level

DECK_THICKNESS_M = 1.2
DECK_BLEND_M = 8.0
MIN_ISLAND_M2 = 10.0
DECK_END_REACH_M = 20.0
APPROACH_M = 8.0
PARAPET_M = 1.0
RIVER_BED_M = 1.5
UNDER_DECK_CLEARANCE_M = 1.5
WATER_CELL_M = 50.0


# Un canto a esta distancia del tablero es suyo: la acera va algo más alta que la calzada.
DECK_EDGE_M = 0.3
JOINT_M = 0.3


class Regions(NamedTuple):
    """Reparto de la zona sin solapes: calle, resto de tierra, tablero de puente y agua."""

    road: Any
    land: Any
    deck_road: Any
    deck_side: Any
    water: Any


def _snap(geometry: Any) -> Any:
    return shapely.set_precision(geometry, SNAP_M)


def fill_islands(paved: Any) -> Any:
    """Rellena los huecos diminutos que dejan entre sí los ejes de un cruce."""
    holes = [shapely.Polygon(ring) for part in shapely.get_parts(paved) for ring in part.interiors]
    return shapely.union_all([paved, *(hole for hole in holes if hole.area < MIN_ISLAND_M2)])


def partition(area: Any, roads: Iterable[Road], bridges: Iterable[Bridge], water: Any, extra_road: Any = None, footway: Any = None) -> Regions:
    streets = [r.line.buffer(r.width / 2, cap_style="round") for r in roads] + ([] if extra_road is None else [extra_road])
    paved = _snap(fill_islands(shapely.union_all(streets)))
    if footway is not None:
        paved = cut(paved, _snap(footway))
    deck = _snap(shapely.union_all([b.deck for b in bridges])).intersection(area, grid_size=SNAP_M)
    river = _snap(water).intersection(area, grid_size=SNAP_M)
    dry = area.difference(shapely.union_all([river, deck], grid_size=SNAP_M), grid_size=SNAP_M)
    return Regions(
        road=dry.intersection(paved, grid_size=SNAP_M),
        land=dry.difference(paved, grid_size=SNAP_M),
        deck_road=deck.intersection(paved, grid_size=SNAP_M),
        deck_side=deck.difference(paved, grid_size=SNAP_M),
        water=river,
    )


def deck_ends(bridge: Bridge) -> Any:
    """Lados cortos del tablero, donde se une con tierra."""
    points = shapely.get_coordinates(bridge.axis)
    direction = (points[-1] - points[0]) / np.linalg.norm(points[-1] - points[0])
    ring = shapely.get_coordinates(bridge.deck.exterior)
    along = ring @ direction
    ends = []
    for a, b in zip(ring[:-1], ring[1:]):
        length = np.linalg.norm(b - a)
        middle = (a + b) / 2 @ direction
        near = min(middle - along.min(), along.max() - middle) < DECK_END_REACH_M
        if length > 0 and near and abs((b - a) @ direction) < 0.7 * length:
            ends.append(shapely.linestrings([a, b]))
    return shapely.union_all(ends)


class SurfaceHeights(NamedTuple):
    """Altura del suelo y de los tableros."""

    ground: Grid
    bridges: list[Bridge]
    adjust: Callable[[Array, Array, Array], Array] | None = None

    def on_ground(self, xs: Array, ys: Array) -> Array:
        z = self.ground.sample(xs, ys)
        return z if self.adjust is None else self.adjust(xs, ys, z)

    def on_deck(self, xs: Array, ys: Array) -> Array:
        """Recta entre los dos extremos del puente; junto a tierra coincide con el suelo."""
        points = shapely.points(xs, ys)
        distances = np.array([shapely.distance(points, bridge.deck) for bridge in self.bridges])
        nearest = np.argmin(distances, axis=0)
        result = self.on_ground(xs, ys)
        for index, bridge in enumerate(self.bridges):
            mine = nearest == index
            result[mine] = self._deck_height(bridge, xs[mine], ys[mine], result[mine])
        return result

    def _deck_height(self, bridge: Bridge, xs: Array, ys: Array, ground: Array) -> Array:
        axis = shapely.get_coordinates(bridge.axis)
        start, end = axis[0], axis[-1]
        span = end - start
        t = np.clip(((xs - start[0]) * span[0] + (ys - start[1]) * span[1]) / (span @ span), 0.0, 1.0)
        z_start, z_end = self.on_ground(np.array([start[0], end[0]]), np.array([start[1], end[1]]))
        line = z_start + (z_end - z_start) * t
        ratio = np.clip(shapely.distance(shapely.points(xs, ys), deck_ends(bridge)) / DECK_BLEND_M, 0.0, 1.0)
        weight = ratio * ratio * (3 - 2 * ratio)
        return (1 - weight) * ground + weight * line


def surface_heights(dtm: Grid, roads: list[Road], bridges: list[Bridge], water: Any) -> SurfaceHeights:
    on_land = [r for r in roads if not r.bridge]
    approaches = [deck_ends(b).buffer(APPROACH_M) for b in bridges]
    road_area = shapely.union_all([r.line.buffer(r.width / 2) for r in on_land] + approaches)
    return SurfaceHeights(ground_heights(dtm, water, [r.line for r in on_land], road_area), bridges)


def _is_deck_edge(edges: Array, deck: Any, heights: SurfaceHeights) -> NDArray[np.bool_]:
    """Distingue los bordes del tablero de los de tierra, que comparten planta pero no altura."""
    middle = edges.mean(axis=1)
    if deck.is_empty:
        return np.zeros(len(edges), dtype=bool)
    close = shapely.distance(shapely.points(middle[:, :2]), deck) < 0.05
    result = np.zeros(len(edges), dtype=bool)
    xs, ys, z = middle[close].T
    result[close] = np.abs(z - heights.on_deck(xs, ys)) <= np.abs(z - heights.on_ground(xs, ys))
    return result


def without_joints(edges: Array, road: Any, heights: SurfaceHeights) -> Array:
    """Quita los bordes del tablero en los que la calle sigue a la misma altura: ahí no hay canto ni pretil."""
    if road.is_empty or len(edges) == 0:
        return edges
    xs, ys, _ = edges.mean(axis=1).T
    touching = shapely.distance(shapely.points(xs, ys), road) < 0.05
    level = np.abs(heights.on_deck(xs, ys) - heights.on_ground(xs, ys)) < JOINT_M
    return edges[~(touching & level)]


def ground_parts(regions: Regions, heights: SurfaceHeights, level: float, area: Any, extra: Sequence[Any] = (), modelled: Any = None, under: Any = None, walk: Callable[[Array, Array], Array] | None = None) -> list[Part]:
    """`extra` son capas con su propia altura; `modelled`, el tablero que se modela aparte y `under`, la altura del suelo bajo él. `walk` es la cota de las aceras."""
    parts: list[Part] = []
    surfaces = []
    layers = (
        ("Calle", "Calle", regions.road, heights.on_ground),
        ("Suelo", "Suelo", regions.land, walk or heights.on_ground),
        ("PuenteCalle", "Calle", regions.deck_road, heights.on_deck),
        ("PuenteAcera", "Suelo", regions.deck_side, heights.on_deck),
        *extra,
    )
    grid = tiles(area.bounds)
    for name, material, region, height in layers:
        for c, r, box in grid:
            triangles = drape(meet(region, box), height)
            surfaces.append(triangles)
            parts.append(Part(f"SM_{name}_{c}_{r}".replace("-", "m"), material, triangles))

    edges = boundary_edges(np.concatenate(surfaces))
    deck = shapely.union_all([regions.deck_road, regions.deck_side], grid_size=SNAP_M)
    if modelled is not None:
        middle = edges.mean(axis=1)
        own = (shapely.distance(shapely.points(middle[:, :2]), modelled) < 0.05) & (np.abs(middle[:, 2] - heights.on_deck(middle[:, 0], middle[:, 1])) < DECK_EDGE_M)
        edges = edges[~own]
    on_deck = _is_deck_edge(edges, deck, heights)
    bank = edges[~on_deck]
    sides = without_joints(edges[on_deck], regions.road, heights)
    hidden = deck
    if modelled is not None:
        hidden = cut(hidden, modelled)
    parts.append(Part("SM_Orillas", "Muro", skirt(bank, np.full((len(bank), 2), level - RIVER_BED_M))))
    parts.append(Part("SM_PuenteCantos", "Muro", skirt(sides, sides[..., 2] - DECK_THICKNESS_M)))
    parts.append(Part("SM_PuentePretiles", "Muro", parapet(sides, PARAPET_M)))
    parts.append(Part("SM_PuenteBase", "Muro", _deck_underside(hidden, heights)))
    parts.append(Part("SM_BajoPuente", "Suelo", _under_deck(hidden, regions.water, heights)))
    if modelled is not None and under is not None:
        parts.append(Part("SM_BajoTriana", "Muelle", drape(cut(modelled, regions.water), under)))
    parts.append(Part("SM_Rio", "Agua", drape(regions.water, lambda xs, ys: np.full_like(xs, level), WATER_CELL_M)))
    return parts


def _deck_underside(deck: Any, heights: SurfaceHeights) -> Array:
    if deck.is_empty:
        return np.empty((0, 3, 3))
    return drape(deck, lambda xs, ys: heights.on_deck(xs, ys) - DECK_THICKNESS_M)[:, ::-1]


def _under_deck(deck: Any, water: Any, heights: SurfaceHeights) -> Array:
    """Tierra que queda debajo de un puente, solo donde hay hueco para verla."""
    triangles = drape(cut(deck, water), heights.on_ground)
    if len(triangles) == 0:
        return triangles
    clearance = heights.on_deck(triangles[..., 0], triangles[..., 1]) - triangles[..., 2]
    return triangles[clearance.min(axis=1) > UNDER_DECK_CLEARANCE_M]


__all__ = ["Regions", "SurfaceHeights", "ground_parts", "partition", "surface_heights", "water_level"]
