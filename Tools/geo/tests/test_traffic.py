import json

import numpy as np
import pytest
import shapely

from sevilla_geo import footpaths, traffic
from sevilla_geo.betis import Place
from sevilla_geo.config import OUT_DIR
from sevilla_geo.osm import OsmData, Way

TWO_WAY = {"highway": "secondary", "lanes": "2"}
SIGNAL = {"elements": [{"type": "node", "id": 9, "tags": {"highway": "traffic_signals"}}]}


def cross(**west) -> OsmData:
    """Cruce de dos calles de 200 m con un semáforo en el acceso oeste."""
    nodes = {1: (-200.0, 0.0), 9: (-15.0, 0.0), 2: (0.0, 0.0), 3: (200.0, 0.0), 4: (0.0, -200.0), 5: (0.0, 200.0)}
    return OsmData(nodes, {1: Way(1, (1, 9, 2), TWO_WAY | west), 2: Way(2, (2, 3), TWO_WAY), 3: Way(3, (4, 2, 5), TWO_WAY)}, [])


def build(data: OsmData, document=SIGNAL) -> traffic.Network:
    return traffic.network(data, document, shapely.LineString([(-200, 0), (200, 0)]), shapely.Point(900, 900).buffer(1.0))


def test_cars_keep_to_the_right() -> None:
    lanes = [l for l in build(cross()).lanes if not l.turn]
    assert len(lanes) == 8
    for lane in lanes:
        ahead = lane.points[-1] - lane.points[0]
        right = np.array([ahead[1], -ahead[0]]) / np.linalg.norm(ahead)
        assert lane.points[0] @ right > 1.0


def test_one_way_streets_only_go_one_way() -> None:
    west = [l for l in build(cross(oneway="yes")).lanes if not l.turn and l.points[:, 0].min() < -50]
    assert len(west) == 2 and all(l.points[0, 0] < l.points[-1, 0] for l in west)


def test_every_lane_leads_somewhere() -> None:
    net = build(cross())
    assert all(l.next or np.abs(l.points[-1]).max() > 190 for l in net.lanes)
    for lane in net.lanes:
        for k in lane.next:
            assert np.allclose(lane.points[-1], net.lanes[k].points[0])


def test_conflicts_are_mutual_and_crossing_paths_have_them() -> None:
    lanes = build(cross()).lanes
    assert all(k in lanes[c].conflicts for k, l in enumerate(lanes) for c in l.conflicts)
    straight = [l for l in lanes if l.turn and abs(traffic.turn_angle(l.points[:3], l.points[-3:])) < 5]
    assert len(straight) == 4 and all(l.conflicts for l in straight)


def test_signal_stops_only_the_approach() -> None:
    stopped = [l for l in build(cross()).lanes if l.stops]
    assert len(stopped) == 1 and stopped[0].points[0, 0] < -100 and stopped[0].points[-1, 0] > -20


@pytest.mark.parametrize("yaws,expected", [([0.0, 180.0, 90.0], [0, 0, 1]), ([10.0, 100.0, -80.0], [0, 1, 1]), ([], [])])
def test_opposite_approaches_share_phase(yaws, expected) -> None:
    assert traffic.phase_of(yaws) == expected


def test_posts_obey_the_approach_they_face() -> None:
    net = traffic.Network([], [2], [(0.0, 0.0, 0.0, 0, 0), (5.0, 5.0, 90.0, 0, 1)])
    places = {"Semaforo": [Place(1, 1, 0, 180.0), Place(1, 1, 0, 270.0), Place(500, 1, 0, 180.0)], "Banco": [Place(0, 0, 0, 180.0)]}
    assert traffic.posts(places, net) == [("Semaforo", 0, 0, 0), ("Semaforo", 1, 0, 1)]


def test_crossing_joins_both_kerbs_and_moves_the_stop_before_it() -> None:
    road = shapely.LineString([(0, 0), (100, 0)])
    routes = footpaths.walks(road.buffer(4, cap_style="flat"), shapely.box(-20, 4, 120, 20).union(shapely.box(-20, -20, 120, -4)), road.buffer(30))
    points = np.column_stack([np.arange(0.0, 101.0, 2.0), np.full(51, -2.0)])
    net = traffic.Network([traffic.Lane(points, 40.0, 1, False, stops=(traffic.Stop(60.0, 0, 0),))], [1], [])
    passes, fixed = footpaths.regulated(footpaths.crossings(np.array([[50.0, 0.0]]), [road], [8.0], routes, net), net)
    assert len(routes) == 2 and len(passes) == 1
    assert passes[0].ends[0][0] != passes[0].ends[1][0] and np.allclose(np.abs(passes[0].line[:, 1]), 5.5)
    assert passes[0].signals == ((0, 0),) and fixed.lanes[0].stops[0].distance == pytest.approx(46.5)


@pytest.mark.skipif(not (OUT_DIR / "traffic.json").exists(), reason="sin datos generados")
def test_generated_lanes_stay_on_the_circuit_roads() -> None:
    data = json.loads((OUT_DIR / "traffic.json").read_text(encoding="utf-8"))
    route = np.array(json.loads((OUT_DIR / "circuit.json").read_text(encoding="utf-8"))["points_cm"])
    assert len(data["lanes"]) > 60 and sum(l["source"] for l in data["lanes"]) >= 6
    assert max(np.hypot(*np.diff(route[:, :2], axis=0).T)) < 700.0
    assert all(0 <= s <= 100.0 + np.hypot(*np.diff(np.array(l["points"])[:, :2], axis=0).T).sum() for l in data["lanes"] for s, *_ in l["stops"])
