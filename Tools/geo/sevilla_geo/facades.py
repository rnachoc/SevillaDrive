"""Fachadas con huecos reales en los edificios que dan al circuito, a partir del Catastro, del LiDAR y del MDT.

No usa datos de OSM. El aspecto de cada parcela sale de `looks`; los comercios son inventados.
"""

import zlib
from collections import defaultdict
from collections.abc import Mapping, Sequence
from typing import Any, NamedTuple

import numpy as np
import shapely

from . import fittings, shops
from .betis import KERB_M, Place, Street
from .catastro import FOUNDATION_M, Building, Heights
from .looks import BLOCK_FLOORS, CROWNS, KINDS, LONG, Look, look
from .mesh import TILE_M, Array, Part, box_sweep, lift, triangulate


class Axis(NamedTuple):
    """Eje de una calle con fachadas, medido sobre la ortofoto, y distancia hasta la que llegan sus edificios."""

    line: shapely.LineString
    reach: float
    shops: float
    old: bool


BETIS_LINE = shapely.LineString([(60, -330), (85, -300), (86, -256), (-90, 20), (-120, 59), (-186, 129), (-327, 252), (-352, 262), (-395, 268), (-400, 240)])
AXES = (
    Axis(BETIS_LINE, 24.0, 14.0, True),
    # Frente oeste del Altozano, donde la ruta gira hacia el puente.
    Axis(shapely.LineString([(-352, 250), (-368, 232), (-400, 224), (-428, 230)]), 27.0, 16.0, True),
    # Paseo de Colón y plaza de Cuba, con sus arranques.
    Axis(shapely.LineString([(-285, 540), (-235, 470), (-150, 397), (-60, 290), (0, 215), (100, 95), (200, -15), (265, -130), (305, -225), (345, -310)]), 48.0, 40.0, False),
    Axis(shapely.LineString([(110, -340), (95, -385), (55, -390), (35, -350), (50, -312), (86, -300)]), 42.0, 40.0, False),
    Axis(shapely.LineString([(-235, 470), (-190, 520), (-150, 560)]), 30.0, 28.0, False),
)
# Teatro de la Maestranza y local bajo el paseo del muelle: un reparto de casa de vecinos los falsearía.
PLAIN_PARCELS = {"4819001", "4818005"}
SIMPLIFY_M = 0.2
MIN_EDGE_M = 1.7
PROBES_M = (0.4, 2.0, 4.0)
PLINTH_M = 0.75
PARAPET_M = 0.9
LANTERN_STEP_M = 14.0
# Lo que puede retranquearse un lado y seguir siendo la fachada principal.
FRONT_DEPTH_M = 2.5
FACING = 0.7
# Separación mínima a otro edificio para que un lado dé a la calle, y hasta dónde se ve desde ella.
STREET_GAP_M = 1.5
SIGHT_M = 70.0
STREET_BAY_M = 3.0
# Una fachada más estrecha que esto es un chaflán: manda el lado más largo de la parcela.
NARROW_M = 4.0
SIDE_BAY_M = 3.6
MIN_STOREY_M = 2.85
GROUND_STOREY = 1.12
# Lo que sobresale un balcón corrido, un mirador o una terraza del centro de su último hueco.
LONG_REACH_M = {"Corrido": 0.85, "Mirador": 1.05, "Terraza": 1.35}
END_GAP_M = 0.12
POST_M = 2.4
# Altura del rótulo de un comercio sobre su umbral.
SIGN_Z_M = 2.72
AWNINGS = ("Verde", "Rojo", "Crudo")
# Pieza entre los pilares de la azotea y si estos llevan perinola.
ROOF_RAILS = {"baranda": ("BarandaAzotea", False), "perinolas": ("BarandaAzotea", True), "balaustrada": ("Balaustrada", True)}


class Opening(NamedTuple):
    width: float
    height: float
    sill: float


OPENINGS = {
    "Portal": Opening(1.3, 2.6, 0.0),
    "Tienda": Opening(2.3, 2.6, 0.0),
    "Reja": Opening(1.0, 1.75, 0.85),
    "Balcon": Opening(1.0, 2.35, 0.0),
    "Ventana": Opening(1.0, 1.45, 0.95),
    "Cierro": Opening(1.3, 2.35, 0.0),
    "Garaje": Opening(2.6, 2.5, 0.0),
    "PortonArco": Opening(2.6, 2.4, 0.0),
    "Balconera": Opening(1.0, 2.35, 0.0),
    "ArcoVentana": Opening(1.0, 2.2, 0.35),
    "ArcoBalcon": Opening(1.0, 2.45, 0.0),
    "ArcoGaleria": Opening(1.9, 2.35, 0.0),
    "Corredera": Opening(2.1, 2.2, 0.0),
}
# Altura sobre el suelo de la planta a la que va lo que corona un hueco.
CROWN_Z = {"Fronton": 2.72, "Tejadillo": 2.60}
TERRACE_AWNINGS = ("Verde", "Naranja", "Crudo", "Naranja")
FRIEZE_M = 0.42


class Edge(NamedTuple):
    start: Array
    along: Array
    outward: Array
    length: float

    def at(self, u: Array, out: float = 0.0) -> Array:
        return self.start + np.multiply.outer(np.asarray(u, dtype=np.float64), self.along) + self.outward * out


def select(buildings: Sequence[Building]) -> tuple[list[Building], list[Building]]:
    """Las parcelas que dan a la zona van enteras; el resto se queda en volumen."""
    near = {b.parcel for b in buildings if b.parcel and b.parcel[:7] not in PLAIN_PARCELS and any(b.footprint.distance(axis.line) < axis.reach for axis in AXES)}
    return [b for b in buildings if b.parcel in near], [b for b in buildings if b.parcel not in near]


def edges(footprint: Any) -> list[Edge]:
    """Lados del contorno y de los patios, con la normal hacia fuera."""
    result = []
    for polygon in shapely.get_parts(shapely.get_parts(footprint)):
        if polygon.geom_type != "Polygon":
            continue
        oriented = shapely.geometry.polygon.orient(polygon)
        for ring in (oriented.exterior, *oriented.interiors):
            points = shapely.get_coordinates(ring)
            for a, b in zip(points[:-1], points[1:]):
                length = float(np.linalg.norm(b - a))
                if length > 0.02:
                    along = (b - a) / length
                    result.append(Edge(a, along, np.array([along[1], -along[0]]), length))
    return result


# Separación mínima entre comercios del mismo plano y coseno desde el que dos fachadas miran al mismo lado.
SHOP_GAP_M, ALIGNED = 2.5, 0.9
# A qué distancia se mira si otro volumen tapa un lado, y holgura de las habitaciones de los comercios.
COVER_GAP_M, COVER_TOP_M, ROOM_SLACK_M = 0.15, 0.1, 0.06


class Skyline:
    """Altura de los edificios de alrededor, para no abrir huecos en las medianeras."""

    def __init__(self, buildings: Sequence[Building], heights: Heights) -> None:
        self.tree = shapely.STRtree([b.footprint for b in buildings])
        self.tops = np.array([heights.top(b) for b in buildings])
        self.parcels = np.array([b.parcel for b in buildings])
        self.buildings = buildings

    def top(self, points: Array) -> float:
        _, found = self.tree.query(shapely.points(points), predicate="intersects")
        return float(self.tops[found].max()) if len(found) else -np.inf

    def hidden(self, edge: Edge, parcel: str, low: float) -> list[Any]:
        """Trozos del lado, como polígonos (u, z), que tapan otros volúmenes de la misma finca.

        Se compara con el contorno simplificado, que es el que se construye: con la huella original un edificio se taparía a sí mismo.
        """
        line = shapely.LineString(edge.at([0.0, edge.length], COVER_GAP_M))
        found = [i for i in self.tree.query(line, predicate="intersects") if self.parcels[i] == parcel]
        parts = [(p, self.tops[i]) for i in found for p in shapely.get_parts(line.intersection(outline(self.buildings[i]))) if p.length > 0]
        spans = [(np.sort((shapely.get_coordinates(p) - edge.start) @ edge.along), top) for p, top in parts]
        return [shapely.box(u[0], low - 1.0, u[-1], top - COVER_TOP_M) for u, top in spans]

    def clear(self, edge: Edge, parcel: str = "") -> bool:
        """Si casi todo el lado está libre de otros edificios a ras de calle. Los de `parcel` no cuentan."""
        marks = shapely.points(edge.at(np.array([0.2, 0.5, 0.8]) * edge.length, STREET_GAP_M))
        found = self.tree.query(marks, predicate="intersects")
        return len(set(found[0][self.parcels[found[1]] != parcel] if parcel else found[0])) < 2

    def sees(self, edge: Edge, target: Array, parcel: str) -> bool:
        """Si desde el lado se ve un punto de la calle, sin edificios en medio."""
        sight = shapely.LineString([edge.at(edge.length / 2, STREET_GAP_M), target])
        found = self.tree.query(sight, predicate="crosses")
        return not (self.parcels[found] != parcel).any() and float(edge.outward @ (target - edge.start)) > 0


class Facade:
    """Acumula las mallas por material y tesela, y las piezas por tipo."""

    def __init__(self) -> None:
        self.meshes: dict[tuple[str, int, int], list[Array]] = defaultdict(list)
        self.places: dict[str, list[Place]] = defaultdict(list)
        self.shops: list[shops.Shop] = []
        self.rooms: list[shapely.Polygon] = []

    def mesh(self, material: str, triangles: Array) -> None:
        if len(triangles):
            x, y = triangles[:, :, :2].mean(axis=(0, 1)) // TILE_M
            self.meshes[material, int(x), int(y)].append(triangles)

    @staticmethod
    def spot(edge: Edge, u: float, z: float, out: float = 0.0, scale: float = 1.0) -> Place:
        x, y = edge.at(u, out)
        yaw = float(np.degrees(np.arctan2(edge.outward[1], edge.outward[0])))
        return Place(round(float(x), 3), round(float(y), 3), round(z, 3), round(yaw, 2), round(scale, 4))

    def place(self, piece: str, edge: Edge, u: float, z: float, out: float = 0.0, scale: float = 1.0) -> None:
        self.places[piece].append(self.spot(edge, u, z, out, scale))

    def shop(self, edge: Edge, u: float, base: float, style: Look, footprint: Any, modern: bool) -> None:
        space, plan = shops.widest(edge, u, footprint, self.rooms)
        if plan is not None:
            self.rooms.append(plan)
        self.shops.append(shops.Shop(f"{style.trim}|{style.wood}", self.spot(edge, u, base), self.spot(edge, u, base + SIGN_Z_M, 0.03), modern, space))

    def stalls(self, edge: Edge) -> list[float]:
        """Posición a lo largo del lado de los comercios que ya hay en su mismo plano, sean del volumen que sean."""
        middle, reach = edge.at(edge.length / 2), edge.length / 2 + SHOP_GAP_M
        near = [s.place for s in self.shops if abs(s.place.x - middle[0]) < reach and abs(s.place.y - middle[1]) < reach]
        aligned = [np.array([p.x, p.y]) - edge.start for p in near if np.cos(np.radians(p.yaw) - np.arctan2(edge.outward[1], edge.outward[0])) > ALIGNED]
        return [float(v @ edge.along) for v in aligned if abs(v @ edge.outward) < SHOP_GAP_M / 2]

    def name_shops(self) -> None:
        for key, place in shops.assign(self.shops):
            self.places[key].append(place)

    def parts(self) -> list[Part]:
        return [Part(f"SM_Fachada_{m}_{c}_{r}".replace("-", "m"), m, np.concatenate(self.meshes[m, c, r])) for m, c, r in sorted(self.meshes)]


def flat_wall(edge: Edge, low: float, high: float, holes: Sequence[Any], out: float = 0.0, span: tuple[float, float] | None = None) -> Array:
    """Paño vertical con huecos, dados como polígonos (u, z)."""
    u0, u1 = span or (0.0, edge.length)
    region = shapely.box(u0, low, u1, high).difference(shapely.union_all(list(holes)))
    if region.is_empty:
        return np.empty((0, 3, 3))
    flat = triangulate(region)
    return np.concatenate([edge.at(flat[..., 0], out), flat[..., 1:]], axis=-1)


def strip(edge: Edge, width: float, out: float, low: float, high: float) -> Array:
    path = np.column_stack([edge.at([0.0, edge.length], out), [0.0, 0.0]])
    return box_sweep(path, width, low, high)


class Bay(NamedTuple):
    kind: str
    u: float
    base: float
    long: str = ""
    crown: str = ""


def bay(letter: str, u: float, level: float) -> Bay:
    return Bay(KINDS[letter], u, level, LONG.get(letter, ""), CROWNS.get(letter, ""))


class Storeys(NamedTuple):
    """Cotas del suelo de cada planta y de la azotea."""

    levels: tuple[float, ...]
    top: float


def storeys(base: float, top: float, floors: int) -> Storeys:
    """Reparte la altura medida entre las plantas, con la baja algo más alta."""
    count = max(1, min(floors, int((top - base) / MIN_STOREY_M)))
    unit = (top - base) / (count - 1 + GROUND_STOREY)
    return Storeys((base, *(base + unit * (GROUND_STOREY + k) for k in range(count - 1))), top)


def paint_line(plan: Storeys, painted: int) -> float:
    """Cota hasta la que sube el color de la planta baja."""
    return plan.levels[painted] - 0.25 if len(plan.levels) > painted else plan.top


def hole(bay: Bay) -> Any:
    """Contorno del hueco en el muro; los de medio punto coinciden con los de Blender."""
    size = OPENINGS[bay.kind]
    low, half = bay.base + size.sill, size.width / 2
    if not bay.kind.startswith("Arco"):
        return shapely.box(bay.u - half, low, bay.u + half, low + size.height)
    turns = np.linspace(np.pi, 0.0, 20)
    curve = np.column_stack([bay.u + half * np.cos(turns), low + size.height - half + half * np.sin(turns)])
    return shapely.Polygon([(bay.u - half, low), *curve, (bay.u + half, low)])


class Front(NamedTuple):
    """Fachada principal de una parcela, repartida en uno o varios lados, y los otros lados que se ven desde la calle."""

    offsets: dict[tuple[float, float], float]
    width: float
    old: bool = True
    wings: frozenset[tuple[float, float]] = frozenset()


def axis_of(parts: Sequence[Building]) -> Axis:
    """Calle a la que da una parcela. Manda la primera que la alcanza."""
    gaps = [min(b.footprint.distance(axis.line) for b in parts) / axis.reach for axis in AXES]
    return next((axis for axis, gap in zip(AXES, gaps) if gap < 1.0), AXES[int(np.argmin(gaps))])


def _key(edge: Edge) -> tuple[float, float]:
    middle = edge.at(edge.length / 2)
    return round(float(middle[0]), 2), round(float(middle[1]), 2)


def outline(item: Building) -> Any:
    return shapely.make_valid(item.footprint.simplify(SIMPLIFY_M))


def _visible(edge: Edge, skyline: Skyline, parcel: str) -> bool:
    middle = shapely.Point(edge.at(edge.length / 2))
    spots = [np.array(axis.line.interpolate(axis.line.project(middle)).coords[0]) for axis in AXES if axis.line.distance(middle) < SIGHT_M]
    return any(skyline.sees(edge, spot, parcel) for spot in spots)


class Side(NamedTuple):
    """Lado que se ve desde la calle: distancia al eje, avance de izquierda a derecha y si llega hasta el suelo."""

    edge: Edge
    distance: float
    s: float
    facing: bool
    low: bool


def street_sides(parts: Sequence[Building], skyline: Skyline, axis: Axis) -> list[Side]:
    found = []
    for item, edge in ((item, e) for item in parts for e in edges(outline(item)) if e.length > 0.5):
        if not skyline.clear(edge, item.parcel):
            continue
        middle = shapely.Point(edge.at(edge.length / 2))
        s = axis.line.project(middle)
        nearest, ahead, behind = (np.array(axis.line.interpolate(np.clip(s + d, 0.0, axis.line.length)).coords[0]) for d in (0.0, 1.0, -1.0))
        way = nearest - np.array(middle.coords[0])
        distance = float(np.linalg.norm(way))
        facing = distance < axis.reach and float(edge.outward @ way) > FACING * distance and skyline.sees(edge, nearest, item.parcel)
        if facing or (edge.length > MIN_EDGE_M and _visible(edge, skyline, item.parcel)):
            found.append(Side(edge, distance, s - edge.length / 2 if edge.along @ (ahead - behind) >= 0 else -s - edge.length / 2, facing, skyline.clear(edge)))
    return found


def front(parts: Sequence[Building], skyline: Skyline) -> Front:
    """Lados que dan a la calle principal, con el avance de cada uno de izquierda a derecha según se miran."""
    axis = axis_of(parts)
    sides = street_sides(parts, skyline, axis)
    low = [side for side in sides if side.low]
    faces = [side for side in low if side.facing]
    long = [side.distance for side in faces if side.edge.length > MIN_EDGE_M]
    faces = [side for side in faces if not long or side.distance <= min(long) + FRONT_DEPTH_M]
    widest = max(low, key=lambda side: side.edge.length, default=None)
    if widest and sum(side.edge.length for side in faces) < min(NARROW_M, widest.edge.length):
        faces = [widest]
    offsets, width = {}, 0.0
    for side in sorted(faces, key=lambda side: side.s):
        offsets[_key(side.edge)] = width
        width += side.edge.length
    if faces:
        start, depth = min(side.s for side in faces), min(side.distance for side in faces) + FRONT_DEPTH_M
        # Plantas algo retranqueadas sobre la misma fachada: siguen el reparto de abajo.
        offsets |= {_key(side.edge): max(side.s - start, 0.0) for side in sides if side.facing and not side.low and side.distance <= depth}
    return Front(offsets, width, axis.old, frozenset(_key(side.edge) for side in sides if side.edge.length > MIN_EDGE_M and _key(side.edge) not in offsets))


def rows(style: Look, plan: Storeys) -> list[tuple[str, float]]:
    """Reparto y cota de cada planta; la última anotada se repite hacia arriba."""
    return list(zip((style.ground, *style.floors, *style.floors[-1:] * 9), plan.levels))


def front_bays(edge: Edge, face: Front, style: Look, plan: Storeys) -> list[Bay]:
    """Huecos anotados que caen en este lado, planta a planta."""
    offset = face.offsets[_key(edge)]
    bays = []
    for pattern, level in rows(style, plan):
        for index, letter in enumerate(pattern):
            if letter == ".":
                continue
            u = (index + 0.5) * face.width / len(pattern) - offset
            reach = OPENINGS[KINDS[letter]].width / 2 + END_GAP_M
            if 0.0 <= u <= edge.length and edge.length >= 2 * reach:
                bays.append(bay(letter, float(np.clip(u, reach, edge.length - reach)), level))
    return bays


def wing_bays(edge: Edge, face: Front, style: Look, plan: Storeys) -> list[Bay]:
    """Repite el reparto de la fachada principal en otro lado que da a la calle, sin más portales."""
    bays = []
    for pattern, level in rows(style, plan):
        pitch = face.width / len(pattern) if face.width else STREET_BAY_M
        count = max(1, round(edge.length / pitch))
        for index in range(count):
            letter = pattern[index % len(pattern)]
            if letter in "PG":
                letter = "T" if "T" in pattern else "R"
            u = (index + 0.5) * edge.length / count
            if letter != "." and min(u, edge.length - u, edge.length / count / 2) > OPENINGS[KINDS[letter]].width / 2 + 0.05:
                bays.append(bay(letter, u, level))
    return bays


def side_bays(edge: Edge, plan: Storeys, style: Look) -> list[Bay]:
    """Ventanas sencillas en las bocacalles, los patios y las traseras."""
    if edge.length < MIN_EDGE_M:
        return []
    count = max(1, int(edge.length // SIDE_BAY_M))
    upper = "Balcon" if "B" in "".join(style.floors) and edge.length > 6.0 else "Ventana"
    return [Bay("Reja" if k == 0 else upper if k == 1 else "Ventana", (i + 0.5) * edge.length / count, level) for i in range(count) for k, level in enumerate(plan.levels)]


def open_bays(edge: Edge, bays: Sequence[Bay], skyline: Skyline) -> list[Bay]:
    """Descarta los huecos que darían contra otro edificio."""
    return [b for b in bays if max(skyline.top(np.array([edge.at(b.u, d)])) for d in PROBES_M) < b.base + 0.5]


def spaced(bays: Sequence[Bay], taken: Sequence[float]) -> list[Bay]:
    """Quita los comercios que se montarían sobre otro."""
    result, used = [], list(taken)
    for item in bays:
        if item.kind == "Tienda":
            if any(abs(item.u - u) < SHOP_GAP_M for u in used):
                continue
            used.append(item.u)
        result.append(item)
    return result


def dress(facade: Facade, edge: Edge, bays: Sequence[Bay], style: Look, random: np.random.Generator, footprint: Any, modern: bool) -> None:
    """Coloca las piezas de cada hueco: carpintería, balcones, rótulos, toldos y macetas."""
    canvas = TERRACE_AWNINGS[random.integers(len(TERRACE_AWNINGS))]
    for kind, u, base, long, top in bays:
        key = f"{kind}|{style.trim}|{style.wood}"
        if kind == "Tienda":
            facade.shop(edge, u, base, style, footprint, modern)
            if random.random() < 0.55:
                facade.place(f"Toldo|{AWNINGS[random.integers(len(AWNINGS))]}", edge, u, base + 2.66, 0.03)
            continue
        facade.place(key, edge, u, base + OPENINGS[kind].sill)
        if kind in ("Balcon", "ArcoBalcon") and random.random() < 0.4:
            facade.place("Maceta", edge, u + float(random.uniform(-0.45, 0.45)), base + 0.04, 0.32, float(random.uniform(0.8, 1.2)))
        if top:
            facade.place(f"{top}|{style.trim}", edge, u, base + CROWN_Z[top])
        if long == "Terraza" and random.random() < 0.4:
            facade.place(f"ToldoTerraza|{canvas}", edge, u, base)
    for piece, level in sorted({(b.long, b.base) for b in bays if b.long}):
        reach = LONG_REACH_M[piece]
        for low, high in runs(sorted(b.u for b in bays if b.long == piece and b.base == level)):
            long_balcony(facade, edge, max(low - reach, 0.05), min(high + reach, edge.length - 0.05), level, style.trim, piece)


def runs(places: Sequence[float], gap: float = 4.5) -> list[tuple[float, float]]:
    """Agrupa vanos contiguos."""
    result: list[tuple[float, float]] = []
    for u in places:
        if result and u - result[-1][1] < gap:
            result[-1] = (result[-1][0], u)
        else:
            result.append((u, u))
    return result


def long_balcony(facade: Facade, edge: Edge, low: float, high: float, level: float, trim: str, piece: str) -> None:
    count = max(1, round(high - low))
    step = (high - low) / count
    for k in range(count):
        facade.place(f"{piece}|{trim}", edge, low + (k + 0.5) * step, level, 0.0, step)
    for u in (low, high):
        facade.place(f"{piece}Lado|{trim}", edge, u, level)


def box(edge: Edge, u: tuple[float, float], z: tuple[float, float], out: float) -> Array:
    """Resalto rectangular sobre el muro."""
    path = np.column_stack([edge.at(u, out / 2 - 0.01), [0.0, 0.0]])
    return box_sweep(path, out + 0.02, z[0], z[1])


def crown(facade: Facade, edge: Edge, top: float, style: Look) -> None:
    """Cornisa y remate de la azotea."""
    trim = f"Revoco{style.trim}"
    facade.mesh(trim, np.concatenate([strip(edge, 0.24, 0.06, top - 0.24, top - 0.10), strip(edge, 0.44, 0.14, top - 0.10, top + 0.03)]))
    count = max(1, round(edge.length / POST_M))
    step = edge.length / count
    if style.roof == "teja":
        tiles = max(1, round(edge.length))
        for k in range(tiles):
            facade.place("Alero", edge, (k + 0.5) * edge.length / tiles, top + 0.03, 0.0, edge.length / tiles)
        return
    if style.roof in ROOF_RAILS:
        rail, finials = ROOF_RAILS[style.roof]
        for k in range(count + 1):
            u = float(np.clip(k * step, 0.17, max(edge.length - 0.17, 0.17)))
            facade.mesh(trim, box(edge, (u - 0.16, u + 0.16), (top, top + 1.12), 0.02))
            if finials:
                facade.place(f"Remate|{style.trim}", edge, u, top + 1.12, -0.08)
        for k in range(count):
            facade.place(rail if rail == "BarandaAzotea" else f"{rail}|{style.trim}", edge, (k + 0.5) * step, top + 0.03, -0.10, step / 2)
        return
    facade.mesh(f"Revoco{style.wall}", strip(edge, 0.2, -0.1, top, top + PARAPET_M))
    facade.mesh(trim, strip(edge, 0.30, -0.08, top + PARAPET_M, top + PARAPET_M + 0.08))
    if style.roof == "remates":
        for k in range(count + 1):
            facade.place(f"Remate|{style.trim}", edge, float(np.clip(k * step, 0.2, max(edge.length - 0.2, 0.2))), top + PARAPET_M + 0.08, -0.08)


def dress_wall(facade: Facade, edge: Edge, plan: Storeys, holes: Sequence[Any], style: Look, lanterns: bool) -> None:
    """Zócalo, impostas y pilastras de una fachada a la calle."""
    trim, base = f"Revoco{style.trim}", plan.levels[0]
    facade.mesh("Granito" if style.base else trim, flat_wall(edge, base - 1.0, base + PLINTH_M, holes, 0.03))
    for level in plan.levels[1:]:
        facade.mesh(trim, strip(edge, 0.09, 0.02, level - 0.30, level - 0.20))
    if style.frieze:
        for level in (*plan.levels[2:], plan.top):
            facade.mesh(style.frieze, flat_wall(edge, level - 0.34 - FRIEZE_M, level - 0.34, holes, 0.02))
    if style.corners and edge.length > 3.0:
        for u in (0.0, edge.length - 0.42):
            facade.mesh(f"Revoco{style.corners}", box(edge, (u, u + 0.42), (base, plan.top - 0.24), 0.05))
    if not lanterns:
        return
    for index in range(int(edge.length // LANTERN_STEP_M) + (edge.length % LANTERN_STEP_M > 7.0)):
        facade.place("FarolMural", edge, (index + 0.5) * LANTERN_STEP_M if edge.length > LANTERN_STEP_M else edge.length * 0.5, base + 3.55)


def building(facade: Facade, item: Building, face: Front, style: Look, skyline: Skyline, heights: Heights, street: Street, whole: Any) -> None:
    footprint = outline(item)
    points = shapely.get_coordinates(footprint)
    ground = street.adjust(points[:, 0], points[:, 1], heights.dtm.sample(points[:, 0], points[:, 1]))
    fronts = [e for e in edges(footprint) if _key(e) in face.offsets]
    ends = np.array([p for e in fronts for p in (e.start, e.at(e.length))]) if fronts else points
    base = float(np.median(street.adjust(ends[:, 0], ends[:, 1], heights.dtm.sample(ends[:, 0], ends[:, 1])))) + KERB_M
    plan = storeys(base, max(heights.top(item), base + MIN_STOREY_M), style.levels or item.floors)
    seed = zlib.crc32(shapely.to_wkb(shapely.normalize(footprint)))
    random, extras = np.random.default_rng(seed), np.random.default_rng([seed, 1])
    facade.mesh("Azotea", lift(triangulate(footprint), lambda xs, ys: np.full_like(xs, plan.top)))
    sides = edges(footprint)
    if sides:
        fittings.roof(facade, sides[0], footprint, plan.top, extras)
    for edge in sides:
        main, wing = _key(edge) in face.offsets, _key(edge) in face.wings
        found = front_bays(edge, face, style, plan) if main else wing_bays(edge, face, style, plan) if wing else side_bays(edge, plan, style)
        taken = facade.stalls(edge)
        bays = spaced(open_bays(edge, found, skyline), taken)
        holes = [hole(b) for b in bays]
        # Lo que tapa otro volumen de la finca no se construye: cruzaría los interiores de los comercios.
        low = float(ground.min()) - FOUNDATION_M
        solid = [*holes, *skyline.hidden(edge, item.parcel, low), *(hole(Bay("Tienda", u, base)) for u in taken)]
        split = paint_line(plan, style.painted)
        lower = f"Revoco{style.base}" if style.base and (main or wing) else f"Revoco{style.wall}"
        facade.mesh(lower, flat_wall(edge, low, split, solid))
        facade.mesh(f"Revoco{style.wall}", flat_wall(edge, split, plan.top, solid))
        dress(facade, edge, bays, style, random, whole, not face.old)
        fittings.openings(facade, edge, bays, holes, style, main or wing, OPENINGS["Ventana"].sill, extras)
        if bays:
            dress_wall(facade, edge, plan, holes, style, face.old)
            fittings.downpipe(facade, edge, plan, holes, style)
            if item.floors < BLOCK_FLOORS:
                fittings.cables(facade, edge, plan, holes)
            crown(facade, edge, plan.top, style)
        else:
            facade.mesh(f"Revoco{style.wall}", strip(edge, 0.2, -0.1, plan.top, plan.top + PARAPET_M))


def facade_parts(detailed: Sequence[Building], buildings: Sequence[Building], heights: Heights) -> tuple[list[Part], dict[str, list[Place]]]:
    facade, skyline, street = Facade(), Skyline(buildings, heights), Street(heights.dtm)
    parcels: Mapping[str, list[Building]] = defaultdict(list)
    for item in detailed:
        parcels[item.parcel].append(item)
    for parcel, items in sorted(parcels.items()):
        face = front(items, skyline)
        near = min(b.footprint.distance(axis_of(items).line) for b in items) < axis_of(items).shops
        style = look(parcel, face.width, max(b.floors for b in items), near)
        whole = shapely.union_all([b.footprint for b in items]).buffer(ROOM_SLACK_M)
        for item in items:
            building(facade, item, face, style, skyline, heights, street, whole)
    facade.name_shops()
    return facade.parts(), dict(sorted(facade.places.items()))
