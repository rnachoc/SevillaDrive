"""Tests del pipeline con datos inventados: no necesitan las descargas."""

import struct
from pathlib import Path
from typing import Any

import numpy as np
import pytest
import shapely
from pyproj import Transformer
from shapely.geometry import LineString

from sevilla_geo import catastro, ground, mesh, osm, terrain
from sevilla_geo.config import AREA, ORIGIN

TO_WGS84 = Transformer.from_crs(25830, 4326, always_xy=True)


def make_document(ways: list[tuple[int, dict[str, str], list[tuple[float, float]]]]) -> dict[str, Any]:
    """Documento de Overpass con las calles en coordenadas locales. Los puntos repetidos comparten nodo."""
    ids: dict[tuple[float, float], int] = {}
    elements: list[dict[str, Any]] = []
    for way_id, tags, points in ways:
        nodes = [ids.setdefault(p, len(ids) + 1) for p in points]
        elements.append({"type": "way", "id": way_id, "nodes": nodes, "tags": tags})
    for (x, y), node_id in ids.items():
        lon, lat = TO_WGS84.transform(x + ORIGIN[0], y + ORIGIN[1])
        elements.append({"type": "node", "id": node_id, "lon": lon, "lat": lat})
    return {"elements": elements}


def square(x0: float, y0: float, x1: float, y1: float) -> list[tuple[float, float]]:
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]


@pytest.fixture
def river_scene() -> osm.OsmData:
    """Una calle cruza un río por un puente: tierra, agua entre x=-20 y x=20, tierra."""
    street = {"highway": "residential"}
    return osm.parse(
        make_document(
            [
                (1, street, [(-100.0, 0.0), (-30.0, 0.0)]),
                (2, {**street, "bridge": "yes"}, [(-30.0, 0.0), (30.0, 0.0)]),
                (3, street, [(30.0, 0.0), (100.0, 0.0)]),
                (4, {"natural": "water"}, square(-20.0, -200.0, 20.0, 200.0)),
                (5, {"man_made": "bridge", "name": "Puente"}, square(-30.0, -6.0, 30.0, 6.0)),
            ]
        )
    )


@pytest.fixture
def river_dtm() -> terrain.Grid:
    xs = np.arange(-150.0, 151.0, 5.0)
    bank = np.where(np.abs(xs) < 22.0, 1.0, np.where(xs < 0, 10.0, 8.0))
    return terrain.Grid(-150.0, -150.0, 5.0, np.tile(bank, (len(xs), 1)))


def build_scene(data: osm.OsmData, dtm: terrain.Grid) -> tuple[ground.Regions, ground.SurfaceHeights, Any]:
    area = shapely.box(-90.0, -60.0, 90.0, 60.0)
    river, roads, bridges = osm.water(data, 100.0), osm.roads(data), osm.bridges(data)
    return ground.partition(area, roads, bridges, river), ground.surface_heights(dtm, roads, bridges, river), area


def test_parse_converts_to_local_metres() -> None:
    data = osm.parse(make_document([(1, {"highway": "primary"}, [(12.0, -34.0), (56.0, 78.0)])]))
    assert osm.roads(data)[0].line.coords[0] == pytest.approx((12.0, -34.0), abs=1e-3)


@pytest.mark.parametrize(
    ("tags", "expected"),
    [
        ({"highway": "residential", "width": "7.5"}, 7.5),
        ({"highway": "residential", "width": "1"}, osm.MIN_WIDTH_M),
        ({"highway": "residential", "width": "ancha"}, 5.5),
        ({"highway": "residential", "lanes": "1"}, 5.5),
        ({"highway": "primary", "lanes": "6"}, 6 * osm.LANE_WIDTH_M),
        ({"highway": "primary"}, 10.0),
    ],
)
def test_road_width(tags: dict[str, str], expected: float) -> None:
    assert osm.road_width(tags) == pytest.approx(expected)


def test_footways_are_not_roads() -> None:
    data = osm.parse(make_document([(1, {"highway": "footway"}, [(0.0, 0.0), (9.0, 0.0)])]))
    assert osm.roads(data) == []


def test_shortest_path_ignores_one_way() -> None:
    one_way = {"highway": "residential", "oneway": "yes"}
    data = osm.parse(
        make_document([(1, one_way, [(0.0, 0.0), (50.0, 0.0), (100.0, 0.0)]), (2, one_way, [(50.0, 0.0), (50.0, 90.0)])])
    )
    path = osm.shortest_path(data, [(100.0, 0.0), (50.0, 90.0)])
    assert np.allclose(path, [(100.0, 0.0), (50.0, 0.0), (50.0, 90.0)], atol=1e-3)


def test_shortest_path_fails_without_connection() -> None:
    street = {"highway": "residential"}
    data = osm.parse(make_document([(1, street, [(0.0, 0.0), (9.0, 0.0)]), (2, street, [(0.0, 50.0), (9.0, 50.0)])]))
    with pytest.raises(ValueError, match="No hay calle"):
        osm.shortest_path(data, [(0.0, 0.0), (9.0, 50.0)])


def test_parse_asc_skips_multipart_header_and_puts_south_first() -> None:
    text = f"--wcs\nContent-ID: x\n\nncols 2\nnrows 2\nxllcorner {ORIGIN[0]}\nyllcorner {ORIGIN[1]}\ncellsize 5\n3 4\n1 2\n--wcs--"
    grid = terrain.parse_asc(text)
    assert (grid.x0, grid.y0) == (2.5, 2.5)
    assert grid.values.tolist() == [[1.0, 2.0], [3.0, 4.0]]
    assert grid.sample(np.array([5.0]), np.array([5.0]))[0] == pytest.approx(2.5)


def test_parse_asc_rejects_missing_data() -> None:
    text = "ncols 2\nnrows 1\nxllcorner 0\nyllcorner 0\ncellsize 5\nNODATA_value -999\n1 -999"
    with pytest.raises(ValueError, match="sin datos"):
        terrain.parse_asc(text)


def test_regions_cover_the_area_without_overlap(river_scene: osm.OsmData, river_dtm: terrain.Grid) -> None:
    regions, _, area = build_scene(river_scene, river_dtm)
    dry = [regions.road, regions.land, regions.deck_road, regions.deck_side]
    assert shapely.union_all([*dry, regions.water]).area == pytest.approx(area.area, rel=1e-6)
    assert sum(r.area for r in dry) == pytest.approx(shapely.union_all(dry).area, rel=1e-6)


def test_surface_has_no_holes_and_bridge_joins_the_street(river_scene: osm.OsmData, river_dtm: terrain.Grid) -> None:
    regions, heights, area = build_scene(river_scene, river_dtm)
    names = ("Calle", "Suelo", "PuenteCalle", "PuenteAcera")
    parts = ground.ground_parts(regions, heights, 1.0, area)
    surface = np.concatenate([p.triangles for p in parts if p.name.split("_")[1] in names])
    edges = mesh.boundary_edges(surface)
    deck = shapely.union_all([regions.deck_road, regions.deck_side])
    outline = shapely.union_all([area.boundary, regions.water.boundary, deck.boundary])
    middle = shapely.points(edges.mean(axis=1)[:, :2])
    assert shapely.distance(middle, outline).max() < 0.05
    ends = shapely.union_all([ground.deck_ends(b) for b in heights.bridges])
    assert ends.length == pytest.approx(24.0, abs=0.01)
    assert not np.any(shapely.distance(middle, ends) < 0.02)


def test_only_tiny_islands_are_paved() -> None:
    paved = shapely.box(0, 0, 100, 100).difference(shapely.union_all([shapely.box(10, 10, 12, 12), shapely.box(40, 40, 60, 60)]))
    assert ground.fill_islands(paved).area == pytest.approx(100.0**2 - 20.0**2)


def test_deck_goes_straight_over_the_river(river_scene: osm.OsmData, river_dtm: terrain.Grid) -> None:
    _, heights, _ = build_scene(river_scene, river_dtm)
    z = heights.on_deck(np.array([-15.0, 0.0, 15.0]), np.zeros(3))
    assert np.all((z > 8.0) & (z < 10.0))
    assert z[0] > z[1] > z[2]


def test_street_beside_a_drop_stays_level() -> None:
    xs = np.arange(-60.0, 61.0, 5.0)
    dtm = terrain.Grid(-60.0, -60.0, 5.0, np.tile(np.where(xs < 6.0, 10.0, 4.0), (len(xs), 1)))
    axis = LineString([(0.0, -60.0), (0.0, 60.0)])
    water = shapely.box(40.0, -60.0, 60.0, 60.0)
    heights = terrain.ground_heights(dtm, water, [axis], axis.buffer(4.0))
    z = heights.sample(np.array([-3.5, 0.0, 3.5]), np.zeros(3))
    assert np.ptp(z) < 0.05


def test_short_pit_in_the_terrain_does_not_reach_the_street() -> None:
    values = np.full((61, 61), 10.0)
    values[29:32, 29:32] = 7.0
    dtm = terrain.Grid(-150.0, -150.0, 5.0, values)
    axis = LineString([(0.0, -140.0), (0.0, 140.0)])
    heights = terrain.ground_heights(dtm, shapely.box(100.0, -150.0, 150.0, 150.0), [axis], axis.buffer(4.0))
    ys = np.arange(-60.0, 61.0)
    assert np.ptp(heights.sample(np.zeros_like(ys), ys)) < 0.05


def test_street_keeps_a_real_slope() -> None:
    ys = np.arange(-150.0, 151.0, 5.0)
    dtm = terrain.Grid(-150.0, -150.0, 5.0, np.tile((10.0 + 0.05 * ys)[:, None], (1, len(ys))))
    axis = LineString([(0.0, -140.0), (0.0, 140.0)])
    heights = terrain.ground_heights(dtm, shapely.box(100.0, -150.0, 150.0, 150.0), [axis], axis.buffer(4.0))
    z = heights.sample(np.zeros(2), np.array([-60.0, 60.0]))
    assert z[1] - z[0] == pytest.approx(6.0, abs=0.1)


def test_extrude_is_closed_except_for_the_base() -> None:
    footprint = shapely.box(0, 0, 10, 10).difference(shapely.box(4, 4, 6, 6))
    triangles = mesh.extrude(footprint, 0.0, 5.0)
    assert np.allclose(mesh.boundary_edges(triangles)[..., 2], 0.0)
    a, b, c = triangles[:, 0], triangles[:, 1], triangles[:, 2]
    volume = np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6
    assert volume == pytest.approx(96.0 * 5.0)


def gml_part(x: float, y: float, floors: int, srs: str = "25830") -> bytes:
    ring = " ".join(f"{x + dx} {y + dy}" for dx, dy in square(0, 0, 10, 10))
    return (
        f'<gml:Surface srsName="urn:ogc:def:crs:EPSG::{srs}"><gml:exterior><gml:LinearRing>'
        f'<gml:posList srsDimension="2" count="5"> {ring}</gml:posList></gml:LinearRing></gml:exterior></gml:Surface>'
        f"<bu-ext2d:numberOfFloorsAboveGround>{floors}</bu-ext2d:numberOfFloorsAboveGround>"
    ).encode()


def test_catastro_keeps_only_buildings_in_the_area() -> None:
    inside = catastro.parse_feature(gml_part(*ORIGIN, 3), AREA)
    assert inside is not None
    assert (inside.floors, inside.footprint.area) == (3, pytest.approx(100.0))
    assert catastro.parse_feature(gml_part(ORIGIN[0] + 9000, ORIGIN[1], 3), AREA) is None
    assert catastro.parse_feature(gml_part(*ORIGIN, 0), AREA) is None


def test_catastro_rejects_another_reference_system() -> None:
    with pytest.raises(ValueError, match="Sistema de coordenadas"):
        catastro.parse_feature(gml_part(*ORIGIN, 3, srs="25829"), AREA)


def test_features_survive_chunk_borders() -> None:
    text = b"uno</gml:featureMember>dos</gml:featureMember>resto"
    assert list(catastro.features([text[:9], text[9:30], text[30:]])) == [b"uno", b"dos"]


def test_written_file_is_repeatable_and_flips_the_y_axis(tmp_path: Path) -> None:
    triangle = np.array([[[1.0, 2.0, 3.0], [2.0, 2.0, 3.0], [1.0, 3.0, 3.0]]])
    parts = [mesh.Part("SM_A", "Calle", triangle), mesh.Part("SM_B", "Calle", triangle[:0])]
    paths = [tmp_path / name for name in ("a.svq", "b.svq")]
    for path in paths:
        assert mesh.write_parts(path, parts) == 1
    content = paths[0].read_bytes()
    assert content == paths[1].read_bytes()
    assert content[:4] == mesh.MAGIC
    start = 8 + 4 + len("SM_A") + 4 + len("Calle")
    vertices, triangles = struct.unpack_from("<II", content, start)
    assert (vertices, triangles) == (3, 1)
    points = np.frombuffer(content, "<f4", 9, start + 8).reshape(3, 3)
    assert {tuple(p) for p in points.tolist()} == {(100.0, -200.0, 300.0), (200.0, -200.0, 300.0), (100.0, -300.0, 300.0)}
