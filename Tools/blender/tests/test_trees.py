"""Comprueba el tamaño y la forma de los árboles."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from street import leaves, palms, trees  # noqa: E402

ALL = {**trees.PIECES, **palms.PIECES}


@pytest.fixture(scope="module")
def built() -> dict[str, list[leaves.Mesh]]:
    return {name: ALL[name]() for name in ("Naranjo1", "Naranjo2", "Platano0", "Datilera1")}


def test_mesh_data_matches_its_vertices(built: dict[str, list[leaves.Mesh]]) -> None:
    for meshes in built.values():
        for mesh in meshes:
            count = len(mesh.vertices)
            assert len(mesh.normals) == len(mesh.uv) == len(mesh.extra) == count
            assert max(max(face) for face in mesh.faces) < count


def test_tree_has_its_height_and_stands_on_the_ground(built: dict[str, list[leaves.Mesh]]) -> None:
    points = np.vstack([mesh.vertices for mesh in built["Naranjo1"]])
    assert points[:, 2].max() == pytest.approx(trees.SPECIES["Naranjo"].height, rel=0.15)
    assert -0.6 < points[:, 2].min() <= 0.02


def test_crown_is_not_a_sphere(built: dict[str, list[leaves.Mesh]]) -> None:
    crown = built["Naranjo1"][1].vertices
    crown = (crown - crown.mean(axis=0)) / crown.std(axis=0)
    reach = np.linalg.norm(crown, axis=1)
    sector = np.floor(np.arctan2(crown[:, 1], crown[:, 0]) / (np.pi / 6)) * 10 + np.floor(crown[:, 2] / reach * 3)
    edge = [np.percentile(reach[sector == s], 90) for s in np.unique(sector) if (sector == s).sum() > 200]
    assert np.std(edge) / np.mean(edge) > 0.05


def test_variants_have_different_shapes(built: dict[str, list[leaves.Mesh]]) -> None:
    first, second = (built[name][0].vertices for name in ("Naranjo1", "Naranjo2"))
    assert first.shape != second.shape


def test_wind_moves_leaves_more_than_the_trunk(built: dict[str, list[leaves.Mesh]]) -> None:
    trunk, crown = built["Platano0"][:2]
    low = trunk.vertices[:, 2] < 1.0
    assert trunk.extra[low, 1].max() < crown.extra[:, 1].mean()
