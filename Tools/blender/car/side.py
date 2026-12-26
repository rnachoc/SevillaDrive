"""Lateral: retrovisores, tiradores, molduras, limpiaparabrisas, taloneras y tapa del depósito."""

import numpy as np

from . import body
from .layout import DLO, smooth
from .panels import SIDE, TOP, Projector, rounded
from .parts import Array, Part, Solid, capsule, pair, ribbon, solid, sweep, tapered

FUEL_CAP = (-1.560, 0.865, 0.076)


def side_trim(p: Projector) -> list[Part]:
    return [*liners(), *_mirrors(), *_handles(p), *_mouldings(p), *_wipers(p), *_skirts(p), *_fuel_cap(p)]


def _mirrors() -> list[Part]:
    """Carcasa con el dorso plano, cristal, intermitente y brazo."""
    turn = np.linspace(-np.pi / 2, np.pi / 2, 21)
    rows, indicator = [], []
    for t in np.linspace(0, 1, 34):
        y = 0.838 + 0.180 * t
        swell = np.clip(4 * t * (1 - t), 0, 1) ** 0.32
        height, nose = 0.004 + 0.067 * swell * (1 - 0.18 * t), 0.004 + 0.088 * swell * (1 - 0.30 * t)
        z, back = 1.022 + 0.010 * t, 0.560 - 0.045 * t
        front = np.column_stack([np.abs(np.cos(turn)) ** 0.85 * nose, np.sign(np.sin(turn)) * np.abs(np.sin(turn)) ** 0.80 * height])
        rim = np.array([(-0.006, 0.97 * height), (-0.010, 0.90 * height), (-0.010, -0.90 * height), (-0.006, -0.97 * height)])
        section = np.vstack([front, rim])
        rows.append(np.column_stack([back + section[:, 0], np.full(len(section), y), z + section[:, 1]]))
        if 0.30 < t < 0.97:
            strip = capsule(0.005, 0.007, 0.002)
            indicator.append(np.column_stack([back + nose * 0.992 + strip[:, 0], np.full(len(strip), y), z - 0.004 + strip[:, 1]]))
    parts = pair("Retrovisor", "Pintura", sweep(rows)) + pair("Intermitente", "NegroBrillo", sweep(indicator))
    glass = np.array(rounded([(0.852, 0.972), (0.990, 0.984), (1.004, 1.066), (0.862, 1.076)], 0.030))
    plane = lambda offset, k: np.column_stack([0.5485 + offset - 0.25 * (glass[:, 0] - 0.838), glass.mean(axis=0) + (glass - glass.mean(axis=0)) * k])
    parts += pair("Espejo", "Espejo", sweep([plane(0.004, 1.0), plane(-0.0005, 1.0), plane(-0.0015, 0.985)]))
    arm = [np.column_stack([x + capsule(width, height, height * 0.45)[:, 0], np.full(20, y), z + capsule(width, height, height * 0.45)[:, 1]])
           for x, y, z, width, height in ((0.640, 0.735, 0.955, 0.120, 0.036), (0.634, 0.790, 0.957, 0.105, 0.032), (0.622, 0.830, 0.962, 0.085, 0.028), (0.608, 0.880, 0.972, 0.075, 0.030), (0.600, 0.930, 0.985, 0.060, 0.024))]
    return parts + pair("Brazo", "NegroBrillo", sweep(arm))


def _handles(p: Projector) -> list[Part]:
    """Tirador en puente sobre el hundido de la puerta, con inserto cromado."""
    parts = []
    for name, x in body.HANDLES.items():
        rows, insert = [], []
        for t in np.linspace(-1, 1, 41):
            place, normal = p.hit(SIDE, (x + 0.112 * t, body.HANDLE_Z + 0.004 * (1 - t * t)))
            normal = np.array([0.0, normal.y, normal.z]) / np.hypot(normal.y, normal.z)
            up = np.array([0.0, -normal[2], normal[1]])
            lift = 0.036 * np.clip(1 - np.abs(t) ** 3.5, 0, 1) ** 0.5
            shape = capsule(0.030 - 0.010 * abs(t) ** 3, 0.014, 0.0062)
            base = np.array(place) + normal * (lift - 0.006)
            rows.append(base + np.outer(shape[:, 0], up) + np.outer(shape[:, 1], normal))
            if abs(t) < 0.86:
                line = capsule(0.0035, 0.004, 0.0012)
                insert.append(base + normal * 0.0068 + up * 0.0085 + np.outer(line[:, 0], up) + np.outer(line[:, 1], normal))
        parts += pair(f"Tirador{name}", "Pintura", sweep(rows)) + pair(f"Inserto{name}", "Cromo", sweep(insert))
    return parts


def _mouldings(p: Projector) -> list[Part]:
    """Moldura alrededor de las ventanillas y escobillas en la base de los cristales."""
    outline = rounded(DLO, [0.03, *[0.08] * 8, 0.06, 0.035, 0.2, 0.2])
    path = [tuple(p.hit(SIDE, point)[0]) for point in [*outline, outline[0]]]
    ridge = np.array([(-0.0060, -0.004), (-0.0058, 0.0012), (-0.0035, 0.0030), (0.0035, 0.0030), (0.0058, 0.0012), (0.0060, -0.004)])
    vertices, faces = ribbon(p.sheet, path, ridge)
    return pair("Moldura", "NegroBrillo", (vertices, faces))


def _wipers(p: Projector) -> list[Part]:
    parts = []
    for k, (pivot, elbow, start, end) in enumerate((((0.925, 0.50), (0.862, 0.18), (0.880, 0.52), (0.790, -0.10)), ((0.952, -0.02), (0.880, -0.33), (0.905, -0.03), (0.835, -0.60)))):
        lift = lambda path: [tuple(p.hit(TOP, point)[0]) for point in path]
        blade = np.array([(-0.0035, 0.001), (-0.0030, 0.010), (-0.0075, 0.013), (0.0, 0.021), (0.0075, 0.013), (0.0030, 0.010), (0.0035, 0.001)])
        for name, path, shape, height in (("Escobilla", (start, end), blade, 0.0), ("BrazoLimpia", (pivot, elbow), capsule(0.018, 0.007, 0.003), 0.024)):
            points = lift(np.linspace(*path, 30))
            parts.append(solid(f"{name}_{k}", "Negro", _strip(p, points, shape, height)))
    return parts


def _strip(p: Projector, points: list, shape: Array, lift: float) -> Solid:
    """Cinta que puede cruzar el eje del coche."""
    place = np.array(points)
    normals = np.array([tuple(p.hit(TOP, (x, y))[1]) for x, y, _ in points])
    along = np.gradient(place, axis=0)
    side = np.cross(normals, along)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    size = tapered(0.04)(np.linspace(0, 1, len(place)))
    return sweep([q + np.outer(shape[:, 0] * k, s) + np.outer(shape[:, 1] * k + lift, n) for q, s, n, k in zip(place, side, normals, size)])


def _skirts(p: Projector) -> list[Part]:
    """Labio delantero y taloneras: siguen el borde inferior de la carrocería y se afilan en las puntas."""
    blade = lambda reach: np.array([(0.007, -0.030), (0.007, reach * 0.55), (0.0035, reach - 0.004), (0.0008, reach), (-0.0018, reach - 0.001), (-0.0040, reach * 0.6), (-0.006, -0.030)])
    nose = [(float(body.front_x(np.array(y), np.array(0.19))), y, 0.172) for y in np.linspace(0.0, 0.62, 12)] + [(2.03, 0.76, 0.172), (1.93, 0.83, 0.174), (1.82, 0.88, 0.176)]
    close = lambda t: np.clip((1 - t) / 0.16, 0.05, 1) ** 0.55
    sill = [(x, float(body.sill_y(np.array(x))), 0.186) for x in np.linspace(1.055, -1.055, 60)]
    fin = [(x, float(body.sill_y(np.array(x))) + 0.004, 0.196 + 0.034 * np.clip((-0.55 - x) / 0.45, 0, 1) ** 1.5) for x in np.linspace(-0.20, -1.045, 40)]
    return [*pair("Faldon", "Carbono", ribbon(p.sheet, smooth(nose), blade(0.040), 0.0, close, soften=10)), *pair("FaldonLateral", "Carbono", ribbon(p.sheet, sill, blade(0.036), 0.0, tapered(0.05), soften=10)),
            *pair("AletaTalonera", "Carbono", ribbon(p.sheet, fin, blade(0.030), 0.0, tapered(0.10), soften=10))]


def _fuel_cap(p: Projector) -> list[Part]:
    """Tapa redonda del depósito, solo en el lado derecho."""
    x, z, r = FUEL_CAP
    circle = [(x + r * np.cos(a), z + r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 64, endpoint=False)]
    vertices, faces, normals = p.patch(SIDE, circle, 0.0012, 0.012, 0.003)
    groove = ribbon(p.sheet, [tuple(p.hit(SIDE, (x + (r + 0.0018) * np.cos(a), z + (r + 0.0018) * np.sin(a)))[0]) for a in np.linspace(0, 2 * np.pi, 80)], capsule(0.0036, 0.0006, 0.0002), 0.0002)
    flip = np.array([1.0, -1.0, 1.0])
    return [Part("TapaDeposito", "Pintura", np.array([tuple(v) for v in vertices]) * flip, [f[::-1] for f in faces], np.array([tuple(n) for n in normals]) * flip),
            Part("JuntaDeposito", "Junta", groove[0] * flip, [f[::-1] for f in groove[1]])]


def liners() -> list[Part]:
    """Interior de los pasos de rueda."""
    parts = []
    turns = np.linspace(-0.40, np.pi + 0.40, 60)
    for axle, name in ((body.AXLE_X, "Delantero"), (-body.AXLE_X, "Trasero")):
        rows = [(0.500, 0.0), (0.500, 0.300), (0.520, 0.355), (0.560, 0.372), (0.870, 0.372)]
        points = np.array([(axle + r * np.cos(a), y, body.WHEEL_RADIUS + r * np.sin(a)) for y, r in rows for a in turns])
        size = len(turns)
        faces = [(k * size + i, k * size + i + 1, (k + 1) * size + i + 1, (k + 1) * size + i) for k in range(len(rows) - 1) for i in range(size - 1)]
        inward = np.array([(0.0, 0.3, 0.0) if n < size else (axle - x, 0.15, body.WHEEL_RADIUS - z) for n, (x, _, z) in enumerate(points)])
        inward /= np.linalg.norm(inward, axis=1, keepdims=True)
        flip = np.array([1.0, -1.0, 1.0])
        parts += [Part(f"Pase{name}_L", "Hueco", points, faces, inward), Part(f"Pase{name}_R", "Hueco", points * flip, [f[::-1] for f in faces], inward * flip)]
    return parts
