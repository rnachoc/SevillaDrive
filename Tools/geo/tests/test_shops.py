import ast
from pathlib import Path

import numpy as np
import shapely

from sevilla_geo.betis import Place
from sevilla_geo.facades import Edge
from sevilla_geo.shops import INTERIORS, ROOM_FAR_M, ROOM_HALF_M, ROOM_NEAR_M, Shop, assign, fits, room, widest

BLENDER = Path(__file__).parents[2] / "blender"
KIT = BLENDER / "build_street.py"
ROOMS = BLENDER / "street" / "shops.py"
WALL = Edge(np.array([0.0, 0.0]), np.array([1.0, 0.0]), np.array([0.0, -1.0]), 10.0)


def signs() -> tuple[str, ...]:
    tree = ast.parse(KIT.read_text(encoding="utf-8"))
    return next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "SIGNS")


def test_every_sign_has_its_goods() -> None:
    assert len(signs()) == len(set(signs())) == len(INTERIORS)


def shops(count: int, space: str) -> list[Shop]:
    return [Shop("Blanco|Verde", Place(3.0 * k, 0.0, 0.0, -90.0), Place(3.0 * k, 0.0, 2.7, -90.0), space=space) for k in range(count)]


def test_neighbouring_shops_have_different_signs() -> None:
    boards: dict[str, list[float]] = {}
    for name, place in assign(shops(40, "")):
        if name.startswith("Rotulo"):
            boards.setdefault(name, []).append(place.x)

    assert len(boards) == len(INTERIORS)
    assert all(np.ptp(rows) >= 3.0 * 20 for rows in boards.values() if len(rows) > 1)


def test_every_shop_has_one_front_and_glass_only_with_a_room_behind() -> None:
    deep, shallow = [name for name, _ in assign(shops(300, "Interior"))], [name for name, _ in assign(shops(300, ""))]
    rooms = sum(name.startswith("Interior") for name in deep)

    assert sum(name.startswith("Tienda") for name in deep) == sum(name.startswith("TiendaCerrada") for name in shallow) == 300
    assert rooms == deep.count("Luna") == 300 - sum(name.startswith("TiendaCerrada") for name in deep)
    assert 260 < rooms < 300
    assert not [name for name in shallow if name.startswith(("Interior", "Luna"))]


def test_room_stays_inside_the_building_and_apart_from_the_next_one() -> None:
    house, shallow = shapely.box(0, 0, 10, 8), shapely.box(0, 0, 10, 2)
    first, second = room(WALL, 3.0, 2.47), room(WALL, 4.0, 2.47)

    assert fits(first, house, [])
    assert not fits(first, shallow, [])
    assert not fits(room(WALL, 0.5, 2.47), house, [])
    assert not fits(second, house, [first])
    assert fits(room(WALL, 6.0, 2.47), house, [first])


def test_shallow_buildings_get_the_window_without_a_back_room() -> None:
    assert [widest(WALL, 3.0, shapely.box(0, 0, 10, depth), [])[0] for depth in (8, 2, 1)] == ["Interior", "Vitrina", ""]


def test_blender_models_every_interior_within_the_reserved_room() -> None:
    source = ROOMS.read_text(encoding="utf-8")
    tree = ast.parse(source)
    sizes = {name.id: value for n in tree.body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Tuple) and n.targets[0].elts[0].id in ("HALF_M", "BACK_M") for name, value in zip(n.targets[0].elts, ast.literal_eval(n.value))}

    assert not [kind for kind in INTERIORS if f'"{kind}": Shop(' not in source]
    assert sizes["HALF_M"] <= ROOM_HALF_M and sizes["FRONT_M"] >= ROOM_NEAR_M
    assert sizes["BACK_M"] <= ROOM_FAR_M["Interior"] and sizes["SHALLOW_M"] <= ROOM_FAR_M["Vitrina"]
