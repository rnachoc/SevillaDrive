"""Calle Betis en detalle: bordillos, muro, rampas, orilla y mobiliario medidos en la cartografía municipal.

Cada punto se da como (s, o): metros a lo largo del eje desde Plaza de Cuba y metros hacia el río.
No usa datos del Catastro ni de OSM.
"""

from collections.abc import Sequence
from typing import Any, NamedTuple

import numpy as np
import shapely

from .mesh import SNAP_M, Array, Part, box_sweep, cut, drape, meet, solid

Table = Sequence[tuple[float, float]]

AXIS = shapely.LineString([(85, -318), (86, -256), (-90, 20), (-120, 59), (-186, 129), (-327, 252), (-352, 262)])
# Medidas de la cartografía municipal (hoja T06-01). Un cambio brusco son dos filas casi en la misma s.
ROAD_LEFT: Table = ((80, -1.4), (80.5, -3.4), (186, -3.2), (186.2, -0.9), (197.2, -0.9), (197.3, -2.9), (253.3, -2.7), (253.4, -0.7), (267.5, -0.7), (267.6, -2.7),
                    (315.1, -2.4), (315.2, -0.5), (397.2, -0.5), (397.3, -2.5), (426.4, -2.7), (426.5, -0.8), (436.9, -1.2), (453.3, -0.9), (490.5, 0.0), (503.9, 0.2),
                    (518.5, -0.2), (531.4, -1.1), (561.8, -1.2), (674.9, -0.9), (728.1, 0.1), (736.3, -0.1), (742.4, -2.2))
ROAD_RIGHT: Table = ((63, 3.4), (76, 3.9), (228, 4.4), (262.3, 4.6), (262.4, 2.6), (267.4, 2.5), (267.5, 4.5), (367.8, 4.9), (384.3, 4.7), (384.4, 2.7), (389.2, 2.5),
                     (389.3, 4.4), (401.3, 4.8), (422.3, 4.6), (422.4, 2.6), (443.3, 2.1), (459, 2.5), (480.5, 3.0), (507.3, 3.3), (521.4, 2.7), (534.7, 1.8), (562.2, 2.0),
                     (639.7, 2.1), (639.8, 4.1), (696.3, 4.4), (725.1, 5.6), (725.6, 3.8), (735.6, 5.4), (748.6, 7.9))
ROAD = (80.0, 742.0)
# Aceras del lado de las casas, entre bocacalles.
BLOCKS = ((80.0, 189.0), (197.0, 255.0), (262.0, 376.5), (383.0, 491.0), (496.5, 626.5), (631.0, 736.0))
# Borde de la zona a cota de calle: pretil sobre el muro, la rampa o el talud.
EDGE: Table = ((60, 9.0), (376, 8.6), (376.4, 17.5), (383.8, 17.5), (384.2, 13.8), (404.1, 11.2), (414.4, 9.9), (430.4, 8.3), (441.8, 7.5), (472.5, 7.8), (495.6, 6.9),
               (495.8, 12.9), (503.5, 12.3), (539.8, 10.1), (540.2, 4.9), (573.7, 5.4), (628.4, 5.8), (628.8, 10.8), (653.5, 11.4), (684.3, 11.9), (715.3, 11.7),
               (729.5, 14.8), (742, 19.1))
# Muro inferior: separa la rampa del muelle.
LOWER: Table = ((384.2, 15.6), (404.7, 19.0), (452.7, 15.9), (472.7, 14.5), (495.7, 12.9), (540.2, 10.1), (573.2, 11.2), (573.6, 14.3), (596.0, 14.5), (596.3, 10.3), (628.8, 10.4))
SHORE: Table = ((376.4, 21.4), (383.8, 23.3), (405.4, 22.9), (417.1, 22.0), (434.2, 20.5), (464.9, 17.7), (505.1, 14.9), (539.2, 12.8), (573.1, 13.8), (573.6, 14.8),
                (596.4, 15.1), (597.0, 13.1), (651.7, 13.2), (652.2, 14.1), (695.0, 14.0), (696.0, 13.3), (738.1, 19.4), (745, 25.0))


class Ramp(NamedTuple):
    """Vaguada entre la calle y el muelle. Sus cotas son municipales; sin cota, la de la calle."""

    profile: tuple[tuple[float, float | None], ...]

    @property
    def span(self) -> tuple[float, float]:
        return self.profile[0][0], self.profile[-1][0]


RAMPS = (Ramp(((384.2, 7.0), (394.0, 5.47), (406.9, 3.90), (431.0, 3.64), (452.0, 4.04), (495.7, None))),
         Ramp(((540.2, None), (560.1, 4.52), (573.5, 2.55), (595.9, 2.54), (611.6, 4.89), (628.4, None))))
# Tramos con pretil: se corta donde arrancan las rampas.
PARAPET_RUNS = ((62.0, 375.8), (376.4, 383.8), (384.3, 495.2), (496.0, 539.7), (540.8, 628.3), (629.0, 741.0))
ZONE = (62.0, 741.0)
ZONE_LEFT_M = -22.0
WALL_START_M = 376.4
CRUMB_M2 = 5.0
QUAY_M = 2.54
KERB_M = 0.10
KERB_WIDTH_M = 0.3
KERB_FADE_M = 2.0
# Cota de la calzada a lo largo de la calle: mediana cada 40 m de los bordillos municipales, ±0,1 m.
STREET_Z: Table = ((62.0, 7.90), (80.0, 7.78), (120.0, 7.40), (200.0, 7.16), (240.0, 7.26), (280.0, 7.29), (360.0, 7.44), (440.0, 7.49), (520.0, 7.52), (600.0, 7.57), (680.0, 7.58), (720.0, 7.74), (760.0, 7.95))
# Franja llana hasta las fachadas, y ancho en el que vuelve al MDT.
PLATEAU_M = (-15.0, -9.0)
SLOPE_END_M = 4.0
RIVER_REACH_M = 60.0
# En medio del agua se deja de ajustar: la otra orilla conserva la cota del MDT.
MID_RIVER_M = (40.0, 50.0)
STEP_M = 2.0
TURN_M = 6.0
PARAPET = (0.45, 0.80)
BENCH = (0.45, 0.42)
PILASTER_STEP_M = 6.0
RAILING_M = 2.0


class Place(NamedTuple):
    """Objeto suelto, en metros. `yaw` son grados desde el este, en sentido antihorario, hacia donde mira."""

    x: float
    y: float
    z: float
    yaw: float
    scale: float = 1.0


class Layer(NamedTuple):
    name: str
    material: str
    region: Any
    height: Any


def table(rows: Table, s: Array) -> Array:
    return np.interp(s, *np.array(rows, dtype=np.float64).T)


def frame(s: Array) -> tuple[Array, Array]:
    """Punto del eje y normal hacia el río, con los quiebros redondeados."""
    ahead = shapely.get_coordinates(AXIS.interpolate(np.clip(s + TURN_M, 0, AXIS.length)))
    behind = shapely.get_coordinates(AXIS.interpolate(np.clip(s - TURN_M, 0, AXIS.length)))
    along = (ahead - behind) / np.linalg.norm(ahead - behind, axis=1)[:, None]
    return shapely.get_coordinates(AXIS.interpolate(s)), np.column_stack([along[:, 1], -along[:, 0]])


def at(s: Array, offset: Array) -> Array:
    points, normals = frame(np.asarray(s, dtype=np.float64))
    return points + normals * np.asarray(offset, dtype=np.float64)[:, None]


def locate(xs: Array, ys: Array) -> tuple[Array, Array]:
    """Inversa de `at`, exacta en los tramos rectos."""
    points = shapely.points(xs, ys)
    s = shapely.line_locate_point(AXIS, points)
    foot, normals = frame(s.ravel())
    delta = np.stack([np.asarray(xs).ravel(), np.asarray(ys).ravel()], -1) - foot
    side = np.where((delta * normals).sum(-1) >= 0, 1.0, -1.0)
    return s, (np.linalg.norm(delta, axis=-1) * side).reshape(s.shape)


def stations(start: float, end: float, *tables: Table) -> Array:
    own = [row[0] for rows in tables for row in rows if start < row[0] < end]
    return np.unique(np.concatenate([np.arange(start, end, STEP_M), [end], own]))


def band(start: float, end: float, low: Table, high: Table) -> Any:
    """Franja entre dos bordes."""
    s = stations(start, end, low, high)
    ring = np.concatenate([at(s, table(low, s)), at(s, table(high, s))[::-1]])
    return shapely.set_precision(shapely.make_valid(shapely.Polygon(ring)), SNAP_M)


def flat(offset: float) -> Table:
    return ((0.0, offset), (1.0, offset))


def road() -> Any:
    return band(*ROAD, ROAD_LEFT, ROAD_RIGHT)


def footways() -> Any:
    """Aceras entre el bordillo y las casas o el pretil, donde OSM supone una calzada más ancha."""
    return shapely.union_all([band(*ROAD, ROAD_RIGHT, flat(9.0)), *(band(low, high, flat(-9.0), ROAD_LEFT) for low, high in BLOCKS)])


def river(water: Any) -> Any:
    """Corrige la orilla de OSM, que en este tramo se separa hasta 2,75 m."""
    end = SHORE[-1][0]
    dry = band(WALL_START_M, end, flat(0.0), SHORE)
    wet = band(WALL_START_M, end, SHORE, flat(RIVER_REACH_M))
    return water.union(wet, grid_size=SNAP_M).difference(dry, grid_size=SNAP_M)


def smooth(t: Array) -> Array:
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


class Street:
    """Alturas de la calle, la acera, las rampas y el muelle."""

    def __init__(self, ground: Any) -> None:
        self.ground = ground
        self.quay = QUAY_M
        self.zone = band(*ZONE, flat(ZONE_LEFT_M), EDGE)

    def axis_height(self, s: Array) -> Array:
        return table(STREET_Z, s)

    def adjust(self, xs: Array, ys: Array, z: Array) -> Array:
        """De la fachada al pretil la calle es llana; el MDT la hunde porque promedia con el muelle."""
        s, o = locate(xs, ys)
        edge = table(EDGE, s)
        fade = smooth((s - ZONE[0]) / 10.0) * smooth((AXIS.length + 6.0 - s) / 12.0)
        beyond = 1.0 - smooth(np.where(s < WALL_START_M, (o - edge) / SLOPE_END_M, (o - MID_RIVER_M[0]) / (MID_RIVER_M[1] - MID_RIVER_M[0])))
        weight = fade * smooth((o - PLATEAU_M[0]) / (PLATEAU_M[1] - PLATEAU_M[0])) * beyond
        return z + weight * (self.axis_height(s) - z)

    def on_kerb(self, xs: Array, ys: Array, street: Array) -> Array:
        inside = shapely.distance(shapely.points(xs, ys), self.zone.exterior)
        return street + KERB_M * smooth(inside / KERB_FADE_M)

    def ramp_height(self, ramp: Ramp, s: Array) -> Array:
        stops = np.array([row[0] for row in ramp.profile])
        street = self.axis_height(stops) + KERB_M
        return np.interp(s, stops, [top if z is None else z for (_, z), top in zip(ramp.profile, street)])

    def on_ramp(self, xs: Array, ys: Array) -> Array:
        s, _ = locate(xs, ys)
        return self.ramp_height(next(r for r in RAMPS if s.mean() < r.span[1]), s)

    def on_quay(self, xs: Array, ys: Array) -> Array:
        return np.full_like(xs, self.quay)


def carve(land: Any, paved: Any, street: Street, surface: Any) -> tuple[Any, list[Layer]]:
    """Separa del suelo la acera, el bordillo, las rampas y el muelle. Devuelve lo que queda y las capas nuevas."""
    raised = lambda xs, ys: street.on_kerb(xs, ys, surface(xs, ys))
    ramps = meet(shapely.union_all([band(*ramp.span, EDGE, LOWER) for ramp in RAMPS]), land)
    below = cut(meet(band(WALL_START_M, SHORE[-1][0], EDGE, SHORE), land), ramps)
    zone = cut(cut(meet(street.zone, land), ramps), below)
    kerb = meet(zone, paved.buffer(KERB_WIDTH_M, join_style="mitre"))
    pavement = cut(zone, kerb)
    bank = cut(meet(band(ZONE[0], WALL_START_M, EDGE, flat(45.0)), land), zone)
    rest = cut(cut(cut(cut(land, ramps), below), zone), bank)
    # Las esquirlas que quedan entre la rampa y la orilla son muelle, no calle.
    crumbs = [p for p in shapely.get_parts(rest) if p.area < CRUMB_M2 and p.distance(below) < SNAP_M * 10]
    if crumbs:
        rest, below = cut(rest, shapely.union_all(crumbs)), solid(shapely.union_all([below, *crumbs], grid_size=SNAP_M))
    layers = [Layer("Acera", "Acera", pavement, raised), Layer("Bordillo", "Granito", kerb, raised),
              Layer("Muelle", "Muelle", below, street.on_quay), Layer("Talud", "Tierra", bank, surface)]
    layers += [Layer(f"Rampa{k}", "Muelle", part, street.on_ramp) for k, part in enumerate(ramps_by_position(ramps))]
    return rest, layers


def ramps_by_position(ramps: Any) -> list[Any]:
    parts = [p for p in shapely.get_parts(ramps) if p.area > 1.0]
    return sorted(parts, key=lambda p: AXIS.project(p.centroid))


def _rim(low: float, high: float, rows: Table, z: Any, inset: float = 0.0) -> Array:
    s = stations(low, high, rows)
    return np.column_stack([at(s, table(rows, s) - inset), z(s)])


def _pillars(low: float, high: float, rows: Table, z: Any) -> list[Array]:
    middles = np.arange(low + 3.0, high - 1.0, PILASTER_STEP_M)
    ends = [np.array([k - 0.45, k + 0.45]) for k in middles]
    return [box_sweep(np.column_stack([at(pair, table(rows, pair)), z(pair)]), 0.34, QUAY_M - 2.6, -0.05, absolute_bottom=True) for pair in ends]


def wall_parts(street: Street) -> list[Part]:
    """Pretil con su banco corrido, paños blancos y pilastras del muro del río."""
    top = lambda s: street.axis_height(s) + KERB_M
    rims = [_rim(low, high, EDGE, top, PARAPET[0] / 2) for low, high in PARAPET_RUNS]
    seats = [_rim(low, high, EDGE, top, PARAPET[0] + BENCH[0] / 2) for low, high in PARAPET_RUNS[2:]]
    paint, pillars, caps = [], [], []
    runs = [(low, high, EDGE, street.axis_height) for low, high in PARAPET_RUNS[1:]]
    runs += [(*ramp.span, LOWER, lambda s, ramp=ramp: street.ramp_height(ramp, s)) for ramp in RAMPS]
    for low, high, rows, z in runs:
        paint.append(box_sweep(_rim(low, high, rows, z), 0.10, QUAY_M - 2.6, 0.0, absolute_bottom=True))
        pillars += _pillars(low, high, rows, z)
        if rows is LOWER:
            caps.append(box_sweep(_rim(low, high, rows, z), 0.35, -0.1, 0.40))
    return [Part("SM_Pretil", "Piedra", np.concatenate([box_sweep(rim, PARAPET[0], -0.2, PARAPET[1]) for rim in rims])),
            Part("SM_BancoCorrido", "Piedra", np.concatenate([box_sweep(seat, BENCH[0], -0.2, BENCH[1]) for seat in seats])),
            Part("SM_MuroPanos", "MuroBlanco", np.concatenate(paint)), Part("SM_MuroPilastras", "MuroAlbero", np.concatenate(pillars)),
            Part("SM_RampaPretil", "Piedra", np.concatenate(caps))]


# Bandas de aparcamiento: (s inicial, s final, borde de la calzada, signo hacia el eje).
BAYS = ((82, 185, ROAD_LEFT, 1), (199, 252, ROAD_LEFT, 1), (269, 314, ROAD_LEFT, 1), (399, 425, ROAD_LEFT, 1),
        (80, 260, ROAD_RIGHT, -1), (270, 382, ROAD_RIGHT, -1), (391, 420, ROAD_RIGHT, -1), (641, 722, ROAD_RIGHT, -1))
BAY_WIDTH_M = 2.0
BAY_LIFT_M = 0.012


def bay_paving(surface: Any) -> Array:
    """Pavimento de las bandas de aparcamiento: en la ortofoto es el de la acera, sin líneas pintadas."""
    pieces = []
    for low, high, rows, inward in BAYS:
        inner = tuple((s, o + inward * BAY_WIDTH_M) for s, o in rows)
        pieces.append(band(low, high, *((rows, inner) if inward > 0 else (inner, rows))))
    return np.concatenate([drape(p, lambda xs, ys: surface(xs, ys) + BAY_LIFT_M) for p in pieces])


PARKED_STEP_M = 5.6
# Hueco que se deja a los lados de un paso de peatones.
PARKED_GAP_M = 7.0


def parked(street: Street, spots: Array) -> list[Place]:
    """Coches en las bandas de aparcamiento, mirando en el sentido real de la calle. Qué huecos están ocupados es inventado."""
    result = []
    for low, high, rows, inward in BAYS:
        s = np.arange(low + PARKED_STEP_M / 2, high - PARKED_STEP_M / 2, PARKED_STEP_M)
        points, ahead = at(s, table(rows, s) + inward * BAY_WIDTH_M / 2), at(s + 0.5, table(rows, s + 0.5) + inward * BAY_WIDTH_M / 2)
        yaws = np.degrees(np.arctan2(*(points - ahead).T[::-1]))
        for k, (point, yaw, z) in enumerate(zip(points, yaws, street.axis_height(s))):
            if (k * 7 + int(low)) % 5 and np.hypot(*(spots - point).T).min() > PARKED_GAP_M:
                result.append(Place(*point.round(3).tolist(), round(float(z), 3), round(float(yaw), 2)))
    return result


# Mobiliario. Capas de la cartografía municipal: árboles en alcorque y sueltos, palmeras, farolas y pivotes.
TREES = ("198157", "168153")
LAMPS, BOLLARDS = "168116", "198171"
SYMBOLS = {"198157": 1.0, "168153": 1.0, LAMPS: 1.0, BOLLARDS: 0.7}
# Terrazas vistas en las fotos: (s inicial, s final, separación, o). La posición de cada mesa es inventada.
PARASOLS = ((506.0, 536.0, 3.4, 6.6), (643.0, 690.0, 3.4, 5.7))


def _row(low: float, high: float, step: float, offset: float, street: Street, *, face: float, lift: float = KERB_M) -> list[Place]:
    """Fila de objetos; `face` es +1 si miran al río y -1 si miran a las casas."""
    s = np.arange(low, high, step)
    points, (_, normals) = at(s, np.full(len(s), offset)), frame(s)
    z = street.axis_height(s) + lift
    yaws = np.degrees(np.arctan2(normals[:, 1] * face, normals[:, 0] * face))
    return [Place(*p, h, y) for p, h, y in zip(points.round(3).tolist(), z.round(3).tolist(), yaws.round(2).tolist())]


def _railing(street: Street) -> list[Place]:
    result = []
    for s in (s for low, high in PARAPET_RUNS for s in np.arange(low, high - RAILING_M, RAILING_M)):
        ends = np.array([s, s + RAILING_M])
        a, b = at(ends, table(EDGE, ends) - PARAPET[0] / 2)
        middle, along = (a + b) / 2, b - a
        z = float(street.axis_height(np.array([s + RAILING_M / 2]))[0]) + KERB_M + PARAPET[1]
        result.append(Place(*middle.round(3).tolist(), round(z, 3), round(float(np.degrees(np.arctan2(-along[0], along[1]))), 2), round(float(np.linalg.norm(along)) / RAILING_M, 4)))
    return result


def _measured(rows: Array, street: Street, surface: Any) -> list[tuple[Place, float]]:
    """Símbolos municipales de la zona, mirando al eje de la calle, con su distancia al eje."""
    s, o = locate(rows[:, 0], rows[:, 1])
    inside = (s > ZONE[0]) & (s < ZONE[1]) & (o > -12.0) & (o < table(SHORE, s))
    rows, s, o = rows[inside], s[inside], o[inside]
    _, normals = frame(s)
    face = np.where(o > 0, -1.0, 1.0)
    yaws = np.degrees(np.arctan2(normals[:, 1] * face, normals[:, 0] * face))
    z = street.on_kerb(rows[:, 0], rows[:, 1], surface(rows[:, 0], rows[:, 1]))
    return [(Place(round(float(x), 3), round(float(y), 3), round(float(h), 3), round(float(w), 2)), float(k)) for (x, y, _), h, w, k in zip(rows, z, yaws, o)]


def furniture(street: Street, symbols: dict[str, Array], surface: Any) -> dict[str, list[Place]]:
    """Mobiliario por tipo de pieza. Farolas y bolardos están en su sitio real."""
    carriageway = road().buffer(-0.4)
    shades = [p for low, high, step, o in PARASOLS for p in _row(low, high, step, o, street, face=1)]
    return {
        "Sombrilla": shades,
        "Mesa": shades,
        "Farola": [p for p, _ in _measured(symbols[LAMPS], street, surface)],
        "Bolardo": [p for p, _ in _measured(symbols[BOLLARDS], street, surface) if not carriageway.contains(shapely.Point(p.x, p.y))],
        "Barandilla": _railing(street),
    }
