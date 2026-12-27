import numpy as np
import shapely

from sevilla_geo import fittings
from sevilla_geo.facades import Bay, Edge, Facade, Storeys, hole
from sevilla_geo.looks import look

EDGE = Edge(np.zeros(2), np.array([1.0, 0.0]), np.array([0.0, -1.0]), 9.0)
PLAN = Storeys((0.0, 3.6, 6.8), 10.0)
STYLE = look("prueba", 9.0, 3, False)


def columns(facade: Facade, piece: str) -> set[float]:
    return {place.x for name, items in facade.places.items() if name.split("|")[0] == piece for place in items}


def test_downpipe_avoids_the_openings() -> None:
    facade = Facade()
    near = min(0.58 if STYLE.corners else 0.16, 1.0)
    fittings.downpipe(facade, EDGE, PLAN, [shapely.box(near - 0.1, 1.0, near + 0.4, 2.0)], STYLE)
    assert columns(facade, "Bajante") == {round(9.0 - near, 3)}


def test_downpipe_is_left_out_when_both_ends_are_taken() -> None:
    facade = Facade()
    fittings.downpipe(facade, EDGE, PLAN, [shapely.box(0, 1, 1, 2), shapely.box(8, 1, 9, 2)], STYLE)
    assert not facade.places


def test_cables_stop_at_the_openings() -> None:
    facade = Facade()
    fittings.cables(facade, EDGE, PLAN, [shapely.box(4.0, 0.0, 5.0, 3.5)])
    assert all(abs(x - 4.5) > 1.4 for x in columns(facade, "Cables"))


def test_balcony_extras_only_hang_from_balconies() -> None:
    bays = [Bay("Balcon", 2.0, 3.6), Bay("Ventana", 6.0, 3.6)]
    for seed in range(20):
        facade = Facade()
        fittings.openings(facade, EDGE, bays, [hole(b) for b in bays], STYLE, True, 0.95, np.random.default_rng(seed))
        assert columns(facade, "Alicantina") <= {2.0}
        assert all(abs(x - 2.0) <= 0.35 for x in columns(facade, "Jardinera"))


def test_roof_pieces_stand_inside_the_building() -> None:
    footprint = shapely.box(0, 0, 9, 12)
    facade = Facade()
    fittings.roof(facade, EDGE, footprint, 10.0, np.random.default_rng(1))
    assert all(footprint.contains(shapely.Point(p.x, p.y)) for items in facade.places.values() for p in items)
