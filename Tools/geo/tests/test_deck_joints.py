from types import SimpleNamespace

import numpy as np
import shapely

from sevilla_geo.ground import without_joints

ROAD = shapely.box(0, -5, 60, 5)


def _edge(x0: float, y0: float, x1: float, y1: float) -> list[list[float]]:
    return [[x0, y0, 10.0], [x1, y1, 10.0]]


def _heights(ground: float) -> SimpleNamespace:
    return SimpleNamespace(on_deck=lambda xs, ys: np.full_like(xs, 10.0), on_ground=lambda xs, ys: np.full_like(xs, ground))


def test_no_parapet_where_the_road_continues() -> None:
    edges = np.array([_edge(60, -5, 60, 2), _edge(60, 5, 90, 5.5)])

    kept = without_joints(edges, ROAD, _heights(10.0))

    assert kept.tolist() == edges[1:].tolist()


def test_deck_over_a_lower_road_keeps_its_edge() -> None:
    edges = np.array([_edge(60, -5, 60, 2)])

    assert len(without_joints(edges, ROAD, _heights(4.0))) == 1
