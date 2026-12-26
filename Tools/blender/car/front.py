"""Frontal: parrilla de lamas verticales, tomas de aire con rejilla, ala, faros y matrícula."""

import numpy as np
from mathutils import Vector

from . import body
from .layout import CENTRE_INTAKE, GRILLE, SIDE_INTAKE, smooth
from .panels import FRONT, Projector, corner_view, path_with_corners, rounded
from .parts import Array, Part, capsule, honeycomb, lathe, pair, relief, ribbon, solid, sweep, tapered

SLATS = [0.036 + 0.072 * k for k in range(6)]
LAMP_AXIS = (0.93, 0.36, 0.06)
WING = [(2.262, 0.0, 0.343), (2.245, 0.345, 0.342), (2.232, 0.400, 0.326), (2.205, 0.468, 0.243), (2.190, 0.505, 0.222), (2.140, 0.600, 0.215), (2.000, 0.780, 0.215), (1.930, 0.830, 0.228)]


def front_end(p: Projector) -> list[Part]:
    return [*_grille(), *_centre_intake(), *_side_intakes(p), *_bumper(p), *_headlights(p)]


def _mirror(outline: list) -> list:
    """Contorno (y, z) completo a partir de su mitad izquierda."""
    return [*outline, *[(-y, z) for y, z in outline[::-1]]]


def _limits(outline: list, y: float) -> tuple[float, float]:
    """Alturas a las que una vertical corta el contorno."""
    path = np.array(outline)
    return float(np.interp(y, path[: len(path) // 2, 0], path[: len(path) // 2, 1])), float(np.interp(y, path[::-1][: len(path) // 2, 0], path[::-1][: len(path) // 2, 1]))


def _nose(y: Array, z: Array) -> Array:
    return body.front_x(np.asarray(y, dtype=float), np.asarray(z, dtype=float))


def radar_center() -> tuple[float, float, float]:
    """Centro del disco de la parrilla, por delante de todas las lamas que cruza."""
    heights = np.linspace(0.585 - 0.092, 0.585 + 0.092, 20)
    return float(_nose(np.zeros(20), heights).max()) + 0.003, 0.0, 0.585


def _grille() -> list[Part]:
    parts = []
    outline = _mirror(path_with_corners(GRILLE, 0.05))
    for k, y in enumerate([-v for v in SLATS[::-1]] + SLATS):
        top, bottom = _limits(path_with_corners(GRILLE, 0.05), abs(y))
        z = np.linspace(bottom - 0.004, top + 0.004, 25)
        t = np.linspace(-1, 1, 25)
        front = _nose(np.full(25, y), z) - 0.012 - 0.024 * t**2
        turn = np.arctan2(front[12] - float(_nose(y + 0.02 * np.sign(y), z[12])) + 0.012, 0.02) * np.sign(y) * 0.5
        across, inward = np.array([np.sin(-turn), np.cos(turn), 0.0]), np.array([-np.cos(turn), np.sin(-turn), 0.0])
        section = lambda shape, x, height: np.array([x, y, height]) + np.outer(shape[:, 0], across) + np.outer(shape[:, 1], inward)
        parts.append(solid(f"Lama_{k}", "Cromo", sweep([section(capsule(0.0075, 0.010, 0.0028) + [0, 0.004], x, h) for x, h in zip(front, z)])))
        parts.append(solid(f"LamaCuerpo_{k}", "NegroBrillo", sweep([section(capsule(0.0125, 0.034, 0.003) + [0, 0.024], x, h) for x, h in zip(front, z)])))
    y = np.linspace(-0.47, 0.47, 60)
    for k, height in enumerate((0.510, 0.548, 0.586, 0.624, 0.662)):
        half = max(v for v, z in GRILLE if abs(z - height) < 0.05)
        bar = capsule(0.022, 0.0045, 0.002)
        parts.append(solid(f"Travesano_{k}", "Plastico", sweep([np.column_stack([float(_nose(v, height)) - 0.052 + bar[:, 0], np.full(len(bar), v), height + bar[:, 1]]) for v in y * half / 0.47])))
    parts.append(solid("RejillaParrilla", "Plastico", honeycomb(outline, lambda y, z: _nose(y, z) - 0.070, 0.0105, 0.0016)))
    parts.append(solid("Radar", "NegroBrillo", lathe([(0.001, 0.004), (0.050, 0.003), (0.078, 0.0), (0.090, -0.006), (0.092, -0.012), (0.088, -0.045), (0.001, -0.045)], radar_center(), (1, 0, 0), 72)))
    return parts


def _centre_intake() -> list[Part]:
    half = path_with_corners(CENTRE_INTAKE, 0.03)
    parts = [solid("RejillaCentral", "Plastico", honeycomb(_mirror(half), lambda y, z: _nose(y, z) - 0.062, 0.0105, 0.0016))]
    shape = capsule(0.034, 0.0055, 0.0024)
    for k, (z, width) in enumerate(((0.292, 0.400), (0.250, 0.430))):
        parts.append(solid(f"LamaCentral_{k}", "Plastico", sweep([np.column_stack([float(_nose(y, z)) - 0.034 + shape[:, 0], np.full(len(shape), y), z + shape[:, 1]]) for y in np.linspace(-width, width, 50)])))
    for k, y in enumerate((-0.33, -0.198, -0.066, 0.066, 0.198, 0.33)):
        parts.append(solid(f"NervioCentral_{k}", "Plastico", sweep([np.column_stack([float(_nose(y, z)) - 0.038 + shape[:, 0], y + shape[:, 1] * 0.8, np.full(len(shape), z)]) for z in np.linspace(0.200, 0.334, 12)])))
    return parts


def _side_intakes(p: Projector) -> list[Part]:
    view = corner_view(42, front=True)
    outline = [(y, z) for _, y, z in rounded(SIDE_INTAKE, 0.03)]
    hits = [p.hit(FRONT, (y, z))[0] for y in np.linspace(0.44, 0.82, 10) for z in np.linspace(0.24, 0.40, 5)]
    depth = relief(hits)
    parts = pair("RejillaLateral", "Plastico", honeycomb(outline, lambda y, z: depth(y, z) - 0.052, 0.0105, 0.0016))
    edge = float(view.u.y)
    for k, (start, end, sink) in enumerate((((0.455, 0.372), (0.800, 0.372), 0.006), ((0.480, 0.322), (0.822, 0.318), 0.020), ((0.500, 0.272), (0.832, 0.266), 0.020))):
        shape = capsule(0.040, 0.010 if k == 0 else 0.006, 0.0026)
        rows = []
        for t in np.linspace(0, 1, 40):
            y, z = np.array(start) * (1 - t) + np.array(end) * t
            place = np.array([float(depth(np.array(y), np.array(z))), y, z])
            inward = np.array([-np.cos(np.radians(20 + 40 * t)), -np.sin(np.radians(20 + 40 * t)) * edge / abs(edge), 0.0])
            rows.append(place + np.outer(sink + 0.020 + shape[:, 0], inward) + np.outer(shape[:, 1], [0, 0, 1]))
        parts += pair(f"LamaLateral_{k}", "Pintura" if k == 0 else "NegroBrillo", sweep(rows))
    post = capsule(0.034, 0.005, 0.002)
    parts += pair("MontanteLateral", "NegroBrillo", sweep([np.column_stack([float(depth(np.array(0.62), np.array(z))) - 0.042 + post[:, 0], 0.62 + post[:, 1], np.full(len(post), z)]) for z in np.linspace(0.236, 0.372, 10)]))
    return parts


def _bumper(p: Projector) -> list[Part]:
    """Ala, faldón, sensores de aparcamiento y placa de matrícula."""
    ridge = np.array([(-0.0130, -0.004), (-0.0125, 0.003), (-0.0070, 0.0085), (0.0, 0.0105), (0.0070, 0.0085), (0.0125, 0.003), (0.0130, -0.004)])
    parts = pair("Ala", "Pintura", ribbon(p.sheet, smooth(WING), ridge, 0.0, lambda t: np.clip((1 - t) / 0.10, 0.1, 1) ** 0.5))
    for k, (y, z) in enumerate(((0.300, 0.430), (0.655, 0.470))):
        place, normal = p.hit(FRONT, (y, z))
        ring = lathe([(0.0135, 0.0), (0.0132, 0.0010), (0.0118, 0.0012), (0.0112, -0.0008), (0.0100, 0.0008), (0.0010, 0.0016), (0.0010, -0.004), (0.0135, -0.004)], place, normal, 32)
        parts += pair(f"Sensor_{k}", "Pintura", ring)
    plate = capsule(0.520, 0.110, 0.008)
    face = float(_nose(0.0, 0.405)) + 0.020
    rows = [np.column_stack([np.full(len(plate), face - back), plate[:, 0] * k, 0.405 + plate[:, 1] * k]) for back, k in ((0.0, 0.992), (0.0015, 1.0), (0.0060, 1.0))]
    parts.append(solid("MatriculaDelantera", "Matricula", sweep(rows)))
    holder = capsule(0.536, 0.126, 0.012)
    parts.append(solid("PortaMatricula", "Negro", sweep([np.column_stack([np.full(len(holder), face - back), holder[:, 0] * k, 0.405 + holder[:, 1] * k]) for back, k in ((0.0035, 0.99), (0.0060, 1.0), (0.060, 1.0))])))
    return parts


def _headlights(p: Projector) -> list[Part]:
    """Bajo la lente: guía de luz diurna, proyector con su aro y tres módulos LED."""
    guide = capsule(0.0085, 0.0060, 0.0028)
    day = smooth([(2.105, 0.532, 0.580), (2.085, 0.560, 0.640), (2.050, 0.606, 0.688), (1.960, 0.655, 0.718), (1.850, 0.707, 0.737), (1.745, 0.758, 0.746)])
    parts = pair("LuzDiurna", "LuzBlanca", ribbon(p.sheet, day, guide, -0.016, tapered(0.03)))
    parts += pair("SoporteDiurna", "Cromo", ribbon(p.sheet, day, capsule(0.0170, 0.012, 0.003), -0.0265, tapered(0.03)))
    parts += _projector(p, "Principal", (0.640, 0.642), 0.040)
    for k, (low, high) in enumerate((((1.945, 0.750, 0.630), (1.905, 0.722, 0.705)), ((1.875, 0.782, 0.648), (1.835, 0.752, 0.718)), ((1.805, 0.808, 0.668), (1.770, 0.780, 0.728)))):
        path = np.linspace(low, high, 8)
        parts += pair(f"MarcoLed_{k}", "Cromo", ribbon(p.sheet, path, _channel(0.030, 0.020, 0.0035), -0.030))
        parts += pair(f"Led_{k}", "Led", ribbon(p.sheet, path[1:-1], capsule(0.017, 0.006, 0.002), -0.027))
    return parts


def _channel(width: float, depth: float, wall: float) -> Array:
    """Perfil en U abierto hacia fuera."""
    w, d = width / 2, depth / 2
    return np.array([(-w, -d), (-w, d), (-w + wall, d), (-w + wall, -d + wall), (w - wall, -d + wall), (w - wall, d), (w, d), (w, -d)])


def _projector(p: Projector, name: str, at: tuple[float, float], radius: float) -> list[Part]:
    place, _ = p.hit(FRONT, at)
    axis = Vector(LAMP_AXIS).normalized()
    center = place - axis * 0.040
    r = radius
    bezel = [(r * 1.28, -0.004), (r * 1.26, 0.004), (r * 1.18, 0.007), (r * 1.08, 0.004), (r, -0.006), (r * 0.98, -0.020), (r * 1.28, -0.022)]
    dome = [(max(r * np.sin(a), 0.0004), -0.016 + r * 0.42 * np.cos(a)) for a in np.linspace(0, np.pi / 2, 12)] + [(r * 0.98, -0.026), (0.0004, -0.026)]
    return pair(f"Aro{name}", "Cromo", lathe(bezel, center, axis, 64)) + pair(f"Lente{name}", "Lente", lathe(dome, center, axis, 64))
