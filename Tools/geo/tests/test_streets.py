import numpy as np
import pytest
import shapely

from sevilla_geo import fixtures, streets
from sevilla_geo.betis import KERB_M, Place
from sevilla_geo.osm import OsmData, Road, Way, parse


def flat(xs: np.ndarray, ys: np.ndarray) -> np.ndarray:
    return np.full(np.shape(xs), 7.0)


def avenue(width: float = 10.0, kind: str = "primary", **tags: str) -> tuple[Road, OsmData]:
    road = Road(1, "Prueba", kind, width, False, shapely.LineString([(0, 0), (100, 0)]))
    return road, OsmData({1: (0.0, 0.0), 2: (100.0, 0.0)}, {1: Way(1, (1, 2), {"highway": kind, **tags})}, [])


def test_road_edge_moves_to_the_measured_kerb() -> None:
    road = shapely.box(0, -5, 100, 5)
    moved = streets.to_kerb(road, [np.array([(-5.0, 6.5), (105.0, 6.5)])], shapely.Polygon())
    assert moved.contains(shapely.Point(50, 6.3))
    assert not moved.contains(shapely.Point(50, 6.7))
    assert moved.bounds[1] == pytest.approx(-5, abs=0.05)


def test_road_edge_without_kerb_stays() -> None:
    road = shapely.box(0, -5, 100, 5)
    crossing = [np.array([(50.0, 4.0), (50.0, 9.0)])]
    assert streets.to_kerb(road, crossing, shapely.Polygon()).symmetric_difference(road).area < 1.0


def test_protected_ground_is_not_touched() -> None:
    road = shapely.box(0, -5, 100, 5)
    moved = streets.to_kerb(road, [np.array([(-5.0, 6.5), (105.0, 6.5)])], shapely.box(-10, -10, 110, 10))
    assert moved.symmetric_difference(road).area < 0.5


def test_footway_is_a_kerb_higher_and_drops_at_crossings() -> None:
    road, _ = avenue()
    height = streets.footway_height(flat, [road], np.array([(50.0, 5.5)]), shapely.Polygon())
    z = height(np.array([20.0, 50.0]), np.array([6.0, 5.5]))
    assert z == pytest.approx([7.0 + KERB_M, 7.0])


def test_shared_surface_streets_have_no_kerb() -> None:
    road, _ = avenue(4.5, "living_street")
    assert streets.footway_height(flat, [road], np.empty((0, 2)), shapely.Polygon())(np.array([20.0]), np.array([2.4])) == pytest.approx([7.0])


def test_two_way_avenue_has_a_double_line_in_the_middle() -> None:
    road, data = avenue(13.0, lanes="4")
    lines = shapely.union_all(streets.lane_lines(data, [road], shapely.box(0, -20, 100, 20)))
    middle = lines.intersection(shapely.LineString([(49, -1), (49, 1)]))
    assert len(shapely.get_parts(middle)) == 2


def test_roundabout_has_no_line_between_directions() -> None:
    road, data = avenue(13.0, lanes="4", junction="roundabout")
    lines = shapely.union_all(streets.lane_lines(data, [road], shapely.box(0, -20, 100, 20)))
    assert lines.intersection(shapely.LineString([(8, -1), (8, 1)])).is_empty


def test_signals_face_the_traffic_of_their_side() -> None:
    road, data = avenue()
    toward, travel, gap, _ = fixtures._nearest(np.array([(50.0, -6.0), (50.0, 6.0)]), [road], data)
    assert travel[:, 0] == pytest.approx([1, -1])
    assert toward[:, 1] == pytest.approx([1, -1])
    assert gap == pytest.approx([1, 1])


def test_nothing_stands_on_the_roadway() -> None:
    road, data = avenue()
    site = fixtures.Site(shapely.box(0, -5, 100, 5), shapely.Polygon(), shapely.Polygon(), flat, flat)
    empty = {code: np.empty((0, 3)) for code in fixtures.CODES}
    placed = fixtures.places(empty | {"198172": np.array([(50.0, 0.0, 0.0), (50.0, 7.0, 0.0)]), "168136": np.array([(50.0, 0.0, 0.0)])}, [road], data, shapely.MultiPoint(), road.line, site)
    assert [p.y for p in placed["Papelera"]] == [7.0]
    assert len(placed["TapaRedonda"]) == 1


def test_sign_next_to_a_crossing_warns_of_it() -> None:
    assert fixtures.sign_model(np.array([3.0, 0.0]), shapely.MultiPoint([(0, 0)])) == "SenalPaso"


def test_trees_on_grass_have_no_pit() -> None:
    grove = {"Naranjo0": [Place(0, 0, 7, 0), Place(20, 0, 7, 0)]}
    assert [p.x for p in fixtures.tree_pits(grove, shapely.box(-5, -5, 5, 5), shapely.LineString([(0, 5), (20, 5)]))] == [20]


def test_grass_and_sand_do_not_overlap_the_kerb() -> None:
    land, road = shapely.box(0, 0, 50, 50), shapely.box(-10, 0, 0, 50)
    rest, surfaces = streets.split_land(land, road, shapely.box(0, 0, 20, 20), shapely.box(10, 10, 40, 40))
    areas = [region.area for _, _, region in surfaces]
    assert rest.area + sum(areas) == pytest.approx(land.area, abs=0.01)
    assert areas[0] == pytest.approx(50 * streets.KERB_WIDTH_M, abs=0.1)


def test_open_stripe_of_a_crossing_is_filled() -> None:
    outline = [np.array([[2.0, 0.0], [0.0, 0.0], [0.0, 0.5]]), np.array([[0.0, 0.5], [2.0, 0.5]])]

    shapes, _ = streets.measured_marks(outline)

    assert sum(s.area for s in shapes) == pytest.approx(1.0, abs=0.02)


def test_plain_line_stays_a_line() -> None:
    shapes, _ = streets.measured_marks([np.array([[0.0, 0.0], [10.0, 0.0]])])

    assert sum(s.area for s in shapes) == pytest.approx(10.0 * streets.LINE_M, abs=0.02)


def test_spikes_and_slits_leave_the_edge() -> None:
    spike, slit = shapely.box(4, 10, 4.4, 14), shapely.box(7, 6, 7.4, 10)

    clean = streets.without_spikes(shapely.box(0, 0, 10, 10).union(spike).difference(slit))

    assert clean.symmetric_difference(shapely.box(0, 0, 10, 10)).area < 0.05


def test_block_corners_are_rounded_and_islands_kept() -> None:
    block, island = shapely.box(10, 10, 40, 40), shapely.box(60, 10, 61.5, 30)

    road = streets.round_corners(shapely.box(0, 0, 80, 50).difference(block).difference(island))

    assert road.contains(shapely.Point(10.1, 10.1))
    assert not road.intersects(shapely.box(60.1, 10.1, 61.4, 29.9))
    assert not road.contains(shapely.Point(10.1, 25))


def test_road_still_meets_the_bridge() -> None:
    road, bridge = shapely.box(0, -5, 60, 5), shapely.box(60, -5, 90, 5)

    moved = streets.to_kerb(road, [np.array([(-5.0, 6.5), (65.0, 6.5)])], bridge)

    assert moved.contains(shapely.box(59.5, -4.9, 59.99, 4.9))


def test_every_zone_has_its_own_lamp() -> None:
    avenue = shapely.LineString([(0, 0), (100, 0)])

    assert fixtures.lamp_model(fixtures.ALTOZANO.centroid, 1.0, 12.0, avenue) == "FarolaAltozano"
    assert fixtures.lamp_model(shapely.Point(50, 8), 2.0, 12.0, avenue) == "FarolaAlta"
    assert fixtures.lamp_model(shapely.Point(50, 20), 14.0, 12.0, avenue) == "FarolaDoble"
    assert fixtures.lamp_model(shapely.Point(50, 90), 1.0, 5.0, avenue) == "Farola"


def test_gantry_reaches_over_the_road_and_does_not_repeat() -> None:
    north, west = np.array([0.0, 1.0]), np.array([-1.0, 0.0])
    armed: list[np.ndarray] = []

    assert fixtures.light_model(np.array([0.0, 0.0]), west, north, 1.0, 12.0, armed) == "SemaforoBaculo"
    assert fixtures.light_model(np.array([3.0, 0.0]), west, north, 1.0, 12.0, armed) == "Semaforo"
    assert fixtures.light_model(np.array([40.0, 0.0]), -west, north, 1.0, 12.0, armed) == "SemaforoBaculoD"
    assert fixtures.light_model(np.array([80.0, 0.0]), west, north, 1.0, 5.0, armed) == "Semaforo"


def test_amenities_keep_clear_of_the_circuit_lane() -> None:
    data = parse({"elements": [{"type": "node", "id": 1, "lon": -6.0, "lat": 37.385}, {"type": "node", "id": 2, "lon": -5.999, "lat": 37.385}, {"type": "way", "id": 1, "nodes": [1, 2], "tags": {"highway": "primary"}}]})
    road = Road(1, "", "primary", 10.0, False, shapely.LineString([(0, 0), (100, 0)]))
    flat = lambda xs, ys: np.zeros(len(xs))
    site = fixtures.Site(shapely.box(0, -5, 100, 5), shapely.Polygon(), shapely.Polygon(), flat, flat)
    items = [(np.array([20.0, 1.0]), {"amenity": "recycling"}), (np.array([50.0, 8.0]), {"amenity": "recycling"}), (np.array([53.0, 8.0]), {"amenity": "recycling"}), (np.array([70.0, 8.0]), {"highway": "bus_stop", "shelter": "yes"}), (np.array([80.0, 8.0]), {"amenity": "bank"})]

    placed = fixtures.amenities(items, [road], data, road.line, site)

    assert {piece: [p.x for p in rows] for piece, rows in placed.items()} == {"Reciclaje": [50.0], "Marquesina": [70.0]}
    assert placed["Marquesina"][0].yaw == -90.0


def test_supports_in_a_row_are_flagpoles() -> None:
    found = fixtures.flagpoles([Place(6.0 * k, 0, 7, 0) for k in range(4)] + [Place(60, 0, 7, 0)])
    assert [p.x for p in found["Mupi"]] == [60]
    assert [p.x for p in found["Mastil"] + found["MastilRojo"]] == [0, 12, 6, 18]
    assert not any(fixtures.flagpoles([]).values())


def test_statues_use_a_generic_figure_of_their_kind() -> None:
    tags = {"artwork_type": "statue"}
    assert fixtures.amenity(tags | {"name": "Monumento a la Condesa de Barcelona"}) == "EstatuaEcuestre"
    assert fixtures.amenity(tags) == "EstatuaHombre"
    assert fixtures.amenity({"artwork_type": "mural"}) is None
