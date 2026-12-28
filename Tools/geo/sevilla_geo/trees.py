"""Árboles y palmeras del inventario municipal: cada ejemplar en su sitio, con su especie y su altura."""

import json
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path
from typing import NamedTuple

import numpy as np
import shapely
from numpy.typing import NDArray

from .betis import Place
from .config import ORIGIN
from .terrain import Grid

TREE_PAGES = 3
TREE_FILES = tuple(f"arboles_{page}.json" for page in range(TREE_PAGES))
PALM_FILE = "palmeras.json"
# Modelo de cada especie. Las que no están usan «Frondoso», un árbol de hoja ancha sin especie concreta.
MODELS = {
    "Citrus": "Naranjo", "Tipuana": "Tipuana", "Jacaranda": "Jacaranda", "Platanus": "Platano", "Cupressus": "Cipres", "Thuja": "Cipres", "Pinus": "Pino", "Casuarina": "Pino",
    **dict.fromkeys(("Bauhinia", "Lagerstroemia", "Albizia", "Tamarix", "Olea", "Lagunaria", "Cercis", "Pittosporum", "Ligustrum", "Punica", "Prunus", "Callistemon", "Nerium", "Pyrus"), "Arbolito"),
    "Phoenix dactylifera": "Datilera", "Phoenix canariensis": "Canaria", "Phoenix": "Datilera", "Washingtonia": "Washingtonia", "Trachycarpus": "Palmito", "Chamaerops": "Palmito", "Syagrus": "Datilera", "Livistona": "Washingtonia",
}
# Alturas de las variantes de tronco: se usa la más parecida a la del ejemplar.
TALL_MODELS = {"Datilera": (8.0, 12.5, 17.0), "Washingtonia": (8.5, 13.0, 18.5), "Canaria": (7.5,), "Palmito": (3.4,)}
VARIANTS = {"Naranjo": 3, "Tipuana": 2, "Jacaranda": 2, "Platano": 2, "Frondoso": 2, "Arbolito": 2, "Cipres": 1, "Pino": 1}
# No son árboles: tocones, alcorques vacíos y arbustos sin tronco.
SKIPPED = ("Tocón", "Marra", "Cycas", "Yucca", "Dracaena", "Strelitzia", "Agave")
HEIGHT_LIMITS_M = {"Naranjo": (2.6, 7.5), "Arbolito": (2.2, 7.0), "Palmito": (1.8, 6.0)}
DEFAULT_LIMITS_M = (3.5, 24.0)
CLEARANCE_M = 0.45
# Portes pequeños: la malla de 2,5 m del LiDAR les daría la altura del árbol de al lado.
SMALL_MODELS = ("Naranjo", "Arbolito", "Palmito")
CROWN_REACH_M = 1.25
SAME_TREE_M = 2.5


class Tree(NamedTuple):
    """Ejemplar en metros locales. `height` es 0 si el inventario no la da."""

    x: float
    y: float
    species: str
    height: float
    site: str


def load(folder: Path) -> list[Tree]:
    """Lee las páginas descargadas y descarta alcorques vacíos y tocones."""
    pages = [json.loads((folder / name).read_text(encoding="utf-8")) for name in (*TREE_FILES, PALM_FILE)]
    if pages[TREE_PAGES - 1].get("exceededTransferLimit") or pages[-1].get("exceededTransferLimit"):
        raise ValueError("El inventario de árboles tiene más páginas de las descargadas")
    result = []
    for row in (feature for page in pages for feature in page["features"]):
        data, spot = row["attributes"], row["geometry"]
        species = (data["ESPECIE"] or "").strip()
        if species.startswith(SKIPPED) or (data["TIPO_MARRA"] or "").strip():
            continue
        result.append(Tree(spot["x"] - ORIGIN[0], spot["y"] - ORIGIN[1], species, float(data["ALTURA"] or 0), (data["GESTION"] or "").strip()))
    return named(result)


def named(trees: Sequence[Tree]) -> list[Tree]:
    """Los ejemplares sin especie toman la más común de su calle: es una estimación."""
    sites: dict[str, Counter[str]] = defaultdict(Counter)
    for tree in trees:
        if tree.species:
            sites[tree.site][tree.species] += 1
    return [tree if tree.species else tree._replace(species=sites[tree.site].most_common(1)[0][0]) for tree in trees if tree.species or sites[tree.site]]


def model(species: str) -> str:
    return MODELS.get(species) or MODELS.get(species.split(" ")[0]) or "Frondoso"


def measured(trees: Sequence[Tree], canopy: Grid) -> list[Tree]:
    """Sube cada árbol a la altura del LiDAR si supera la del inventario: han crecido desde que se anotaron."""
    spots = np.array([(tree.x, tree.y) for tree in trees])
    around = [canopy.sample(spots[:, 0] + dx, spots[:, 1] + dy) for dx in (-CROWN_REACH_M, 0.0, CROWN_REACH_M) for dy in (-CROWN_REACH_M, 0.0, CROWN_REACH_M)]
    tops = np.nan_to_num(np.max(around, axis=0))
    return [tree if model(tree.species) in SMALL_MODELS else tree._replace(height=max(tree.height, float(top))) for tree, top in zip(trees, tops)]


def heights(trees: Sequence[Tree]) -> list[float]:
    """Altura de cada uno; sin dato, la mediana de su especie en la zona o, si nadie la tiene, la de su modelo."""
    known: dict[str, list[float]] = defaultdict(list)
    for tree in trees:
        if tree.height > 0:
            known[tree.species].append(tree.height)
            known[model(tree.species)].append(tree.height)
    middle = {name: float(np.median(values)) for name, values in known.items()}
    result = []
    for tree in trees:
        name = model(tree.species)
        low, high = HEIGHT_LIMITS_M.get(name, DEFAULT_LIMITS_M)
        result.append(float(np.clip(tree.height or middle.get(tree.species) or middle.get(name, low), low, high)))
    return result


def piece(name: str, height: float, pick: int) -> str:
    if name in TALL_MODELS:
        return f"{name}{int(np.argmin(np.abs(np.array(TALL_MODELS[name]) - height)))}"
    return f"{name}{pick % VARIANTS[name]}"


def places(trees: Sequence[Tree], ground: Callable[[NDArray[np.float64], NDArray[np.float64]], NDArray[np.float64]], blocked: shapely.Geometry, seed: int = 5) -> dict[str, list[Place]]:
    """Sitio de cada árbol por pieza. `scale` lleva la altura en metros: la escala la pone Unreal con la malla delante."""
    random = np.random.default_rng(seed)
    spots = np.array([(tree.x, tree.y) for tree in trees])
    free = ~shapely.intersects(blocked, shapely.points(spots))
    z = ground(*spots.T)
    result: dict[str, list[Place]] = defaultdict(list)
    for tree, height, level, open_ in zip(trees, heights(trees), z.tolist(), free):
        pick, turn, change = int(random.integers(0, 60)), float(random.uniform(0, 360)), float(random.uniform(0.94, 1.06))
        if open_:
            result[piece(model(tree.species), height, pick)].append(Place(round(tree.x, 3), round(tree.y, 3), round(level, 3), round(turn, 1), round(height * change, 2)))
    return dict(result)


def unlisted(symbols: NDArray[np.float64], trees: Sequence[Tree]) -> list[Tree]:
    """Árboles de la cartografía que no están en el inventario, como los del talud del río: se conoce el sitio, no la especie."""
    listed = shapely.STRtree(shapely.points([(tree.x, tree.y) for tree in trees]))
    alone = [p for p in symbols[:, :2] if not len(listed.query(shapely.Point(p), predicate="dwithin", distance=SAME_TREE_M))]
    return [Tree(float(x), float(y), "", 0.0, "Cartografía municipal") for x, y in alone]


def blocked(roads: Iterable[shapely.Geometry]) -> shapely.Geometry:
    """Zona donde no puede haber troncos: la calzada y un margen."""
    area = shapely.union_all(list(roads)).buffer(CLEARANCE_M)
    shapely.prepare(area)
    return area
