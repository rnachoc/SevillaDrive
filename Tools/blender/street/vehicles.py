"""Coches de tráfico genéricos, sin marcas ni modelos reales. X hacia delante, Z arriba y el origen en el suelo, entre los dos ejes; en metros."""

from collections.abc import Callable, Sequence
from typing import NamedTuple

import numpy as np

from car.body import Curve, smooth_curve
from car.parts import Array, Part, Solid, capsule, join, lathe, pebble, sweep

from .shapes import block, part

TOP, RAIL, GLASS, SHOULDER, SIDE, FLOOR = 9, 4, 6, 3, 12, 3
CAP_RINGS = 9
SEAM_M = 0.007
ARCH_GAP_M = 0.055


class Shape(NamedTuple):
    """Medidas de un coche. `roof` es la línea del techo de atrás hacia delante: (x, altura)."""

    front: float
    rear: float
    base: float
    width: float
    wheel: float
    sill: float
    belt: tuple[tuple[float, float], ...]
    roof: tuple[tuple[float, float], ...]
    # Mitad del ancho del techo.
    top: float
    # Tramo de techo entre parabrisas y luneta, y lunas laterales entre montantes.
    cabin: tuple[float, float, float, float]
    windows: tuple[tuple[float, float], ...]
    doors: tuple[float, ...]
    nose: float
    tail: float
    # Altura de faros y pilotos: (desde, hasta).
    lamps: tuple[tuple[float, float], tuple[float, float]]
    clad: float = 0.0
    round_front: float = 0.26
    round_rear: float = 0.18


HATCH = Shape(2.04, -2.00, 2.55, 1.77, 0.31, 0.20, ((-2.0, 0.98), (0.0, 0.93), (1.0, 0.90)),
              ((-2.00, 0.97), (-1.93, 1.08), (-1.70, 1.35), (-1.40, 1.425), (-0.8, 1.462), (-0.1, 1.455), (0.32, 1.375), (1.02, 1.00), (1.25, 0.945), (1.70, 0.85), (2.04, 0.70)), 0.585,
              (-1.90, -1.52, 0.20, 1.02), ((-1.45, -0.93), (-0.86, 0.02), (0.09, 0.80)), (-1.02, -0.03, 0.88), 0.13, 0.07, ((0.62, 0.77), (0.80, 1.02)))
SALOON = Shape(2.32, -2.34, 2.76, 1.83, 0.325, 0.19, ((-2.34, 1.00), (0.0, 0.94), (1.2, 0.90)),
               ((-2.34, 0.96), (-2.24, 1.04), (-1.80, 1.075), (-1.05, 1.34), (-0.60, 1.42), (-0.1, 1.44), (0.30, 1.40), (1.05, 1.00), (1.35, 0.95), (1.95, 0.85), (2.32, 0.68)), 0.575,
               (-1.72, -1.00, 0.24, 1.05), ((-1.30, -0.98), (-0.91, 0.00), (0.07, 0.84)), (-1.05, -0.03, 0.96), 0.15, 0.10, ((0.60, 0.75), (0.76, 0.94)))
SUV = Shape(2.18, -2.18, 2.66, 1.86, 0.355, 0.27, ((-2.18, 1.13), (0.0, 1.07), (1.1, 1.04)),
            ((-2.18, 1.10), (-2.10, 1.25), (-1.88, 1.52), (-1.55, 1.60), (-0.9, 1.655), (-0.1, 1.645), (0.30, 1.56), (0.98, 1.16), (1.25, 1.09), (1.85, 1.00), (2.18, 0.82)), 0.60,
            (-2.06, -1.70, 0.20, 0.98), ((-1.62, -1.02), (-0.95, 0.00), (0.07, 0.78)), (-1.10, -0.03, 0.90), 0.12, 0.06, ((0.78, 0.92), (0.88, 1.12)), 0.17)
VAN = Shape(2.42, -2.42, 3.05, 1.96, 0.335, 0.24, ((-2.42, 1.16), (0.5, 1.13), (1.6, 1.10)),
            ((-2.42, 1.78), (-2.36, 1.90), (-2.10, 1.955), (-1.0, 1.97), (0.45, 1.95), (0.80, 1.86), (1.62, 1.24), (1.85, 1.13), (2.20, 1.02), (2.42, 0.84)), 0.80,
            (-2.42, -2.42, 0.72, 1.60), ((0.42, 1.30),), (-0.62, 0.34, 1.38), 0.13, 0.03, ((0.74, 0.94), (0.86, 1.24)), 0.13, 0.24, 0.08)
CARS = {"Compacto": HATCH, "Berlina": SALOON, "Todocamino": SUV, "Furgoneta": VAN}


class Body(NamedTuple):
    """Rejilla de media carrocería, con la columna 0 en el eje del techo y la última en el de los bajos."""

    points: Array
    x: Array
    edges: dict[str, int]


def _smooth(t: Array | float) -> Array:
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def _stations(shape: Shape) -> Array:
    """Cortes a lo largo del coche, más juntos en los pasos de rueda y en las juntas."""
    radius = shape.wheel + ARCH_GAP_M
    axles = (shape.base / 2, -shape.base / 2)
    arch = [a + radius * np.cos(t) for a in axles for t in np.linspace(0, np.pi, 21)]
    seams = [d + s * SEAM_M / 2 for d in shape.doors for s in (-1, 1)]
    sharp = np.array([*seams, *(v for w in shape.windows for v in w), *shape.cabin])
    loose = np.array([*np.linspace(shape.rear, shape.front, 84), *arch])
    loose = loose[np.abs(loose[:, None] - sharp).min(axis=1) > 0.012]
    x = np.unique(np.round(np.concatenate([sharp, loose]), 5))
    keep = np.concatenate([[True], np.diff(x) > 0.004])
    return x[keep & (x >= shape.rear) & (x <= shape.front)]


def _underside(shape: Shape, x: Array) -> Array:
    """Borde inferior: la talonera, o el arco sobre cada rueda."""
    radius = shape.wheel + ARCH_GAP_M
    low = shape.sill + 0.06 * _smooth((x - shape.front + 0.55) / 0.55) + 0.12 * _smooth((shape.rear + 0.45 - x) / 0.45)
    for axle in (shape.base / 2, -shape.base / 2):
        low = np.maximum(low, shape.wheel + np.sqrt(np.maximum(radius**2 - (x - axle) ** 2, 0.0)) - np.where(np.abs(x - axle) < radius, 0.0, 9.0))
    return low


def front_face(shape: Shape, y: Array, z: Array) -> Array:
    """Morro: redondeado en planta y tumbado por encima del paragolpes."""
    half = shape.width / 2
    return shape.front - shape.round_front * (np.abs(y) / half) ** 2.6 - shape.nose * _smooth((z - 0.50) / 0.42) - 0.05 * _smooth((0.42 - z) / 0.25)


def rear_face(shape: Shape, y: Array, z: Array) -> Array:
    half = shape.width / 2
    lean = shape.tail * _smooth((z - 0.62) / 0.35)
    return shape.rear + shape.round_rear * (np.abs(y) / half) ** 3.2 + lean + 0.05 * _smooth((0.45 - z) / 0.22)


def body(shape: Shape) -> Body:
    x = _stations(shape)
    roof, belt = smooth_curve(shape.roof, 0.045)(x), smooth_curve(shape.belt, 0.1)(x)
    half = shape.width / 2
    peak = roof.max()
    cabin = np.clip((roof - belt) / (peak - belt), 0.0, 1.0)
    rail_y = (half - 0.13) + (shape.top - half + 0.13) * _smooth(cabin * 1.15)
    crown = 0.028 + 0.022 * cabin
    rail_z = roof - crown
    low = _underside(shape, x)
    belt = np.minimum(belt, rail_z - 0.028)
    belt_y = half - 0.062
    corner = np.minimum(0.055, 0.45 * (rail_z - belt))

    def at(y: Array | float, z: Array) -> Array:
        return np.column_stack([np.broadcast_to(y, x.shape), z])

    columns = [at(rail_y * t, roof - crown * t**2.4) for t in np.linspace(0, 1, TOP, endpoint=False)]
    lean = (belt_y - rail_y) / np.maximum(rail_z - belt, 0.02)
    a, b, c = at(rail_y, rail_z), at(rail_y + corner * 0.55, rail_z - corner * 0.25), at(rail_y + np.minimum(lean * corner, belt_y - rail_y), rail_z - corner)
    columns += [(1 - t) ** 2 * a + 2 * t * (1 - t) * b + t**2 * c for t in np.linspace(0, 1, RAIL, endpoint=False)]
    edge = at(belt_y, belt)
    bulge = lambda t: np.column_stack([0.018 * cabin * np.sin(np.pi * t), np.zeros_like(x)])
    columns += [c + (edge - c) * t + bulge(t) for t in np.linspace(0, 1, GLASS, endpoint=False)]
    flank = at(half - 0.008, belt - 0.075)
    knee = at(half - 0.012, belt - 0.012)
    columns += [(1 - t) ** 2 * edge + 2 * t * (1 - t) * knee + t**2 * flank for t in np.linspace(0, 1, SHOULDER, endpoint=False)]
    start = belt - 0.075
    for t in np.linspace(0, 1, SIDE, endpoint=False):
        z = start + (low - start) * t
        level = (z - shape.sill) / (start - shape.sill)
        crease = 0.012 * np.exp(-(((level - 0.86) / 0.07) ** 2)) - 0.020 * np.exp(-(((level - 0.55) / 0.26) ** 2))
        arch = sum(np.exp(-(((x - s * shape.base / 2) / 0.42) ** 2)) for s in (-1, 1))
        columns.append(np.column_stack([half - 0.008 + crease * (1 - arch) + 0.012 * arch * np.sin(np.pi * np.clip(level, 0, 1)) - 0.055 * np.clip(1 - level * 3.2, 0, 1) ** 2, z]))
    last = columns[-1]
    hem = np.column_stack([last[:, 0] - 0.012, low])
    columns.append(hem)
    columns += [np.column_stack([hem[:, 0] * (1 - t), low + 0.015 * t]) for t in np.linspace(0, 1, FLOOR + 1)[1:]]
    grid = np.stack(columns, axis=1)
    points = np.concatenate([np.broadcast_to(x[:, None, None], (*grid.shape[:2], 1)), grid], axis=2)
    ends = np.cumsum([TOP, RAIL, GLASS, SHOULDER, SIDE])
    return Body(_fit_ends(shape, points), x, dict(zip(("rail", "glass", "belt", "side", "hem"), ends.tolist())))


def _fit_ends(shape: Shape, points: Array) -> Array:
    """Curva los extremos de la carrocería para que acaben en el morro y en la zaga."""
    x, y, z = np.moveaxis(points, 2, 0)
    # Por debajo del capó la curva empieza pasado el arco, para no deformarlo.
    high = _smooth((z - 2 * shape.wheel - ARCH_GAP_M) / 0.16)
    reach = lambda overhang: overhang + (0.66 - overhang) * high
    arch = shape.base / 2 + shape.wheel + ARCH_GAP_M + 0.01
    front = np.clip(1 - (shape.front - x) / reach(shape.front - arch), 0, 1) ** 1.15 * (front_face(shape, y, z) - shape.front)
    rear = np.clip(1 - (x - shape.rear) / reach(-shape.rear - arch), 0, 1) ** 1.15 * (rear_face(shape, y, z) - shape.rear)
    return np.stack([x + front + rear, y, z], axis=2)


def _cap(shape: Shape, ring: Array, face: Callable[[Shape, Array, Array], Array], pole: float) -> Array:
    """Anillos hacia un punto del centro que cierran un extremo."""
    k = np.linspace(1, 0.001, CAP_RINGS)[1:, None]
    y, z = ring[None, :, 1] * k, pole + (ring[None, :, 2] - pole) * k
    return np.stack([face(shape, y, z), y, z], axis=2)


def _materials(shape: Shape, shell: Body, caps: int) -> Array:
    """Material de cada cuadro de la rejilla: filas y columnas."""
    rows, columns = shell.points.shape[0] - 1, shell.points.shape[1] - 1
    look = np.full((rows, columns), "PinturaTrafico", dtype=object)
    middle = (shell.x[:-1] + shell.x[1:]) / 2
    back, roof_back, roof_front, cowl = shape.cabin
    edge = shell.edges
    within = lambda a, b: (middle > a) & (middle < b)
    look[within(roof_front, cowl), : edge["rail"] - 1] = "LunaTrafico"
    if roof_back > back:
        look[within(back, roof_back), : edge["rail"] - 1] = "LunaTrafico"
    for a, b in shape.windows:
        look[np.ix_(within(a, b), range(edge["glass"], edge["belt"]))] = "LunaTrafico"
    if shape.windows:
        inside = within(shape.windows[0][0], shape.windows[-1][1])
        for (_, a), (b, _) in zip(shape.windows, shape.windows[1:]):
            look[np.ix_(within(a, b), range(edge["glass"], edge["belt"]))] = "Chasis"
        look[inside, edge["belt"]] = "Chasis"
    for seam in shape.doors:
        look[np.ix_(within(seam - SEAM_M, seam + SEAM_M), range(edge["belt"] + 1, edge["hem"]))] = "Chasis"
    look[:, edge["hem"] :] = "Chasis"
    if shape.clad:
        height = shell.points[:-1, :-1, 2]
        look[:, edge["side"] : edge["hem"]][(height < shape.sill + shape.clad)[:, edge["side"] : edge["hem"]]] = "Chasis"
    return look


def _shell_parts(shape: Shape) -> list[Part]:
    shell = body(shape)
    front = _cap(shape, shell.points[-1], front_face, 0.52)
    rear = _cap(shape, shell.points[0], rear_face, 0.62)
    grid = np.concatenate([rear[::-1], shell.points, front])
    look = _materials(shape, shell, CAP_RINGS)
    cap = np.full((CAP_RINGS - 1, grid.shape[1] - 1), "PinturaTrafico", dtype=object)
    skirts = [np.where(ring[..., :-1, 2] < shape.sill + 0.14 + shape.clad * 0.6, "Chasis", cap) for ring in (rear[::-1], front)]
    look = np.concatenate([skirts[0], look, skirts[1]])
    return _skin(grid, look)


def _skin(grid: Array, look: Array) -> list[Part]:
    """Las dos mitades de la chapa, una pieza por material. Son láminas abiertas: el sentido de las caras y las normales se fijan aquí."""
    rows, size = grid.shape[:2]
    left = grid.reshape(-1, 3)
    points, weld = np.unique(np.round(np.vstack([left, left * [1, -1, 1]]), 5), axis=0, return_inverse=True)
    index = np.arange(rows * size).reshape(rows, size)
    quads = np.stack([index[:-1, :-1], index[1:, :-1], index[1:, 1:], index[:-1, 1:]], axis=2).reshape(-1, 4)
    quads = weld.reshape(-1)[np.vstack([quads, quads[:, ::-1] + rows * size])]
    corners = points[quads]
    # Normal de cada vértice: suma de las de sus caras, que ya pesan por su área.
    face = np.cross(corners[:, 2] - corners[:, 0], corners[:, 3] - corners[:, 1])
    normals = np.zeros_like(points)
    for k in range(4):
        np.add.at(normals, quads[:, k], face)
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
    names = np.tile(look.reshape(-1), 2)
    parts = []
    for name in dict.fromkeys(names.tolist()):
        used, local = np.unique(quads[names == name], return_inverse=True)
        faces = [tuple(dict.fromkeys(f)) for f in local.reshape(-1, 4).tolist() if len(set(f)) > 2]
        parts.append(Part(f"Carroceria{name}", name, points[used], faces, normals[used]))
    return parts


def patch(outline: Array, face: Callable[[Array, Array], Array], lift: float, out: float, steps: int = 6) -> Solid:
    """Placa fina de contorno convexo (y, z) pegada a un extremo del coche; `out` es +1 en el morro y −1 en la zaga."""
    middle = outline.mean(axis=0)
    rings = [middle + (outline - middle) * k for k in np.linspace(1, 0.05, steps)]
    place = lambda ring, away: np.column_stack([face(ring[:, 0], ring[:, 1]) + out * away, ring])
    return sweep([place(rings[0], -0.02), *(place(r, lift * (0.55 if k == 0 else 1.0)) for k, r in enumerate(rings))])


def _outline(y: tuple[float, float], z: tuple[float, float], corner: float, slant: float = 0.0) -> Array:
    """Rectángulo redondeado, con el lado de fuera más alto."""
    shape = capsule(y[1] - y[0], z[1] - z[0], corner) + ((y[0] + y[1]) / 2, (z[0] + z[1]) / 2)
    shape[:, 1] += slant * (shape[:, 0] - y[0]) / (y[1] - y[0])
    return shape


def _both(name: str, material: str, *solids: Solid) -> Part:
    mirrored = [(np.asarray(v) * [1, -1, 1], [f[::-1] for f in faces]) for v, faces in solids]
    return Part(name, material, *join([*solids, *mirrored]))


def _ends(shape: Shape) -> list[Part]:
    """Faros, pilotos, calandra, paragolpes y placas sin texto."""
    half = shape.width / 2
    front, rear = (lambda y, z: front_face(shape, y, z)), (lambda y, z: rear_face(shape, y, z))
    (f0, f1), (r0, r1) = shape.lamps
    wide = half - 0.05
    lens, strip = _outline((wide - 0.40, wide), (f0, f1 - 0.03), 0.028, 0.03), _outline((wide - 0.36, wide - 0.03), (f0 + 0.005, f0 + 0.035), 0.012, 0.028)
    back = _outline((wide - 0.27, wide), (r0, r1), 0.03, 0.0)
    middle = (r0 + r1) / 2
    lower = shape.sill + 0.10
    return [
        _both("Faros", "Chasis", patch(lens, front, 0.004, 1.0)),
        _both("Luces", "LuzCruce", patch(strip, front, 0.009, 1.0), patch(_outline((wide - 0.27, wide - 0.14), (f0 + 0.045, f1 - 0.03), 0.03, 0.01), front, 0.009, 1.0)),
        _both("Pilotos", "PilotoTrafico", patch(back, rear, 0.010, -1.0)),
        _both("Marcha", "SenalBlanca", patch(_outline((wide - 0.24, wide - 0.10), (middle - 0.018, middle + 0.018), 0.01), rear, 0.014, -1.0)),
        part("Calandra", "Chasis", patch(_outline((-0.40, 0.40), (f0 + 0.03, f1 - 0.045), 0.03), front, 0.004, 1.0), patch(_outline((-0.55, 0.55), (lower, lower + 0.16), 0.05), front, 0.005, 1.0),
             *(patch(_outline((s * 0.70 - 0.09, s * 0.70 + 0.09), (lower + 0.04, lower + 0.13), 0.03), front, 0.005, 1.0) for s in (-1, 1))),
        part("Liston", "Galvanizado", patch(_outline((-0.40, 0.40), (f1 - 0.052, f1 - 0.040), 0.005), front, 0.009, 1.0)),
        part("Placas", "SenalBlanca", patch(_outline((-0.26, 0.26), (lower + 0.10, lower + 0.21), 0.01), front, 0.014, 1.0), patch(_outline((-0.26, 0.26), (r0 - 0.16, r0 - 0.05), 0.01), rear, 0.012, -1.0)),
        part("Difusor", "Chasis", patch(_outline((-0.62, 0.62), (shape.sill + 0.14, shape.sill + 0.25), 0.04), rear, 0.006, -1.0)),
    ]


def _side_details(shape: Shape) -> list[Part]:
    """Retrovisores, tiradores, limpiaparabrisas y forro de los pasos de rueda."""
    half = shape.width / 2
    belt = smooth_curve(shape.belt, 0.1)
    mirror_x = shape.windows[-1][1] - 0.02
    z = float(belt(mirror_x))
    housing = pebble((mirror_x + 0.03, half + 0.085, z + 0.085), (0.075, 0.095, 0.068), 3.0)
    stalk = block((mirror_x - 0.03, mirror_x + 0.05), (half - 0.10, half + 0.05), (z + 0.005, z + 0.04), 0.008)
    glass = pebble((mirror_x - 0.035, half + 0.085, z + 0.085), (0.016, 0.082, 0.055), 4.0)
    handles = [sweep([np.column_stack([np.full(12, x), half - 0.004 + 0.016 * np.sin(t), float(belt(x)) - 0.135 + 0.014 * np.cos(t)]) for x, t in ((x0 + s, np.linspace(0, 2 * np.pi, 12, endpoint=False)) for s in (0.0, 0.18))])
               for x0 in (d + 0.07 for d in shape.doors[:-1])]
    radius = shape.wheel + ARCH_GAP_M + 0.004
    turns = np.linspace(-0.35, np.pi + 0.35, 25)
    liners = []
    for axle in (shape.base / 2, -shape.base / 2):
        arc = lambda r, y: np.column_stack([axle + r * np.cos(turns), np.full(25, y), shape.wheel + r * np.sin(turns)])
        liners.append(sweep([np.vstack([arc(radius + 0.02, y), arc(radius, y)[::-1]]) for y in (half - 0.09, half - 0.36)]))
        liners.append(sweep([np.vstack([arc(radius + 0.02, y), [[axle, y, shape.wheel - 0.1]]]) for y in (half - 0.36, half - 0.34)]))
    if shape.clad:
        # Aletín de plástico alrededor de cada rueda.
        turns = np.linspace(-0.12, np.pi + 0.12, 25)
        for axle in (shape.base / 2, -shape.base / 2):
            rows = [(radius - 0.006, -0.05), (radius - 0.004, 0.012), (radius + 0.012, 0.020), (radius + 0.058, 0.014), (radius + 0.070, -0.012), (radius + 0.070, -0.05)]
            liners.append(sweep([np.array([(axle + r * np.cos(t), half + out, shape.wheel + r * np.sin(t)) for r, out in rows]) for t in turns]))
    return [_both("Retrovisores", "PinturaTrafico", housing), _both("Espejos", "LunaTrafico", glass), _both("Soportes", "Chasis", stalk), _both("Tiradores", "PinturaTrafico", *handles), _both("Pasos", "Chasis", *liners)]


def car(shape: Shape) -> list[Part]:
    return [*_shell_parts(shape), *_ends(shape), *_side_details(shape)]


def taxi() -> list[Part]:
    """Berlina blanca con la franja diagonal amarilla de los taxis de Sevilla y el módulo del techo."""
    shape = SALOON
    half, belt = shape.width / 2, smooth_curve(shape.belt, 0.1)
    shell = body(shape)
    side = shell.points[:, shell.edges["side"] : shell.edges["hem"]]
    bands = []
    # La franja sube hacia delante por la puerta delantera, pegada a la chapa.
    for x0, x1 in ((0.12, 0.40),):
        rows = []
        for k in np.linspace(0, 1, side.shape[1] - 3):
            column = 1 + int(round(k * (side.shape[1] - 4)))
            xs = np.linspace(x0, x1, 7) + 0.42 * (1 - k)
            line = side[:, column]
            rows.append(np.column_stack([xs, np.interp(xs, line[:, 0], line[:, 1]) + 0.004, np.interp(xs, line[:, 0], line[:, 2])]))
        bands.append(sweep([np.vstack([r, (r - (0, 0.012, 0))[::-1]]) for r in rows]))
    sign = block((-0.12, 0.10), (-0.28, 0.28), (1.432, 1.545), 0.02)
    lamp = block((0.03, 0.115), (-0.045, 0.045), (1.545, 1.60), 0.015)
    return [*car(shape), _both("Franja", "ChapaAmarilla", *bands), part("Modulo", "SenalBlanca", sign), part("Libre", "LuzTaxi", lamp)]


BUS_LENGTH, BUS_WIDTH, BUS_HEIGHT, BUS_FRONT, BUS_REAR, BUS_WHEEL = 12.0, 2.55, 3.05, 5.65, -6.35, 0.48
BUS_AXLES = (2.95, -2.95)


def bus() -> list[Part]:
    """Autobús urbano de dos puertas, rojo y blanco, sin rótulos."""
    half = BUS_WIDTH / 2
    corner = lambda inset, x, low: np.column_stack([np.full(4 * 12, x), *(capsule(BUS_WIDTH - 2 * inset, BUS_HEIGHT - low - inset, 0.16 if inset < 0.1 else 0.10, 12) + (0.0, (BUS_HEIGHT - inset + low) / 2)).T])
    ends = [(BUS_REAR, 0.10), (BUS_REAR + 0.05, 0.03), (BUS_REAR + 0.16, 0.0), (BUS_FRONT - 0.30, 0.0), (BUS_FRONT - 0.10, 0.035), (BUS_FRONT, 0.12)]
    white = sweep([corner(i, x, 0.98) for x, i in ends])
    red = sweep([np.column_stack([np.full(4 * 5, x), *(capsule(BUS_WIDTH + 0.012 - 2 * i, 0.80, 0.03, 5) + (0.0, 0.70)).T]) for x, i in ((ends[0][0] - 0.006, ends[0][1]), *ends[1:-1], (ends[-1][0] + 0.006, ends[-1][1]))])
    glass, frames, doors = [], [], []
    for s in (-1, 1):
        y = (half + 0.004, half - 0.03) if s > 0 else (-half + 0.03, -half - 0.004)
        low, high = min(y), max(y)
        glass.append(block((BUS_REAR + 0.55, BUS_FRONT - 0.42), (low, high), (1.30, 2.52), 0.02))
        frames += [block((x - 0.025, x + 0.025), (low - 0.004, high + 0.004), (1.30, 2.52), 0.004) for x in np.arange(BUS_REAR + 1.9, BUS_FRONT - 0.6, 1.38)]
    for x in (BUS_FRONT - 1.75, -0.10):
        doors += [block((x + k * 0.62, x + k * 0.62 + 0.60), (-half - 0.012, -half + 0.03), (0.42, 2.50), 0.02) for k in (0, 1)]
        frames += [block((x + k * 0.62 - 0.02, x + k * 0.62 + 0.02), (-half - 0.018, -half + 0.03), (0.40, 2.54), 0.004) for k in (0, 1, 2)]
    face = lambda y, z: BUS_FRONT + 0.004 + 0 * y
    back = lambda y, z: BUS_REAR - 0.004 + 0 * y
    wells = []
    for axle in BUS_AXLES:
        turns = np.linspace(0, np.pi, 21)
        ring = np.column_stack([axle + 0.60 * np.cos(turns), 0.46 + 0.60 * np.sin(turns)])
        ring = np.vstack([ring, [[axle - 0.60, 0.28], [axle + 0.60, 0.28]]])
        wells += [sweep([np.column_stack([ring[:, 0], np.full(len(ring), y), ring[:, 1]]) for y in ys]) for ys in ((-half - 0.006, -half + 0.34), (half - 0.34, half + 0.006))]
    unit = block((-2.6, 0.6), (-0.85, 0.85), (3.0, 3.22), 0.06)
    arms = [pebble((BUS_FRONT + 0.16, s * (half + 0.12), 2.18), (0.06, 0.10, 0.20), 3.0) for s in (-1, 1)] + [block((BUS_FRONT - 0.20, BUS_FRONT + 0.16), (s * (half + 0.10) - 0.02, s * (half + 0.10) + 0.02), (2.40, 2.44), 0.006) for s in (-1, 1)]
    lamp = lambda y, z: patch(_outline(y, z, 0.04), face, 0.012, 1.0)
    tail = lambda y, z: patch(_outline(y, z, 0.03), back, 0.012, -1.0)
    return [part("Caja", "SenalBlanca", white, unit), part("Faldon", "RojoBus", red), part("Lunas", "LunaTrafico", *glass, *doors, patch(_outline((-half + 0.15, half - 0.15), (1.14, 2.52), 0.10), face, 0.010, 1.0), patch(_outline((-0.95, 0.95), (1.75, 2.45), 0.08), back, 0.010, -1.0)),
            part("Marcos", "Chasis", *frames, *wells, *arms, patch(_outline((-1.0, 1.0), (0.42, 0.58), 0.05), face, 0.010, 1.0), patch(_outline((-0.8, 0.8), (0.95, 1.45), 0.05), back, 0.010, -1.0)),
            part("Destino", "LuzTaxi", patch(_outline((-0.70, 0.70), (2.60, 2.82), 0.02), face, 0.012, 1.0)),
            _both("Luces", "LuzCruce", lamp((0.72, 1.04), (0.66, 0.82))), _both("Pilotos", "PilotoTrafico", tail((0.98, 1.16), (0.75, 1.30))), part("Placas", "SenalBlanca", tail((-0.26, 0.26), (0.62, 0.73)))]


def wheel(radius: float, width: float, rim: float, spokes: int) -> list[Part]:
    """Rueda centrada en el buje, con la cara vista hacia +Y."""
    w, axis = width / 2, (0, 1, 0)
    grooves = [(radius - d, y) for y0 in (-0.5, 0.0, 0.5) for d, y in ((0.0, y0 * w - 0.008), (0.008, y0 * w - 0.006), (0.008, y0 * w + 0.006), (0.0, y0 * w + 0.008))]
    tyre = lathe([(rim, -w + 0.015), (rim + 0.02, -w), (radius - 0.03, -w + 0.004), (radius - 0.006, -w + 0.022), *grooves, (radius - 0.006, w - 0.022), (radius - 0.03, w - 0.004), (rim + 0.02, w), (rim, w - 0.015)], (0, 0, 0), axis, 40)
    hoop = lathe([(rim + 0.006, w - 0.018), (rim + 0.006, w - 0.006), (rim - 0.012, w - 0.008), (rim - 0.022, w - 0.035), (rim - 0.030, -w + 0.03), (rim - 0.018, -w + 0.03)], (0, 0, 0), axis, 40)
    hub = lathe([(0.0, w - 0.045), (rim * 0.24, w - 0.048), (rim * 0.28, w - 0.075), (rim * 0.28, 0.0), (0.0, 0.0)], (0, 0, 0), axis, 24)
    arms = []
    for k in range(spokes):
        a = 2 * np.pi * k / spokes
        out, across = np.array([np.sin(a), 0, np.cos(a)]), np.array([np.cos(a), 0, -np.sin(a)])
        rows = [out * r + across * s * h + np.array([0, y, 0]) for r, h, y in ((rim * 0.2, rim * 0.13, w - 0.055), (rim * 0.6, rim * 0.10, w - 0.040), (rim * 0.99, rim * 0.15, w - 0.022)) for s in (-1, 1)]
        arms.append(sweep([np.array([rows[2 * i], rows[2 * i + 1], rows[2 * i + 1] - (0, 0.03, 0), rows[2 * i] - (0, 0.03, 0)]) for i in range(3)]))
    disc = lathe([(rim * 0.3, 0.012), (rim * 0.80, 0.012), (rim * 0.80, -0.012), (rim * 0.3, -0.012)], (0, 0, 0), axis, 32)
    return [part("Cubierta", "Goma", tyre), part("Llanta", "LlantaTrafico", hoop, hub, *arms), part("Disco", "Galvanizado", disc)]


PIECES: dict[str, Callable[[], list[Part]]] = {
    **{f"Coche{name}": (lambda shape=shape: car(shape)) for name, shape in CARS.items()}, "CocheTaxi": taxi, "Autobus": bus,
    "RuedaTrafico": lambda: wheel(TYRE_RADIUS, 0.205, 0.215, 7), "RuedaAutobus": lambda: wheel(BUS_WHEEL, 0.29, 0.29, 10),
}


TYRE_RADIUS = 0.325


def sizes() -> dict[str, dict[str, float | bool | str]]:
    """Medidas que usa la simulación, en centímetros."""
    def row(front: float, rear: float, axles: tuple[float, float], width: float, height: float, wheel: float, weight: float, name: str) -> dict:
        return {"length": (front - rear) * 100, "overhang": (front - axles[0]) * 100, "base": (axles[0] - axles[1]) * 100, "width": width * 100, "height": height * 100, "wheel": wheel * 100, "weight": weight, "wheel_mesh": name,
                "wheel_scale": wheel / (TYRE_RADIUS if name == "RuedaTrafico" else BUS_WHEEL)}

    result = {f"Coche{name}": row(s.front, s.rear, (s.base / 2, -s.base / 2), s.width, max(z for _, z in s.roof), s.wheel, weight, "RuedaTrafico") for (name, s), weight in zip(CARS.items(), (1.0, 0.7, 0.9, 0.35))}
    return result | {"CocheTaxi": result["CocheBerlina"] | {"weight": 0.45}, "Autobus": row(BUS_FRONT, BUS_REAR, BUS_AXLES, BUS_WIDTH, BUS_HEIGHT, BUS_WHEEL, 0.14, "RuedaAutobus")}
