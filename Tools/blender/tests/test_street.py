"""Comprueba las piezas de la calle y las medidas documentadas del Puente de Triana."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import build_street  # noqa: E402
from street import bridge  # noqa: E402



@pytest.mark.parametrize("name", sorted(build_street.KIT))
def test_piece_is_finite_and_uses_known_materials(name: str) -> None:
    pieces = build_street.KIT[name]()
    assert pieces
    for piece in pieces:
        assert np.isfinite(np.asarray(piece.vertices)).all()
        assert piece.material in build_street.LOOKS


def test_arch_has_the_documented_span_and_rise() -> None:
    half = bridge.SPAN_M / 2
    assert bridge.RADIUS - np.sqrt(bridge.RADIUS**2 - half**2) == pytest.approx(bridge.RISE_M)


def test_piers_leave_the_documented_clear_span() -> None:
    gaps = np.diff(bridge.PIER_AXES_M) - 2 * bridge.FACE_M
    assert gaps == pytest.approx(bridge.SPAN_M, abs=0.2)


def test_bridge_has_its_lamps_and_landmarks() -> None:
    names = [row[0] for row in bridge.places()]
    assert names.count("FarolaPuente") == 8
    assert names.count("PuenteVano") == 3
    assert {"CapillaCarmen", "FaroTriana", "MurosOrilla"} <= set(names)


def test_every_placed_piece_exists() -> None:
    assert {row[0] for row in bridge.places()} <= set(build_street.KIT)


def _box(name: str) -> tuple[np.ndarray, np.ndarray]:
    points = np.vstack([np.asarray(p.vertices, dtype=float) for p in build_street.KIT[name]()])
    return points.min(axis=0), points.max(axis=0)


def test_tower_has_the_documented_diameter_and_height() -> None:
    side = next(p for p in build_street.KIT["TorreOro"]() if p.material == "LadrilloTorre")
    points = np.asarray(side.vertices, dtype=float)
    ring = points[np.abs(points[:, 2] - 22.8) < 3.0]
    assert 2 * np.hypot(ring[:, 0], ring[:, 1]).max() == pytest.approx(15.2 / np.cos(np.pi / 12), abs=0.4)
    assert _box("TorreOro")[1][2] == pytest.approx(36.75)


def test_covers_lie_flush_with_the_ground() -> None:
    for name in ("TapaRedonda", "Arqueta", "Imbornal", "Alcorque"):
        assert _box(name)[1][2] < 0.03


def test_signs_and_signals_face_the_street() -> None:
    for name in ("Semaforo", "SenalPaso", "SenalAparcar", "SenalVelocidad"):
        face = np.vstack([np.asarray(p.vertices, dtype=float) for p in build_street.KIT[name]() if p.material.startswith(("Senal", "Luz"))])
        assert face[:, 1].mean() < 0
        assert face[:, 2].max() > 2.2


def test_lights_sit_inside_their_lamp() -> None:
    lights = build_street.lamps.LIGHTS | build_street.amenities.LIGHTS
    for name, spots in lights.items():
        if name not in build_street.KIT:
            continue
        low, high = _box(name)
        for spot in spots:
            assert (np.array(spot) >= low - 0.1).all() and (np.array(spot) <= high + 0.1).all()


def test_lawn_is_mown_and_bank_grows_tall() -> None:
    assert _box("Cesped")[1][2] < 0.12 < 0.3 < _box("Matojo")[1][2]


def test_the_shutter_is_a_closed_solid() -> None:
    slats = next(p for p in build_street.KIT["TiendaCerrada"]() if p.name == "Lamas")
    edges = [frozenset(pair) for face in slats.faces for pair in zip(face, (*face[1:], face[0]))]
    assert all(edges.count(edge) == 2 for edge in set(edges))
