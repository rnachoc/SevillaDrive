"""Tests del inventario de fidelidad."""

import json
from collections import Counter

import pytest
import shapely

from sevilla_geo import fidelity, looks

LINE = shapely.LineString([(0, 0), (2285, 0)])


def test_segments_cover_the_route_without_mixing_stretches() -> None:
    parts = fidelity.segments(2285.0)

    assert parts[0].start == 0 and parts[-1].end == 2285
    assert all(a.end == pytest.approx(b.start) for a, b in zip(parts, parts[1:]))
    assert all(fidelity.stretch_at(p.start + 1) == p.stretch == fidelity.stretch_at(p.end - 1) for p in parts)


def test_grades_depend_on_the_evidence() -> None:
    homes, owners = [shapely.box(0, 5, 10, 15), shapely.box(20, 5, 30, 15)], ["1111111A", "2222222B"]
    pieces = {"Balcon|Blanco|Verde": [[500, -500, 0, 0, 1], [2500, -500, 0, 0, 1]], "TiendaMadera|Blanco": [[500, -500, 0, 0, 1]], "Rotulo12": [[500, -500, 0, 0, 1]], "Antena": [[0, 0, 0, 0, 1]]}

    found = fidelity.facade_items(pieces, homes, owners, {"1111111"})

    assert [(i.group, i.grade) for i in found] == [("Balcones", "A"), ("Balcones", "C"), ("Comercios", "C"), ("Rótulos", "C")]


def test_furniture_is_documented_only_where_a_photo_shows_it() -> None:
    found = fidelity.urban_items({"Farola": [[30000, 0, 0, 0, 1], [150000, 0, 0, 0, 1]]}, LINE)

    assert [i.grade for i in found] == ["A", "B"]


def test_shares_come_from_counts() -> None:
    assert fidelity.shares(Counter(A=1, B=1, C=2)) == "25 % | 25 % | 50 % | 4"
    assert fidelity.mean_share([{"Edificios": Counter(A=1), "Ventanas": Counter(C=99)}]) == "50 % | 0 % | 50 %"


def test_every_drawn_facade_has_a_reference_with_licence() -> None:
    rows = json.loads(fidelity.REFERENCES.read_text(encoding="utf-8"))

    assert {parcel for row in rows for parcel in row["fincas"]} == set(looks.SEEN)
    assert all(row["autor"] and row["licencia"].startswith("CC") and row["url"].startswith(("https://commons.wikimedia.org/", "https://www.flickr.com/photos/")) for row in rows)
    assert {piece for row in rows for piece in row["piezas"]} >= set(fidelity.SEEN_MODELS)


def test_a_ground_floor_no_photo_shows_is_estimated() -> None:
    home = shapely.box(0, -10, 10, 0)
    found = fidelity.facade_items({"Reja|Blanco|Verde": [[500, 100, 0, 0]], "Balcon|Blanco|Verde": [[500, 100, 0, 0]]}, [home], ["4616004TG3441N"], {"4616004"})

    assert [i.grade for i in found] == ["C", "A"]
