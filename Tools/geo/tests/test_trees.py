import numpy as np
import pytest
import shapely

from sevilla_geo import trees
from sevilla_geo.terrain import Grid
from sevilla_geo.trees import Tree


def flat(xs: np.ndarray, ys: np.ndarray) -> np.ndarray:
    return np.full(len(xs), 7.0)


@pytest.mark.parametrize(("species", "expected"), [("Citrus aurantium", "Naranjo"), ("Phoenix canariensis", "Canaria"), ("Phoenix dactylifera", "Datilera"), ("Ficus elastica", "Frondoso")])
def test_each_species_uses_its_model(species: str, expected: str) -> None:
    assert trees.model(species) == expected


def test_unknown_species_takes_the_commonest_of_its_street() -> None:
    rows = [Tree(0, 0, "Citrus aurantium", 5, "Betis"), Tree(1, 0, "Citrus aurantium", 5, "Betis"), Tree(2, 0, "Bauhinia variegata", 4, "Betis"), Tree(3, 0, "", 0, "Betis")]
    assert trees.named(rows)[-1].species == "Citrus aurantium"


def test_missing_height_takes_the_median_of_the_model() -> None:
    rows = [Tree(0, 0, "Citrus aurantium", 4, ""), Tree(1, 0, "Citrus aurantium", 6, ""), Tree(2, 0, "Citrus aurantium", 0, "")]
    assert trees.heights(rows)[-1] == pytest.approx(5)


def test_palms_use_the_trunk_closest_to_their_height() -> None:
    assert trees.piece("Washingtonia", 20.0, 0) == "Washingtonia2"


def test_no_tree_stands_on_the_road() -> None:
    rows = [Tree(0, 0, "Citrus aurantium", 5, ""), Tree(10, 0, "Citrus aurantium", 5, "")]
    placed = trees.places(rows, flat, trees.blocked([shapely.box(-3, -3, 3, 3)]))
    assert [p.x for items in placed.values() for p in items] == [10]


def test_mapped_trees_already_listed_are_not_repeated() -> None:
    symbols = np.array([[0.3, 0.0, 1.0], [40.0, 0.0, 1.0]])
    assert [t.x for t in trees.unlisted(symbols, [Tree(0, 0, "Citrus aurantium", 5, "")])] == [40.0]


def test_tall_trees_take_the_lidar_height_and_small_ones_keep_theirs() -> None:
    canopy = Grid(-10.0, -10.0, 2.5, np.full((9, 9), 13.0))
    rows = [Tree(0, 0, "Platanus x hispanica", 4, ""), Tree(0, 0, "Platanus x hispanica", 18, ""), Tree(0, 0, "Citrus aurantium", 4, "")]
    assert [tree.height for tree in trees.measured(rows, canopy)] == [13.0, 18, 4]
