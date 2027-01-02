"""Comprueba los coches de tráfico: medidas que usa la simulación, ruedas y sentido de las caras."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import build_street  # noqa: E402
from street import vehicles  # noqa: E402

CARS = tuple(vehicles.sizes())


def _points(name: str) -> np.ndarray:
    return np.vstack([np.asarray(p.vertices, dtype=float) for p in build_street.KIT[name]()])


@pytest.mark.parametrize("name", CARS)
def test_body_has_the_size_the_simulation_uses(name: str) -> None:
    size = vehicles.sizes()[name]
    points = _points(name)
    low, high = points.min(axis=0) * 100, points.max(axis=0) * 100
    assert high[0] - low[0] == pytest.approx(size["length"], abs=45)
    assert high[0] == pytest.approx(size["overhang"] + size["base"] / 2, abs=25) or name == "Autobus"
    # Sin contar los retrovisores.
    assert size["width"] - 5 <= high[1] - low[1] <= size["width"] + 45
    assert low[2] > 5


@pytest.mark.parametrize("name", CARS)
def test_wheels_fit_under_the_body(name: str) -> None:
    size = vehicles.sizes()[name]
    tyre = _points(size["wheel_mesh"]) * 100
    assert tyre[:, 2].max() * size["wheel_scale"] == pytest.approx(size["wheel"], abs=0.5)
    assert np.abs(tyre[:, 0]).max() * size["wheel_scale"] == pytest.approx(size["wheel"], abs=0.5)
    assert np.abs(tyre[:, 1]).max() * 2 < size["width"] / 5


def _winding(piece) -> np.ndarray:
    points = np.asarray(piece.vertices, dtype=float)
    return np.array([np.cross(points[f[1]] - points[f[0]], points[f[2]] - points[f[0]]) for f in piece.faces])


@pytest.mark.parametrize("name", [n for n in CARS if n != "Autobus"])
def test_shell_faces_look_outwards(name: str) -> None:
    # Sin los bajos: sobre los pasos de rueda miran hacia abajo, de canto respecto al eje.
    shell = [p for p in build_street.KIT[name]() if p.name.startswith("Carroceria") and p.material != "Chasis"]
    assert shell
    outward, total = 0.0, 0.0
    for piece in shell:
        points = np.asarray(piece.vertices, dtype=float)
        face = _winding(piece)
        centers = np.array([points[list(f)].mean(axis=0) for f in piece.faces])
        # Hacia fuera: lejos de un eje que recorre el coche a media altura.
        axis = np.column_stack([np.clip(centers[:, 0], -1.4, 1.4), np.zeros(len(centers)), np.full(len(centers), 0.6)])
        area = np.linalg.norm(face, axis=1)
        outward += area[np.einsum("ij,ij->i", face, centers - axis) > 0].sum()
        total += area.sum()
        smooth = np.asarray(piece.normals, dtype=float)
        agree = np.array([face[k] @ smooth[list(f)].sum(axis=0) for k, f in enumerate(piece.faces)])
        assert area[agree > 0].sum() > 0.98 * area.sum()
    assert outward > 0.9 * total
