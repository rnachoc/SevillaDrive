import ast
from pathlib import Path

import numpy as np

from sevilla_geo.betis import Place
from sevilla_geo.facades import WARES, Facade

KIT = Path(__file__).parents[2] / "blender" / "build_street.py"


def signs() -> tuple[str, ...]:
    tree = ast.parse(KIT.read_text(encoding="utf-8"))
    return next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "SIGNS")


def test_every_sign_has_its_goods() -> None:
    assert len(signs()) == len(set(signs())) == len(WARES)


def test_neighbouring_shops_have_different_signs() -> None:
    facade = Facade()
    facade.shops = [("Tienda|Blanco|Verde", Place(3.0 * k, 0.0, 0.0, 0.0), Place(3.0 * k, 0.0, 2.7, 0.0)) for k in range(40)]

    facade.name_shops()

    boards = {name: rows for name, rows in facade.places.items() if name.startswith("Rotulo")}
    assert len(boards) == len(WARES)
    assert all(np.ptp([p.x for p in rows]) >= 3.0 * 20 for rows in boards.values() if len(rows) > 1)
    assert sum(len(rows) for name, rows in facade.places.items() if name.startswith("Tienda|")) == 40
