"""Comprueba la geometría del coche: medidas, piezas de la carrocería y ruedas."""

import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from car import body, export, layout, parts, shell, wheels  # noqa: E402

GLASSES = ("Cristal", "Parabrisas", "Optica", "OpticaRoja")


@pytest.fixture(scope="module")
def pieces() -> dict[str, shell.Piece]:
    return layout.pieces(shell.Sheet(body.sheet()), 0.03)


@pytest.fixture(scope="module")
def surface(pieces: dict) -> np.ndarray:
    return np.vstack([vertices for name in pieces if name in layout.SEEDS for _, vertices, _, _ in shell.whole(pieces[name])])


def test_body_is_split_into_every_named_piece(pieces: dict) -> None:
    assert set(layout.SEEDS) | set(layout.COPIES) <= set(pieces)


def test_body_has_the_size_of_a_compact_saloon(surface: np.ndarray) -> None:
    length, width, _ = np.ptp(surface, axis=0)
    assert length == pytest.approx(4.755, abs=0.04)
    assert width == pytest.approx(1.839, abs=0.03)
    assert surface[:, 2].max() == pytest.approx(1.436, abs=0.02)


def test_body_is_symmetric(surface: np.ndarray) -> None:
    left = {tuple(v) for v in np.round(surface, 4) + 0.0}
    right = {tuple(v) for v in np.round(surface * [1, -1, 1], 4) + 0.0}
    assert len(left ^ right) < len(left) * 0.01


def test_piece_normals_have_unit_length(pieces: dict) -> None:
    for name in pieces:
        for _, _, _, normals in shell.whole(pieces[name]):
            assert np.allclose(np.linalg.norm(normals, axis=1), 1, atol=1e-3), name


def test_honeycomb_has_open_cells() -> None:
    outline = [(-0.05, -0.05), (0.05, -0.05), (0.05, 0.05), (-0.05, 0.05)]
    vertices, faces = parts.honeycomb(outline, lambda y, z: np.zeros_like(y), 0.010, 0.001)
    corners = vertices[:, 1:][np.array(faces)]
    x, y = corners[..., 0], corners[..., 1]
    area = 0.5 * np.abs((x * np.roll(y, -1, axis=1) - y * np.roll(x, -1, axis=1)).sum(axis=1)).sum()
    assert 0.2 < area / 0.010 < 0.6


def test_tyre_matches_the_wheel_radius_and_fits_the_arch() -> None:
    vertices, _ = wheels.tyre()
    radius = np.hypot(vertices[:, 0], vertices[:, 2]).max()
    assert radius == pytest.approx(body.WHEEL_RADIUS, abs=2e-4)
    assert radius < body.ARCH_RADIUS


def test_wheel_turns_on_its_axle() -> None:
    for name, _, make in export.WHEEL_PIECES:
        vertices, _ = make()
        assert np.allclose(vertices[:, [0, 2]].mean(axis=0), 0, atol=2e-3), name


def test_rim_faces_positive_y() -> None:
    assert wheels.lip()[0][:, 1].min() > 0
    assert wheels.bolts()[0][:, 1].min() > 0


def test_rim_does_not_cross_the_tyre() -> None:
    rim, _ = wheels.rim()
    assert np.hypot(rim[:, 0], rim[:, 2]).max() <= min(r for _, r in wheels.SIDEWALL) + 0.006


def test_caliper_clears_the_rim() -> None:
    vertices, _ = wheels.caliper(0.0)
    assert np.hypot(vertices[:, 0], vertices[:, 2]).max() < min(r for _, r in wheels.BARREL)


def test_disc_is_drilled_through() -> None:
    _, faces = wheels.disc()
    edges = Counter(frozenset(pair) for face in faces for pair in zip(face, face[1:] + face[:1]))
    assert max(edges.values()) == 2


@pytest.mark.parametrize(("name", "material", "expected"), [
    ("PuertaDelantera_L", "Pintura", "DoorFL"), ("Espejo_R", "Espejo", "DoorFR"), ("ForroPuertaTrasera_R", "Interior", "DoorBR"),
    ("Matricula", "Matricula", "Boot"), ("MatriculaDelantera", "Matricula", "Body"), ("Capo", "Pintura", "Bonnet"),
    ("VentanaTrasera_L", "Cristal", "Glass"), ("Piloto_L", "OpticaRoja", "Glass"), ("AsientoTrasero", "Cuero", "Interior"),
    ("BrazoLimpia_0", "Negro", "Body"), ("Emblema_X", "Cromo", "LocalBody"),
])
def test_each_piece_goes_to_its_mesh(name: str, material: str, expected: str) -> None:
    assert export.panel(name, material, GLASSES) == expected
