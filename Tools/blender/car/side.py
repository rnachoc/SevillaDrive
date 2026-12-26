"""Lateral: retrovisores, tiradores, molduras, limpiaparabrisas, taloneras y tapa del depósito."""

import numpy as np

from . import body
from .layout import DLO, smooth
from .panels import SIDE, TOP, Projector, path_with_corners, rounded
from .parts import Array, Part, Solid, capsule, join, pair, ribbon, solid, sweep, tapered

FUEL_CAP = (-1.560, 0.865, 0.076)


def side_trim(p: Projector) -> list[Part]:
    return [*_mirrors(), *_handles(p), *_mouldings(p), *_wipers(p), *_skirts(), *_fuel_cap(p)]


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


def _skirts() -> list[Part]:
    """Talonera: labio con canto vivo que se ensancha hacia la rueda trasera."""
    rows = []
    for x in np.linspace(1.03, -1.03, 70):
        edge = float(body.sill_y(np.array(x)))
        ease = min(1.0, (1.03 - abs(x)) / 0.10 + 0.10) ** 0.6
        reach = (0.026 + 0.016 * np.clip((0.4 - x) / 1.4, 0, 1)) * ease
        rise = 0.022 * np.clip((-0.62 - x) / 0.38, 0, 1) ** 2 * ease
        shape = ((-0.110, 0.196), (-0.012, 0.196), (0.004, 0.189), (reach - 0.006, 0.172 + rise), (reach, 0.170 + rise), (reach + 0.0015, 0.164 + rise), (reach - 0.003, 0.158 + rise), (0.0, 0.150), (-0.110, 0.146))
        rows.append(np.array([(x, edge + y, z) for y, z in shape]))
    return pair("FaldonLateral", "Carbono", sweep(rows))


def _fuel_cap(p: Projector) -> list[Part]:
    """Tapa redonda del depósito, solo en el lado derecho."""
    x, z, r = FUEL_CAP
    circle = [(x + r * np.cos(a), z + r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 64, endpoint=False)]
    vertices, faces, normals = p.patch(SIDE, circle, 0.0012, 0.012, 0.003)
    groove = ribbon(p.sheet, [tuple(p.hit(SIDE, (x + (r + 0.0018) * np.cos(a), z + (r + 0.0018) * np.sin(a)))[0]) for a in np.linspace(0, 2 * np.pi, 80)], capsule(0.0036, 0.0006, 0.0002), 0.0002)
    flip = np.array([1.0, -1.0, 1.0])
    return [Part("TapaDeposito", "Pintura", np.array([tuple(v) for v in vertices]) * flip, [f[::-1] for f in faces], np.array([tuple(n) for n in normals]) * flip),
            Part("JuntaDeposito", "Junta", groove[0] * flip, [f[::-1] for f in groove[1]])]
