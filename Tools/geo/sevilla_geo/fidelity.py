"""Inventario del circuito por segmentos y grado de fidelidad de cada elemento. Escribe docs/FIDELIDAD.md y docs/REFERENCIAS.md.

Se cuenta lo que hay colocado en el mapa; no se opina. Del Catastro y de OSM solo salen recuentos, cada uno por su lado.

python -m sevilla_geo.fidelity
"""

import json
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from typing import Any, NamedTuple

import numpy as np
import shapely
import shapely.ops
from numpy.typing import NDArray

from . import catastro, facades, looks, terrain, trees
from .config import GEO_DIR, OUT_DIR, RAW_DIR

DOCS = GEO_DIR.parents[1] / "docs"
REFERENCES = GEO_DIR / "referencias.json"
SEGMENT_M, REACH_M = 100.0, 48.0
# Tramos por su punto kilométrico en metros, desde la plaza de Cuba y en el sentido de la marcha.
STRETCHES = (("Plaza de Cuba", 0.0), ("Calle Betis", 100.0), ("Altozano", 765.0), ("Puente de Triana", 930.0), ("Reyes Católicos", 1130.0), ("Paseo de Colón", 1280.0), ("Puente de San Telmo", 2045.0))
# Clase del inventario de cada pieza de fachada.
FACADE_GROUPS = {
    "Ventanas": ("Ventana", "Reja", "ArcoVentana", "Corredera", "ArcoGaleria"), "Puertas": ("Portal", "Garaje", "PortonArco"), "Balcones": ("Balcon", "Balconera", "ArcoBalcon", "Corrido", "Cierro", "Mirador", "Terraza"),
    "Ornamento": ("Fronton", "Tejadillo", "Remate", "Balaustrada", "BarandaAzotea", "Alero", "PuertaPrincipe", "TorreOro"),
}
# Lo que se inventa siempre: comercios, rótulos y toldos.
INVENTED = {"Comercios": ("Tienda", "TiendaMadera", "TiendaMetal", "TiendaTaberna", "TiendaCerrada"), "Rótulos": ("Rotulo", "CruzFarmacia"), "Toldos": ("Toldo", "ToldoTerraza")}
URBAN_GROUPS = {
    "Farolas": ("Farola", "FarolaAlta", "FarolaAltozano", "FarolaDoble"), "Semáforos": ("Semaforo", "SemaforoBaculo", "SemaforoBaculoD"), "Señales": ("SenalPaso", "SenalAparcar", "SenalVelocidad"),
    "Bolardos": ("Bolardo", "BolardoFino", "Noray"), "Barandillas": ("Barandilla", "BarandillaPaseo", "BarandillaAltozano"), "Bancos y papeleras": ("Banco", "Papelera", "Buzon"),
    "Quioscos, paradas y publicidad": ("Quiosco", "PosteParada", "Marquesina", "Mupi"), "Mástiles": ("Mastil", "MastilRojo"), "Estatuas": ("EstatuaEcuestre", "EstatuaHombre", "EstatuaDama"), "Contenedores": ("Reciclaje", "Contenedor"), "Bicicletas": ("EstacionBici", "Aparcabicis"),
}
# Piezas con un modelo sacado de fotos, y tramos donde esas fotos lo enseñan. El resto lleva un modelo parecido.
SEEN_MODELS = {"Mastil": {"Paseo de Colón"}, "MastilRojo": {"Paseo de Colón"}, "Farola": {"Calle Betis"}, "Bolardo": {"Calle Betis", "Altozano"}, "FarolaAltozano": {"Altozano"}, "FarolaDoble": {"Paseo de Colón"}, "FarolaAlta": {"Paseo de Colón", "Plaza de Cuba", "Reyes Católicos"}, "BolardoFino": {"Paseo de Colón"},
               "SemaforoBaculo": {"Paseo de Colón", "Reyes Católicos"}, "Semaforo": {"Altozano", "Paseo de Colón"}, "BarandillaAltozano": {"Altozano"}, "Quiosco": {"Altozano"}, "Aparcabicis": {"Altozano"}}
GROUPS = ("Edificios", *FACADE_GROUPS, *INVENTED, "Árboles", *URBAN_GROUPS, "Puente")
CLASSES = "ABC"


class Item(NamedTuple):
    """Elemento colocado: grupo del inventario, sitio en metros locales y clase de fidelidad."""

    group: str
    x: float
    y: float
    grade: str


class Segment(NamedTuple):
    stretch: str
    start: float
    end: float


def segments(length: float) -> list[Segment]:
    """Trozos de unos 100 m sin mezclar tramos."""
    result = []
    for (name, start), end in zip(STRETCHES, [*(start for _, start in STRETCHES[1:]), length]):
        cuts = np.linspace(start, end, max(1, round((end - start) / SEGMENT_M)) + 1)
        result += [Segment(name, float(a), float(b)) for a, b in zip(cuts, cuts[1:])]
    return result


def stretch_at(position: float) -> str:
    return next(name for name, start in reversed(STRETCHES) if position >= start)


def spots(rows: Sequence[Sequence[float]]) -> NDArray[np.float64]:
    """De centímetros de Unreal a metros locales."""
    return np.array([(row[0] / 100.0, -row[1] / 100.0) for row in rows]).reshape(-1, 2)


def group_of(piece: str, groups: Mapping[str, Sequence[str]]) -> str | None:
    bare = piece.split("|")[0]
    return next((group for group, names in groups.items() if bare in names or bare.rstrip("0123456789") in names), None)


def facade_items(pieces: Mapping[str, Sequence], homes: Sequence[Any], owners: Sequence[str], documented: set[str]) -> list[Item]:
    """Una pieza de fachada vale A si una foto enseña su finca, y C si el reparto es estimado. Lo inventado es C."""
    tree, result = shapely.STRtree(homes), []
    for piece, rows in pieces.items():
        group, invented = group_of(piece, FACADE_GROUPS), group_of(piece, INVENTED)
        if group is None and invented is None:
            continue
        points = spots(rows)
        near = tree.nearest(shapely.points(points))
        for (x, y), k in zip(points, near):
            known = piece in ("TorreOro", "PuertaPrincipe") or owners[k][:7] in documented
            if owners[k][:7] in looks.HIDDEN_GROUND and piece.split("|")[0] in looks.GROUND_PIECES:
                known = False
            result.append(Item(group or invented, x, y, "A" if group and known else "C"))
    return result


def urban_items(pieces: Mapping[str, Sequence], line: shapely.LineString) -> list[Item]:
    """El sitio sale de los datos, así que valen B; suben a A donde una foto enseña el modelo."""
    result = []
    for piece, rows in pieces.items():
        group = group_of(piece, URBAN_GROUPS)
        if group is None:
            continue
        for x, y in spots(rows):
            seen = stretch_at(line.project(shapely.Point(x, y))) in SEEN_MODELS.get(piece, ())
            result.append(Item(group, x, y, "A" if seen else "B"))
    return result


def tree_items(pieces: Mapping[str, Sequence], listed: Sequence[trees.Tree]) -> list[Item]:
    """B si el inventario municipal da el ejemplar, y C si solo se conoce el sitio y la especie es supuesta."""
    points = np.concatenate([spots(rows) for rows in pieces.values()])
    known = shapely.STRtree(shapely.points([(tree.x, tree.y) for tree in listed]))
    _, gaps = known.query_nearest(shapely.points(points), return_distance=True, all_matches=False)
    return [Item("Árboles", x, y, "B" if gap < 0.05 else "C") for (x, y), gap in zip(points, gaps)]


def building_items(detailed: Sequence[catastro.Building], heights: catastro.Heights, documented: set[str], line: shapely.LineString) -> list[Item]:
    """A con foto, B con huella, plantas y altura medidas, y C si la altura sale de las plantas."""
    homes: dict[str, list[catastro.Building]] = defaultdict(list)
    for item in detailed:
        homes[item.parcel].append(item)
    result = []
    for parcel, parts in homes.items():
        spot = shapely.ops.nearest_points(shapely.union_all([b.footprint for b in parts]), line)[0]
        grade = "A" if parcel[:7] in documented else "B" if any(heights.measured(b) is not None for b in parts) else "C"
        result.append(Item("Edificios", spot.x, spot.y, grade))
    return result


def bridge_items(line: shapely.LineString) -> list[Item]:
    """Partes del Puente de Triana. Documentadas: Guichot, la cartografía municipal y fotos (docs/BETIS.md)."""
    parts = {"cerchas y aros": "A", "pilas": "A", "estribos": "A", "tablero": "A", "barandilla": "A", "farolas": "A", "Capilla del Carmen": "A", "Faro de Triana": "A", "despiece de sillería": "C", "luces de las farolas": "C"}
    middle = line.interpolate(1030.0)
    return [Item("Puente", middle.x, middle.y, grade) for grade in parts.values()]


def tally(items: Iterable[Item], line: shapely.LineString, parts: Sequence[Segment]) -> dict[int, dict[str, Counter[str]]]:
    """Recuento por segmento, grupo y clase de lo que está cerca de la ruta."""
    result: dict[int, dict[str, Counter[str]]] = {k: defaultdict(Counter) for k in range(len(parts))}
    ends = np.array([part.end for part in parts])
    for item in items:
        spot = shapely.Point(item.x, item.y)
        if line.distance(spot) <= REACH_M:
            result[min(int(np.searchsorted(ends, line.project(spot))), len(parts) - 1)][item.group][item.grade] += 1
    return result


def shares(counts: Counter[str]) -> str:
    total = sum(counts.values())
    return " | ".join(f"{100 * counts[grade] / total:.0f} %" if total else "–" for grade in CLASSES) + f" | {total}"


def merged(rows: Iterable[Mapping[str, Counter[str]]], group: str | None = None) -> Counter[str]:
    return sum((counts for row in rows for name, counts in row.items() if group in (None, name)), Counter())


def mean_share(rows: Sequence[Mapping[str, Counter[str]]]) -> str:
    """Media de los porcentajes de cada grupo, para que mil barrotes no pesen más que un edificio."""
    found = [counts for counts in (merged(rows, group) for group in GROUPS) if counts]
    return " | ".join(f"{100 * float(np.mean([counts[grade] / counts.total() for counts in found])):.0f} %" for grade in CLASSES) if found else "– | – | –"


def report(table: Mapping[int, Mapping[str, Counter[str]]], parts: Sequence[Segment], missing: Mapping[str, Sequence[str]]) -> str:
    names = [name for name, _ in STRETCHES]
    of = {name: [table[k] for k, part in enumerate(parts) if part.stretch == name] for name in names}
    lines = ["# Fidelidad del circuito", "", "Generado con `python -m sevilla_geo.fidelity` a partir de lo que está colocado en el mapa, a menos de 48 m de la ruta. No se edita a mano.", "",
             "- **A, documentado:** una foto con licencia libre o un documento enseña el elemento; las referencias están en `docs/REFERENCIAS.md`.",
             "- **B, medido:** sitio o dimensiones de datos geográficos (cartografía municipal, Catastro, LiDAR, inventario de árboles, OpenStreetMap); el aspecto es parecido, no comprobado.",
             "- **C, estimado:** reparto, aspecto o especie supuestos. Los comercios, rótulos y toldos son inventados a propósito y siempre cuentan como C.", "",
             "A no significa medido al centímetro: color, vanos y adornos se han anotado a ojo sobre las fotos.", "", "## Resumen por tramo", "",
             "«Media por grupos» da el mismo peso a edificios, ventanas, farolas y demás; «Por elemento» cuenta cada pieza una vez.", "", "| Tramo | Metros | A media | B media | C media | A elemento | B elemento | C elemento | Elementos |", "|---|---|---|---|---|---|---|---|---|"]
    for name in names:
        inside = [part for part in parts if part.stretch == name]
        lines.append(f"| {name} | {inside[0].start:.0f}–{inside[-1].end:.0f} | {mean_share(of[name])} | {shares(merged(of[name]))} |")
    lines.append(f"| **Todo** | 0–{parts[-1].end:.0f} | {mean_share(list(table.values()))} | {shares(merged(table.values()))} |")
    lines += ["", "## Resumen por grupo", "", "| Grupo | A | B | C | Elementos |", "|---|---|---|---|---|", *(f"| {group} | {shares(merged(table.values(), group))} |" for group in GROUPS)]
    lines += ["", "## Inventario por segmento", "", "Cada casilla lleva A/B/C.", "", "| Segmento | " + " | ".join(GROUPS) + " |", "|---" * (len(GROUPS) + 1) + "|"]
    for k, part in enumerate(parts):
        cells = ["/".join(str(table[k][group][grade]) for grade in CLASSES) if group in table[k] else "–" for group in GROUPS]
        lines.append(f"| {part.stretch} {part.start:.0f}–{part.end:.0f} | " + " | ".join(cells) + " |")
    lines += ["", "## Fachadas sin foto", "", "Fincas a la vista desde la ruta con huella, plantas y altura reales, pero con reparto y color estimados. Se dan por su punto kilométrico en metros.", ""]
    lines += [f"- **{name}** ({len(missing.get(name, ()))}): {', '.join(missing[name])}." if missing.get(name) else f"- **{name}**: ninguna." for name in names]
    return "\n".join(lines) + "\n"


def register(references: Sequence[Mapping[str, Any]]) -> str:
    """Tabla de fotografías consultadas."""
    lines = ["# Referencias fotográficas", "", "Generado con `python -m sevilla_geo.fidelity` desde `Tools/geo/referencias.json`. Son de Wikimedia Commons y de Flickr, consultadas el 27 y el 28-12-2026.", "",
             "**Uso hecho:** solo consulta visual, para anotar colores, vanos, adornos y modelos de mobiliario. Ninguna se ha usado como textura ni como recurso del juego. Ninguna se copia en el repositorio.", "",
             "**Uso que permite cada licencia:** CC0, cualquiera. CC BY, cualquiera con atribución. CC BY-SA, cualquiera con atribución y compartiendo la obra derivada con la misma licencia: por eso no se usan como textura.", "",
             "Google Maps, Street View y Google Earth no se han usado. Mapillary pide una cuenta para su API y tampoco se ha usado.", "", "| Lugar | Fotografía | Autor | Licencia | Fecha de la foto | Qué documenta | Referencia | Textura o recurso |", "|---|---|---|---|---|---|---|---|"]
    for row in references:
        free = "Sí" if row["licencia"] == "CC0" else "Sí, con atribución" if "SA" not in row["licencia"] else "Solo compartiendo igual"
        name = row["titulo"].rsplit(".", 1)[0].replace("|", "/")
        lines.append(f"| {row['tramo']} | [{name}](<{row['url']}>) | {row['autor']} | [{row['licencia']}]({row['url_licencia']}) | {row['fecha'] or 'No consta'} | {row['documenta']} | Sí | {free} |")
    return "\n".join(lines) + "\n"


def undocumented(detailed: Sequence[catastro.Building], documented: set[str], line: shapely.LineString) -> dict[str, list[str]]:
    """Punto kilométrico de las fincas en primera línea sin foto."""
    found: dict[str, set[int]] = defaultdict(set)
    ways = shapely.STRtree([b.footprint for b in detailed])
    for item in detailed:
        home, road = shapely.ops.nearest_points(item.footprint, line)
        sight = shapely.LineString([home, road])
        blocked = any(detailed[k].parcel != item.parcel for k in ways.query(sight, predicate="crosses"))
        if item.parcel[:7] not in documented and sight.length <= REACH_M and not blocked:
            found[item.parcel].add(round(line.project(road)))
    result: dict[str, list[int]] = defaultdict(list)
    for places in found.values():
        result[stretch_at(min(places))].append(min(places))
    return {name: [f"m {spot}" for spot in sorted(rows)] for name, rows in result.items()}


def main() -> None:
    read = lambda name: json.loads((OUT_DIR / name).read_text(encoding="utf-8"))
    references = json.loads(REFERENCES.read_text(encoding="utf-8"))
    documented = {parcel for row in references for parcel in row["fincas"]}
    line = shapely.LineString(spots(read("circuit.json")["points_cm"]))
    buildings = catastro.load(RAW_DIR / "catastro_bu_41900.zip")
    detailed = facades.select(buildings)[0]
    heights = catastro.Heights(terrain.load(RAW_DIR / "mdt05.asc"), catastro.load_surface(RAW_DIR / "mdsn_e025.tif"))
    items = [*building_items(detailed, heights, documented, line), *facade_items(read("facades.json"), [b.footprint for b in detailed], [b.parcel for b in detailed], documented),
             *urban_items(read("urban.json"), line), *urban_items(read("street.json"), line), *tree_items(read("trees.json"), trees.load(RAW_DIR)), *bridge_items(line)]
    parts = segments(line.length)
    (DOCS / "FIDELIDAD.md").write_text(report(tally(items, line, parts), parts, undocumented(detailed, documented, line)), encoding="utf-8", newline="\n")
    (DOCS / "REFERENCIAS.md").write_text(register(references), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
