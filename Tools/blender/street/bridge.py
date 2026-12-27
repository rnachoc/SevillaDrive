"""Puente de Triana por componentes. X avanza hacia Sevilla desde el extremo de Triana, Y hacia aguas arriba, Z=0 en la calzada.

Medidas: DOC, memoria de J. Guichot (1852); MUN, cartografía municipal 1:1.000; FOTO, proporciones sobre fotografías, ±0,3 m.
"""

from collections.abc import Callable, Sequence

import numpy as np

from car.parts import Array, Part, Solid, lathe, pebble, sweep

from .shapes import block, column, part, tube

LENGTH_M = 164.75  # MUN
WATER_Z = -11.41  # MUN e IGN
SPAN_M = 43.33  # DOC
RISE_M = 5.0  # DOC
PIER_AXES_M = (6.6, 53.05, 99.65, 146.2)  # MUN: farolas y ménsulas sobre las pilas
FACE_M = 1.63  # MUN y DOC: media pila en la cara del vano
CROWN_Z = -2.35  # FOTO: intradós en la clave
SPRING_Z = CROWN_Z - RISE_M
RIB = (0.52, 0.75)  # FOTO: ancho y canto del cuchillo
RIB_AXES_M = (-6.1, -3.05, 0.0, 3.05, 6.1)  # DOC: cinco cuchillos; separación FOTO
GIRDER_Z = (-1.55, -0.62)
RINGS_M = (2.2, 5.5, 8.1, 10.5, 12.7, 14.9)  # FOTO: seis aros por medio vano
EDGE_M = 8.5  # MUN
RAILING_Y = 8.35  # MUN
LAMP_Y = 8.75  # MUN
KERB_Y = 3.4  # MUN
PEDESTAL_M = 1.3  # FOTO
BRACKET_STEP_M = 2.06  # FOTO
ARCH_X = (150.2, 161.2)  # DOC: 11 m de luz; sitio MUN
ARCH_TOP_Z = -1.1

RADIUS = (SPAN_M**2 / 4 + RISE_M**2) / (2 * RISE_M)
CENTER = np.array([SPAN_M / 2, CROWN_Z - RADIUS])
Place = tuple[str, float, float, float, float, float]


def _arc(radius: float, count: int) -> tuple[Array, Array]:
    """Puntos (x, z) y normales del arco, de arranque a arranque."""
    half = np.arcsin(SPAN_M / 2 / RADIUS)
    turns = np.linspace(-half, half, count)
    normals = np.column_stack([np.sin(turns), np.cos(turns)])
    return CENTER + normals * radius, normals


def _along(section: Array, points: Array, normals: Array, y: float) -> Solid:
    """Barre una sección (y, alto) por el arco."""
    return sweep([np.column_stack([p[0] + n[0] * section[:, 1], y + section[:, 0], p[1] + n[1] * section[:, 1]]) for p, n in zip(points, normals)])


def _oval(width: float, height: float, sides: int = 20) -> Array:
    turns = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    signed = lambda v: np.sign(v) * np.abs(v) ** 0.72
    return np.column_stack([signed(np.cos(turns)) * width / 2, signed(np.sin(turns)) * height / 2])


def _flat(width: float, low: float, high: float) -> Array:
    return np.array([(-width / 2, low), (width / 2, low), (width / 2, high), (-width / 2, high)])


def _rib(y: float) -> list[Solid]:
    """Cuchillo tubular con pletinas y bridas atornilladas."""
    points, normals = _arc(RADIUS + RIB[1] / 2, 61)
    solids = [_along(_oval(*RIB), points, normals, y), _along(_flat(0.34, RIB[1] / 2 - 0.01, RIB[1] / 2 + 0.035), points, normals, y), _along(_flat(RIB[0] + 0.13, -0.025, 0.025), points, normals, y)]
    for k in range(4, 57, 4):
        p, n = points[k], normals[k]
        ahead = np.array([n[1], -n[0]])
        solids.append(_along(_oval(RIB[0] + 0.15, RIB[1] + 0.13), np.array([p - ahead * 0.045, p + ahead * 0.045]), np.array([n, n]), y))
        for a in np.arange(12) * np.pi / 6 + np.pi / 12:
            side, up = (RIB[0] / 2 + 0.040) * np.cos(a), (RIB[1] / 2 + 0.035) * np.sin(a)
            spot = p + n * up
            start, end = spot - ahead * 0.075, spot + ahead * 0.075
            solids.append(tube([(start[0], y + side, start[1]), (end[0], y + side, end[1])], 0.016, 6))
    return solids


def ring_radius(x: float) -> float:
    """Radio del aro tangente al cuchillo por abajo y a la viga por arriba."""
    outer, drop = RADIUS + RIB[1], GIRDER_Z[0] - CENTER[1]
    return ((SPAN_M / 2 - x) ** 2 + drop**2 - outer**2) / (2 * (outer + drop))


def _spandrel(y: float) -> list[Solid]:
    """Aros decrecientes, con sección en doble T, enlazados entre sí."""
    solids: list[Solid] = []
    for mirror in (False, True):
        place = lambda x: SPAN_M - x if mirror else x
        rows = [(x, ring_radius(x)) for x in RINGS_M]
        for x, r in rows:
            web, wide = min(0.16, r * 0.30), min(0.30, r * 0.7)
            z = GIRDER_Z[0] - r
            profile = [(r - web, -wide * 0.36), (r - web, wide * 0.36), (r - web + 0.03, wide * 0.36), (r - web + 0.03, 0.03), (r - 0.035, 0.03), (r - 0.035, wide / 2), (r, wide / 2), (r, -wide / 2), (r - 0.035, -wide / 2), (r - 0.035, -0.03), (r - web + 0.03, -0.03), (r - web + 0.03, -wide * 0.36)]
            solids.append(lathe(profile, (place(x), y, z), (0, 1, 0), 64 if r > 0.6 else 32))
            solids.append(block((place(x) - min(0.28, r * 0.6), place(x) + min(0.28, r * 0.6)), (y - 0.15, y + 0.15), (GIRDER_Z[0] - 0.03, GIRDER_Z[0] + 0.05), 0.01))
        for (xa, ra), (xb, rb) in zip(rows[:-1], rows[1:]):
            a, b = np.array([xa, GIRDER_Z[0] - ra]), np.array([xb, GIRDER_Z[0] - rb])
            way = (b - a) / np.linalg.norm(b - a)
            p, q = a + way * (ra - 0.02), b - way * (rb - 0.02)
            solids.append(tube([(place(p[0]), y, p[1]), (place(q[0]), y, q[1])], 0.055, 10))
            solids += [tube([(place(e[0]), y, e[1]), (place((e + way * s)[0]), y, (e + way * s)[1])], 0.10, 10) for e, s in ((p, 0.06), (q, -0.06))]
        x, r = rows[0]
        solids.append(tube([(place(-0.05), y, GIRDER_Z[0] - r), (place(x - r + 0.02), y, GIRDER_Z[0] - r)], 0.055, 10))
    return solids


def _bracing() -> list[Solid]:
    """Arriostramiento entre cuchillos: tubos transversales y aspas."""
    points, _ = _arc(RADIUS + RIB[1] / 2, 13)
    solids: list[Solid] = []
    for left, right in zip(RIB_AXES_M[:-1], RIB_AXES_M[1:]):
        for k, (x, z) in enumerate(points[1:-1]):
            solids.append(tube([(x, left, z), (x, right, z)], 0.05, 8))
            if k < 10:
                nx, nz = points[k + 2]
                solids += [tube([(x, left, z), (nx, right, nz)], 0.028, 6), tube([(x, right, z), (nx, left, nz)], 0.028, 6)]
        for x in (RINGS_M[0], RINGS_M[1], RINGS_M[2]):
            r = ring_radius(x)
            for px in (x, SPAN_M - x):
                top, low = GIRDER_Z[0] - 0.12, GIRDER_Z[0] - 2 * r + 0.10
                solids += [tube([(px, left, top), (px, right, low)], 0.028, 6), tube([(px, right, top), (px, left, low)], 0.028, 6)]
    return solids


def span() -> list[Part]:
    """Un vano de hierro, con X=0 en la cara de la pila."""
    ribs = [s for y in RIB_AXES_M for s in _rib(y)]
    rings = [s for y in RIB_AXES_M for s in _spandrel(y)]
    return [part("Cuchillos", "HierroGris", *ribs), part("Aros", "HierroGris", *rings), part("Aspas", "HierroGris", *_bracing())]


def _girder(y: float, low: float, high: float) -> list[Solid]:
    z0, z1 = GIRDER_Z
    solids = [block((low, high), (y - 0.02, y + 0.02), (z0, z1)), block((low, high), (y - 0.17, y + 0.17), (z0, z0 + 0.035)), block((low, high), (y - 0.17, y + 0.17), (z1 - 0.035, z1))]
    if abs(y) > 5:
        solids += [block((x - 0.012, x + 0.012), (y - 0.13, y + 0.13), (z0 + 0.035, z1 - 0.035)) for x in np.arange(low + 1.0, high, BRACKET_STEP_M / 2)]
    return solids


def _brackets(low: float, high: float) -> list[Solid]:
    """Ménsulas del vuelo de la acera, de canto decreciente."""
    solids: list[Solid] = []
    inner, outer = RIB_AXES_M[-1], EDGE_M - 0.2
    for x in np.arange(low + 1.0, high - 0.5, BRACKET_STEP_M):
        for side in (-1, 1):
            for wide, rows in ((0.022, ((inner, -1.42, -0.42), (outer, -0.72, -0.42))), (0.16, ((inner, -1.45, -1.42), (outer, -0.75, -0.72)))):
                solids.append(sweep([np.array([(x - wide / 2, side * y, a), (x + wide / 2, side * y, a), (x + wide / 2, side * y, b), (x - wide / 2, side * y, b)]) for y, a, b in rows]))
    return solids


def deck() -> list[Part]:
    """Vigas, losa, vuelos, imposta, bordillos y balconcillos de las farolas, de punta a punta."""
    low, high = PIER_AXES_M[0] + FACE_M, PIER_AXES_M[-1] - FACE_M
    steel = [s for y in RIB_AXES_M for s in _girder(y, low, high)] + _brackets(low, high)
    steel += [block((x - 0.05, x + 0.05), (RIB_AXES_M[0], RIB_AXES_M[-1]), (-0.95, -0.42)) for x in np.arange(low + 1.0, high, BRACKET_STEP_M * 2)]
    slab = [block((0.0, LENGTH_M), (-EDGE_M + 0.15, EDGE_M - 0.15), (-0.45, -0.03))]
    fascia, kerbs, corbels = [], [], []
    for side in (-1, 1):
        flip = lambda a, b: tuple(sorted((side * a, side * b)))
        fascia += [block((0.0, LENGTH_M), flip(EDGE_M - 0.18, EDGE_M), (-0.58, 0.10)), block((0.0, LENGTH_M), flip(EDGE_M - 0.30, EDGE_M + 0.05), (0.10, 0.17), 0.015), block((0.0, LENGTH_M), flip(EDGE_M - 0.18, EDGE_M + 0.04), (-0.62, -0.52), 0.015)]
        kerbs.append(block((1.5, LENGTH_M - 1.5), flip(KERB_Y - 0.02, KERB_Y + 0.14), (-0.1, 0.13), 0.01))
        for x in PIER_AXES_M:
            fascia += [block((x - 0.80, x + 0.80), flip(EDGE_M - 0.10, EDGE_M + 0.72), (-0.45, 0.12), 0.02), block((x - 0.85, x + 0.85), flip(EDGE_M - 0.10, EDGE_M + 0.77), (0.10, 0.18), 0.02)]
            corbels += [block((x - w, x + w), flip(EDGE_M - 1.2, EDGE_M + d), z, 0.03) for w, d, z in ((0.62, 0.52, (-0.72, -0.44)), (0.48, 0.28, (-1.0, -0.70)), (0.36, 0.05, (-1.3, -0.98)))]
    return [part("Vigas", "HierroGris", *steel), part("Losa", "Tablero", *slab, *fascia), part("Bordillo", "Granito", *kerbs), part("Mensulas", "Sillar", *corbels)]


def _stadium(half: float, straight: float, z: float, steps: int = 14) -> Array:
    """Planta de la pila: rectángulo con los extremos en semicírculo."""
    turns = np.linspace(0, np.pi, steps)
    end = np.column_stack([half * np.cos(turns), straight + half * np.sin(turns)])
    return np.column_stack([np.vstack([end, -end]), np.full(2 * steps, z)])


def pier() -> list[Part]:
    """Pila de sillería: fuste con cornisa, tajamares abovedados y zócalo en talud. X=0 en su eje."""
    reach = 6.6
    base = sweep([_stadium(h, reach, z) for h, z in ((3.15, WATER_Z - 2.2), (3.05, WATER_Z + 0.35), (2.80, WATER_Z + 0.45), (2.72, WATER_Z + 0.95), (2.60, WATER_Z + 1.0), (2.20, -8.4), (2.28, -8.35), (2.28, -8.1), (2.12, -8.05))])
    dome = [column([(2.12 * np.cos(a), -8.1 + 1.95 * np.sin(a)) for a in np.linspace(0, np.pi / 2 - 0.02, 12)], (0, side * reach, 0), 32) for side in (-1, 1)]
    f = FACE_M
    shaft = sweep([np.array([(-h, -7.5), (h, -7.5), (h, 7.5), (-h, 7.5)]) @ np.eye(2, 3) + [0, 0, z] for h, z in ((2.12, -8.3), (2.05, SPRING_Z - 0.05), (f, SPRING_Z + 0.95), (f, -1.95))])
    cornice = [block((-f - d, f + d), (-7.5 - d, 7.5 + d), z, 0.03) for d, z in ((0.10, (-2.02, -1.90)), (0.24, (-1.90, -1.68)), (0.06, (-1.68, -0.45)))]
    random = np.random.default_rng(7)
    rocks = [pebble((side * random.uniform(2.6, 3.7), y, WATER_Z + random.uniform(-0.25, 0.02)), (random.uniform(0.5, 0.9), random.uniform(0.5, 1.0), random.uniform(0.15, 0.30)), 2.2) for side in (-1, 1) for y in np.linspace(-7, 7, 9) + random.uniform(-0.6, 0.6, 9)]
    return [part("Zocalo", "Sillar", base, *dome), part("Fuste", "Sillar", shaft, *cornice), part("Escollera", "Roca", *rocks)]


def _wall(x: tuple[float, float], half: float, low: float) -> list[Solid]:
    """Macizo de estribo con zócalo en talud y cornisa."""
    a, b = x
    ring_at = lambda d, z: np.array([(a - d, -half - d, z), (b + d, -half - d, z), (b + d, half + d, z), (a - d, half + d, z)])
    body = sweep([ring_at(0.55, low), ring_at(0.42, SPRING_Z - 1.0), ring_at(0.30, SPRING_Z - 0.9), ring_at(0.0, SPRING_Z), ring_at(0.0, -0.5)])
    return [body, *(block((a - d, b + d), (-half - d, half + d), z, 0.03) for d, z in ((0.10, (-2.02, -1.90)), (0.24, (-1.90, -1.68))))]


def triana_abutment() -> list[Part]:
    front = PIER_AXES_M[0] + FACE_M
    return [part("Estribo", "Sillar", *_wall((0.6, front - 2.6), 7.9, WATER_Z - 1.5), *_wall((front - 2.6, front), 8.05, WATER_Z - 1.5))]


def sevilla_abutment() -> list[Part]:
    """Estribo con el arco de medio punto por donde pasa el paseo del río."""
    front, (a, b), r = PIER_AXES_M[-1] - FACE_M, ARCH_X, (ARCH_X[1] - ARCH_X[0]) / 2
    spring, turns = ARCH_TOP_Z - r, np.linspace(0, np.pi, 33)
    curve = np.column_stack([(a + b) / 2 + r * np.cos(turns), spring + r * np.sin(turns)])
    outline = np.vstack([[(b + 0.05, -0.5), (b + 0.05, spring)], curve, [(a - 0.05, spring), (a - 0.05, -0.5)]])
    vault = sweep([np.column_stack([outline[:, 0], np.full(len(outline), y), outline[:, 1]]) for y in (-7.9, 7.9)])
    inner, outer = curve, np.column_stack([(a + b) / 2 + (r + 0.6) * np.cos(turns), np.minimum(spring + (r + 0.6) * np.sin(turns), -0.52)])
    rings = [sweep([np.array([(p[0], y0, p[1]), (q[0], y0, q[1]), (q[0], y1, q[1]), (p[0], y1, p[1])]) for p, q in zip(inner, outer)]) for y0, y1 in ((-7.98, -7.85), (7.85, 7.98))]
    platform = block((139.9, front + 0.1), (-7.7, 7.7), (WATER_Z - 2.2, -7.25), 0.04)
    return [part("Estribo", "Sillar", *_wall((front, a), 7.9, -13.0), *_wall((b, LENGTH_M + 0.6), 7.9, -13.0), vault, *rings, platform)]


def places() -> list[Place]:
    """Sitio de cada pieza en el puente: (pieza, x, y, z, giro en grados, escala en X)."""
    rows: list[Place] = [("PuenteTablero", 0, 0, 0, 0, 1), ("PuenteEstriboTriana", 0, 0, 0, 0, 1), ("PuenteEstriboSevilla", 0, 0, 0, 0, 1), ("CapillaCarmen", 0, 0, 0, 0, 1), ("FaroTriana", 0, 0, 0, 0, 1), ("MurosOrilla", 0, 0, 0, 0, 1)]
    rows += [("PuentePila", x, 0, 0, 0, 1) for x in PIER_AXES_M[1:3]]
    # El vano se reparte entre las caras medidas; la escala corrige diferencias de centímetros.
    rows += [("PuenteVano", a + FACE_M, 0, 0, 0, (b - a - 2 * FACE_M) / SPAN_M) for a, b in zip(PIER_AXES_M[:-1], PIER_AXES_M[1:])]
    posts = [0.0, *(x + d for x in PIER_AXES_M for d in (-PEDESTAL_M, PEDESTAL_M)), LENGTH_M]
    for side in (-1, 1):
        rows += [("FarolaPuente", x, side * LAMP_Y, 0.17, 0, 1) for x in PIER_AXES_M]
        rows += [("Pilarote", x, side * RAILING_Y, 0.17, 0, 1) for x in posts]
        for a, b in zip(posts[:-1], posts[1:]):
            count = max(1, round((b - a) / 2.2))
            step = (b - a) / count
            rows += [("BarandillaPuente", a + step * (k + 0.5), side * RAILING_Y, 0.17, 0, step / 2) for k in range(count)]
    return [(name, *(round(float(v), 4) for v in row)) for name, *row in rows]


PIECES: dict[str, Callable[[], Sequence[Part]]] = {"PuenteVano": span, "PuenteTablero": deck, "PuentePila": pier, "PuenteEstriboTriana": triana_abutment, "PuenteEstriboSevilla": sevilla_abutment}
