"""Tests de Betis, el Puente de Triana, las alturas LiDAR y las fachadas. No necesitan las descargas."""

from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import shapely
from PIL import Image, TiffImagePlugin

from sevilla_geo import betis, catastro, facades, looks, marks, municipal, osm, terrain
from sevilla_geo.config import ORIGIN

FLAT = terrain.Grid(-1000.0, -1000.0, 50.0, np.full((41, 41), 7.0))
PIECES = Path(__file__).resolve().parents[2] / "blender" / "build_street.py"


def house(x0: float, y0: float, x1: float, y1: float, floors: int = 3, parcel: str = "0000000") -> catastro.Building:
    return catastro.Building(shapely.box(x0, y0, x1, y1), floors, parcel)


def surface(height: float) -> terrain.Grid:
    return terrain.Grid(-50.0, -50.0, 2.5, np.full((41, 41), height))


def test_street_coordinates_go_both_ways() -> None:
    s, offset = np.array([80.0, 400.0, 700.0]), np.array([-5.0, 2.0, 12.0])
    points = betis.at(s, offset)
    found_s, found_offset = betis.locate(points[:, 0], points[:, 1])
    assert np.allclose(found_s, s, atol=0.2)
    assert np.allclose(found_offset, offset, atol=0.05)


def test_street_height_comes_from_the_municipal_levels() -> None:
    street = betis.Street(FLAT)
    points = betis.at(np.array([200.0, 520.0]), np.zeros(2))
    z = street.adjust(points[:, 0], points[:, 1], np.full(2, 7.0))
    assert z == pytest.approx([7.16, 7.52], abs=0.02)


def test_street_level_stays_on_its_side_of_the_river() -> None:
    street = betis.Street(FLAT)
    stops = np.array([300.0, 520.0, 700.0])
    points = betis.at(stops, np.full(3, 130.0))
    z = street.adjust(points[:, 0], points[:, 1], np.full(3, 11.0))
    assert z == pytest.approx([11.0, 11.0, 11.0])


def test_roadway_and_footways_do_not_overlap() -> None:
    assert betis.road().intersection(betis.footways()).area < 0.5


def test_bridge_deck_has_the_measured_plan() -> None:
    bridge = marks.measured(osm.Bridge("Puente de Isabel II", shapely.box(0, 0, 1, 1), shapely.LineString([(0, 0), (1, 1)])))
    corners = shapely.get_coordinates(bridge.deck.minimum_rotated_rectangle)
    assert np.linalg.norm(np.diff(corners, axis=0), axis=1).min() == pytest.approx(2 * marks.HALF_WIDTH_M, abs=0.05)


def test_quays_leave_no_gap_with_the_street() -> None:
    land = shapely.Point(marks.AXIS[0]).buffer(120.0)
    rest, quays = marks.carve_quays(land)
    assert len(quays) == 2
    assert rest.area + sum(q.region.area for q in quays) == pytest.approx(land.area, rel=1e-6)
    assert not any(rest.intersection(q.region).area > 1e-3 for q in quays)


def test_height_uses_lidar_when_it_agrees_with_the_floors() -> None:
    heights = catastro.Heights(FLAT, surface(12.0))
    assert heights.top(house(0, 0, 12, 12)) == pytest.approx(19.0)


@pytest.mark.parametrize(("lidar", "size"), [(30.0, 12.0), (0.0, 12.0), (12.0, 3.0)])
def test_height_falls_back_to_the_floors(lidar: float, size: float) -> None:
    building = house(0, 0, size, size)
    heights = catastro.Heights(FLAT, surface(lidar))
    assert heights.measured(building) is None
    assert heights.top(building) == pytest.approx(7.0 + catastro.expected_height(3))


def test_lidar_file_is_placed_on_the_map(tmp_path: Path) -> None:
    tags = TiffImagePlugin.ImageFileDirectory_v2()
    tags[33550], tags[33922] = (2.5, 2.5, 0.0), (0.0, 0.0, 0.0, ORIGIN[0], ORIGIN[1] + 5.0, 0.0)
    tags.tagtype[33550] = tags.tagtype[33922] = 12
    path = tmp_path / "mds.tif"
    Image.fromarray(np.array([[1, 2], [3, 4]], dtype=np.int32)).save(path, tiffinfo=tags)
    grid = catastro.load_surface(path)
    assert (grid.x0, grid.y0) == (1.25, 1.25)
    assert grid.values.tolist() == [[3.0, 4.0], [1.0, 2.0]]


def test_storeys_fill_the_measured_height() -> None:
    plan = facades.storeys(7.0, 19.0, 3)
    heights = np.diff([*plan.levels, plan.top])
    assert plan.levels[0] == 7.0
    assert heights.sum() == pytest.approx(12.0)
    assert heights[0] > heights[1] == pytest.approx(heights[2])


def test_storeys_are_never_too_low_to_walk_in() -> None:
    plan = facades.storeys(0.0, 6.5, 5)
    assert min(np.diff([*plan.levels, plan.top])) >= 2.8


def test_avenue_blocks_repeat_the_same_storey() -> None:
    style = looks.look("0000000XX", 24.0, 8, True)
    assert len(style.floors) == 7 and len(set(style.floors)) == 1
    assert "P" in style.ground


def test_each_parcel_faces_its_own_street() -> None:
    lot = catastro.Building(shapely.box(20, 215, 30, 225), 5, "0000000XX")
    face = facades.front([lot], facades.Skyline([lot], catastro.Heights(FLAT)))
    assert not face.old
    assert face.width > 0


def street_front(length: float = 12.0) -> tuple[catastro.Building, facades.Front]:
    """Casa girada con un lado a cuatro metros del eje de la calle."""
    low, high = betis.at(np.array([520.0, 520.0 + length]), np.array([-4.0, -4.0]))
    back = low - high
    normal = np.array([back[1], -back[0]]) / np.linalg.norm(back)
    away = normal if np.linalg.norm(low + normal - betis.at(np.array([520.0]), np.array([0.0]))[0]) > 4.0 else -normal
    building = catastro.Building(shapely.Polygon([low, high, high + away * 10, low + away * 10]), 3, "4419008")
    return building, facades.front([building], facades.Skyline([building], catastro.Heights(FLAT)))


def test_seen_facade_keeps_its_bays_in_order() -> None:
    building, face = street_front()
    assert face.width == pytest.approx(12.0, abs=0.3)
    style = looks.SEEN["4419008"]._replace(ground="PTR")
    edge = next(e for e in facades.edges(facades.outline(building)) if facades._key(e) in face.offsets)
    bays = [b for b in facades.front_bays(edge, face, style, facades.storeys(7.0, 16.0, 3)) if b.base == 7.0]
    along = [betis.locate(*edge.at(b.u)[:, None])[0][0] for b in bays]
    assert [b.kind for b in sorted(bays, key=lambda b: along[bays.index(b)])] == ["Portal", "Tienda", "Reja"]


def corner_lot() -> tuple[catastro.Building, catastro.Building]:
    """Casa de esquina de Betis y su vecina, pegada por el costado sur."""
    s = np.array([520.0, 532.0])
    low, high = betis.at(s, np.array([-4.0, -4.0]))
    away = betis.at(s[:1], np.array([-14.0]))[0] - low
    beside = low - high
    lot = catastro.Building(shapely.Polygon([low, high, high + away, low + away]), 3, "4419008")
    return lot, catastro.Building(shapely.Polygon([low + beside, low, low + away, low + beside + away]), 3, "4419009")


def test_party_walls_never_get_a_street_facade() -> None:
    lot, neighbour = corner_lot()
    face = facades.front([lot], facades.Skyline([lot, neighbour], catastro.Heights(FLAT)))
    dressed = {*face.offsets, *face.wings}
    shared = [e for e in facades.edges(facades.outline(lot)) if neighbour.footprint.distance(shapely.Point(e.at(e.length / 2))) < 0.1]
    assert shared and not any(facades._key(e) in dressed for e in shared)


def test_side_street_repeats_the_facade_without_a_second_door() -> None:
    lot, neighbour = corner_lot()
    face = facades.front([lot], facades.Skyline([lot, neighbour], catastro.Heights(FLAT)))
    wing = next(e for e in facades.edges(facades.outline(lot)) if facades._key(e) in face.wings)
    bays = facades.wing_bays(wing, face, looks.SEEN["4419008"], facades.storeys(7.0, 16.0, 2))
    assert {b.kind for b in bays if b.base == 7.0} == {"Tienda"}
    assert {b.kind for b in bays if b.base > 7.0} == {"Balcon"}


def test_wall_loses_exactly_the_area_of_its_openings() -> None:
    edge = facades.edges(shapely.box(0, 0, 10, 8))[0]
    holes = [facades.hole(facades.Bay(kind, u, 0.0)) for kind, u in (("Balcon", 2.0), ("ArcoVentana", 5.0))]
    triangles = facades.flat_wall(edge, 0.0, 4.0, holes)
    area = np.linalg.norm(np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]), axis=1).sum() / 2
    assert area == pytest.approx(edge.length * 4.0 - sum(h.area for h in holes), rel=1e-6)


def test_openings_against_a_neighbour_are_closed() -> None:
    buildings = [house(0, 0, 10, 10), house(10.5, 0, 20, 10)]
    skyline = facades.Skyline(buildings, catastro.Heights(FLAT))
    for edge in facades.edges(buildings[0].footprint):
        open_bays = facades.open_bays(edge, [facades.Bay("Ventana", edge.length / 2, 7.0)], skyline)
        assert bool(open_bays) == (edge.outward[0] < 0.5)


def test_every_look_uses_known_pieces_and_estimates_are_stable() -> None:
    styles = [*looks.SEEN.values(), *(looks.estimated(str(n), 9.0, 3, True) for n in range(50))]
    letters = {letter for style in styles for row in (style.ground, *style.floors) for letter in row} - {"."}
    assert {looks.KINDS[letter] for letter in letters} <= set(facades.OPENINGS)
    assert looks.estimated("4517101", 9.0, 3, True) == looks.estimated("4517101", 9.0, 3, True)


def test_pieces_placed_on_facades_exist_in_blender() -> None:
    source = "".join(path.read_text(encoding="utf-8") for path in (PIECES, *(PIECES.parent / "street").glob("*.py")))
    assert not [name for name in {*facades.OPENINGS, *facades.LONG_REACH_M, *(f"{piece}Lado" for piece in facades.LONG_REACH_M), *facades.CROWN_Z, "ToldoTerraza", "Balaustrada", "PuertaPrincipe", "CruzFarmacia", "Luna", "TiendaMadera", "TiendaMetal", "TiendaTaberna", "TiendaCerrada", "Corrido", "CorridoLado", "Alero", "BarandaAzotea", "Remate", "FarolMural", "Maceta", "Toldo"} if f'"{name}":' not in source]


def test_symbols_merge_only_what_is_closer_than_their_size(monkeypatch: pytest.MonkeyPatch) -> None:
    points = [(0.0, 0.0), (0.3, 0.0), (5.0, 0.0)]
    monkeypatch.setattr(municipal, "shapes", lambda path, codes: iter([municipal.Shape("A", np.array([p]), 0.0) for p in points]))
    found = municipal.symbols([Path("x.shp")], {"A": 1.0})
    assert len(found["A"]) == 2


def test_walls_between_volumes_of_a_parcel_are_known_to_be_covered() -> None:
    items = [house(0, 0, 10, 10, 3, "A"), house(10, 0, 20, 10, 2, "A"), house(20, 0, 30, 10, 5, "B")]
    skyline = facades.Skyline(items, SimpleNamespace(top=lambda b: 3.0 * b.floors))
    side = lambda item, x: next(e for e in facades.edges(item.footprint) if e.outward[0] == pytest.approx(1) and e.start[0] == pytest.approx(x))

    wide = facades.Skyline([house(0, 0, 10, 10, 3, "A"), house(10, 0, 20, 4, 2, "A")], SimpleNamespace(top=lambda b: 3.0 * b.floors))

    assert [box.bounds for box in skyline.hidden(side(items[0], 10), "A", 0.0)] == [pytest.approx((0.0, -1.0, 10.0, 5.9))]
    assert skyline.hidden(side(items[1], 20), "A", 0.0) == []
    assert shapely.union_all(wide.hidden(side(items[0], 10), "A", 0.0)).area == pytest.approx(4.0 * 6.9)


def test_a_building_does_not_hide_its_own_simplified_wall() -> None:
    # El lado sale 0,18 m hacia fuera en el centro; al simplificar queda recto y dentro de su propia huella.
    bowed = catastro.Building(shapely.Polygon([(0, 0), (10, 0), (10.18, 5), (10, 10), (0, 10)]), 3, "A")
    skyline = facades.Skyline([bowed], SimpleNamespace(top=lambda b: 3.0 * b.floors))
    assert all(skyline.hidden(edge, "A", 0.0) == [] for edge in facades.edges(facades.outline(bowed)))


def test_two_shops_never_share_an_opening() -> None:
    shop = lambda u: facades.Bay("Tienda", u, 0.0)
    window = facades.Bay("Ventana", 3.0, 3.0)
    assert facades.spaced([shop(2.0), shop(3.0), window, shop(6.0)], []) == [shop(2.0), window, shop(6.0)]
    assert facades.spaced([shop(2.0), shop(6.0)], [6.2]) == [shop(2.0)]


def test_shops_of_another_volume_on_the_same_plane_are_found() -> None:
    edge = next(e for e in facades.edges(house(0, 0, 10, 10).footprint) if e.outward[1] == pytest.approx(-1))
    behind = next(e for e in facades.edges(house(0, 0, 10, 10).footprint) if e.outward[1] == pytest.approx(1))
    facade = facades.Facade()
    facade.shops.append(facades.shops.Shop("", facades.Facade.spot(edge, 4.0, 0.0), facades.Facade.spot(edge, 4.0, 3.0)))
    assert facade.stalls(edge) == [pytest.approx(4.0)]
    assert facade.stalls(behind) == []


def test_parking_bays_leave_a_lane_wide_carriageway() -> None:
    paving = shapely.union_all([shapely.Polygon(t[:, :2]) for t in betis.bay_paving(lambda xs, ys: np.zeros_like(xs))])
    assert paving.difference(betis.road().buffer(0.05)).area < 1.0
    for s in (150.0, 230.0, 300.0, 680.0):
        free = shapely.LineString(betis.at(np.array([s, s]), np.array([-8.0, 8.0]))).intersection(betis.road()).difference(paving)
        assert 2.8 < free.length < 5.5


def test_a_look_can_correct_the_number_of_storeys() -> None:
    assert looks.SEEN["4221016"].levels == len(looks.SEEN["4221016"].floors) + 1


def test_the_ground_colour_can_reach_the_first_floor() -> None:
    plan = facades.storeys(0.0, 10.0, 3)
    assert facades.paint_line(plan, 1) == pytest.approx(plan.levels[1] - 0.25)
    assert facades.paint_line(plan, 2) == pytest.approx(plan.levels[2] - 0.25)
    assert facades.paint_line(plan, 3) == plan.top
