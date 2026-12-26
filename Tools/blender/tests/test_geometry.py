"""Comprueba la geometría que no depende de Blender: carrocería y ruedas."""

import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from car import body, wheels  # noqa: E402


@pytest.fixture(scope="module")
def shell() -> tuple[np.ndarray, list[tuple[int, ...]]]:
    return body.surface()


def test_body_is_closed(shell: tuple) -> None:
    _, faces = shell
    edges = Counter(frozenset(pair) for face in faces for pair in zip(face, face[1:] + face[:1]))
    assert set(edges.values()) == {2}


def test_body_is_symmetric(shell: tuple) -> None:
    vertices, _ = shell
    left = {tuple(v) for v in np.round(vertices, 5) + 0.0}
    right = {tuple(v) for v in np.round(vertices * [1, -1, 1], 5) + 0.0}
    assert left == right


def test_body_has_the_size_of_a_compact_saloon(shell: tuple) -> None:
    length, width, _ = np.ptp(shell[0], axis=0)
    assert 4.65 <= length <= 4.80
    assert 1.80 <= width <= 1.92
    assert 1.40 <= shell[0][:, 2].max() <= 1.46


def test_tyre_matches_the_wheel_radius_and_fits_the_arch() -> None:
    vertices, _ = wheels.tyre()
    radius = np.hypot(vertices[:, 0], vertices[:, 2]).max()
    assert radius == pytest.approx(body.WHEEL_RADIUS)
    assert radius < body.ARCH_RADIUS


def test_wheel_axle_is_y_and_outer_face_looks_to_positive_y() -> None:
    hub = np.array(wheels.HUB)
    vertices, _ = wheels.rim()
    assert np.allclose(vertices[:, [0, 2]].mean(axis=0), 0, atol=2e-3)
    assert hub[-1][0] > 0 and hub[-1][1] == 0


def test_rim_does_not_cross_the_tyre() -> None:
    rim, _ = wheels.rim()
    bead = min(r for _, r in wheels.TYRE)
    assert np.hypot(rim[:, 0], rim[:, 2]).max() <= bead + 0.01
