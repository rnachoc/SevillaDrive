"""Cristales, luces, tomas de aire, alerón y demás piezas. Diseño propio, sin emblemas."""

from collections.abc import Callable, Sequence
from typing import NamedTuple

import numpy as np
from mathutils import Vector

from . import body
from .panels import FRONT, REAR, SIDE, TOP, MeshData, Point, Projector, View, bend, corner_view, mirrored, path_with_corners, rounded

Array = np.ndarray
FRONT_CORNER = corner_view(42, front=True)
REAR_CORNER = corner_view(42, front=False)


class Part(NamedTuple):
    name: str
    material: str
    vertices: Sequence
    faces: Sequence
    normals: Sequence | None = None


def _pair(name: str, material: str, data: MeshData) -> list[Part]:
    return [Part(f"{name}_L", material, *data), Part(f"{name}_R", material, *mirrored(data))]


def _corner(view: View, surface: Callable, points: Sequence[Point]) -> list[Point]:
    """Pasa puntos (y, z) del parachoques al plano de la vista de esquina."""
    return [(float(view.u.dot(Vector((float(surface(np.array(y), np.array(z))), y, z)))), z) for y, z in points]


def _symmetric(points: Sequence[Point]) -> list[Point]:
    """Completa un contorno (y, z) dado solo por el lado izquierdo."""
    return [*points, *[(-y, z) for y, z in reversed(points)]]


def sweep(sections: Sequence[Array]) -> tuple[Array, list[tuple[int, ...]]]:
    """Une secciones cerradas con el mismo número de puntos y tapa los extremos."""
    size = len(sections[0])
    faces = [(size * r + i, size * r + (i + 1) % size, size * (r + 1) + (i + 1) % size, size * (r + 1) + i)
             for r in range(len(sections) - 1) for i in range(size)]
    faces += [tuple(range(size)), tuple(range(size * (len(sections) - 1), size * len(sections)))]
    return np.vstack(sections), faces


def pebble(center: Sequence[float], size: Sequence[float], power: float = 2.6) -> tuple[Array, list[tuple[int, ...]]]:
    """Volumen redondeado (superelipsoide) para retrovisores y tiradores."""
    signed = lambda v: np.sign(v) * np.abs(v) ** (2 / power)
    rings = []
    for a in np.linspace(-np.pi / 2 + 0.02, np.pi / 2 - 0.02, 20):
        b = np.linspace(0, 2 * np.pi, 32, endpoint=False)
        unit = np.column_stack([np.full(32, signed(np.sin(a))), signed(np.cos(a)) * signed(np.cos(b)), signed(np.cos(a)) * signed(np.sin(b))])
        rings.append(unit * size + center)
    return sweep(rings)


def glass(p: Projector) -> list[Part]:
    screen = [(0.865, 0.30), (0.815, 0.615), (0.55, 0.575), (0.235, 0.535), (0.205, 0.30)]
    rear = [(-0.990, 0.30), (-1.015, 0.505), (-1.35, 0.545), (-1.625, 0.575), (-1.675, 0.30)]
    parts = [Part(name, "Cristal", *p.patch(TOP, rounded(shape + [(x, -y) for x, y in reversed(shape)], 0.05), 0.0015))
             for name, shape in (("Parabrisas", screen), ("Luneta", rear))]

    at = lambda curve, x: float(curve(np.array(x)))
    low = lambda x: at(body.belt_z, x) + 0.022
    high = lambda x: at(body.rail_z, x) - 0.050
    top = [(x, high(x)) for x in np.linspace(0.60, -1.08, 26)]
    outline = [(0.735, low(0.735)), *top, (-1.235, high(-1.20) - 0.045), (-1.29, low(-1.29) + 0.055), (-1.25, low(-1.25))]
    outline += [(x, low(x)) for x in np.linspace(-1.1, 0.6, 14)]
    parts += _pair("Ventanillas", "Cristal", p.patch(SIDE, outline, 0.0015))
    parts += _pair("Marco", "Negro", p.line(SIDE, [*outline, outline[0]], 0.012, 0.0024))
    for name, foot, head, width in (("PilarB", -0.215, -0.245, 0.060), ("PilarC", -0.945, -0.985, 0.022)):
        parts += _pair(name, "Negro", p.line(SIDE, [(foot, low(foot)), (head, high(head))], width, 0.0026, 0.02))
    return parts


def seams(p: Projector) -> list[Part]:
    """Juntas de puertas, capó, maletero y tapa del depósito, y labio de los pasos de rueda."""
    belt = lambda x: float(body.belt_z(np.array(x))) + 0.015
    front_door = path_with_corners([(0.735, belt(0.735)), (0.800, 0.78), (0.815, 0.50), (0.775, 0.262), (-0.215, 0.250), (-0.215, belt(-0.215))], 0.09)
    rear_door = path_with_corners([(-0.215, 0.250), (-0.900, 0.255), (-1.010, 0.560), (-1.180, 0.765), (-1.290, 0.880), (-1.275, belt(-1.275))], 0.10)
    parts = []
    for name, path in (("PuertaDelantera", front_door), ("PuertaTrasera", rear_door)):
        parts += _pair(name, "Junta", p.line(SIDE, path))
    radius = body.ARCH_RADIUS + 0.007
    for name, axle in (("LabioDelantero", body.AXLE_X), ("LabioTrasero", -body.AXLE_X)):
        arc = [(axle + radius * np.cos(a), body.WHEEL_RADIUS + radius * np.sin(a)) for a in np.linspace(-0.36, np.pi + 0.36, 90)]
        parts += _pair(name, "Pintura", p.line(SIDE, arc, 0.018, 0.0015))
    cap = [(-1.62 + 0.078 * np.cos(a), 0.865 + 0.070 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 40)]
    parts.append(Part("TapaDeposito", "Junta", *mirrored(p.line(SIDE, cap, 0.004))))
    parts += _pair("CapoLateral", "Junta", p.line(TOP, bend([(0.98, 0.700), (1.45, 0.715), (1.90, 0.655), (2.10, 0.52)])))
    parts.append(Part("CapoFrente", "Junta", *p.line(TOP, bend([(2.10, 0.52), (2.155, 0.25), (2.165, 0.0), (2.155, -0.25), (2.10, -0.52)]))))
    parts += _pair("MaleteroLateral", "Junta", p.line(TOP, bend([(-1.74, 0.600), (-2.00, 0.625), (-2.24, 0.625)])))
    parts.append(Part("MaleteroBajo", "Junta", *p.line(REAR, bend([(-0.575, 0.735), (-0.555, 0.645), (-0.40, 0.600), (0.40, 0.600), (0.555, 0.645), (0.575, 0.735)]))))
    return parts


GRILLE = rounded(_symmetric([(0.455, 0.640), (0.490, 0.590), (0.400, 0.440)]), 0.035)
LOWER_INTAKE = rounded(_symmetric([(0.400, 0.365), (0.520, 0.235)]), 0.025)
PLATE_RECESS = rounded(_symmetric([(0.345, 0.865), (0.310, 0.672)]), 0.03)


def recesses(p: Projector) -> list[Part]:
    """Volúmenes que se restan de la carrocería para que las tomas tengan fondo."""
    intake = rounded(_corner(FRONT_CORNER, body.front_x, [(0.500, 0.385), (0.800, 0.430), (0.835, 0.285), (0.610, 0.245)]), 0.035)
    vent = rounded(_corner(REAR_CORNER, body.rear_x, [(0.815, 0.530), (0.885, 0.505), (0.875, 0.350), (0.845, 0.335)]), 0.02)
    parts = [Part("CorteParrilla", "Hueco", *p.cutter(FRONT, GRILLE, 0.075)), Part("CorteCentral", "Hueco", *p.cutter(FRONT, LOWER_INTAKE, 0.070)),
             Part("CorteMatricula", "Pintura", *p.cutter(REAR, PLATE_RECESS, 0.028))]
    for view, shape, depth, name in ((FRONT_CORNER, intake, 0.055, "CorteLateral"), (REAR_CORNER, vent, 0.030, "CorteRejilla")):
        vertices, faces = p.cutter(view, shape, depth)
        parts += [Part(f"{name}_L", "Hueco", vertices, faces), Part(f"{name}_R", "Hueco", [(v.x, -v.y, v.z) for v in vertices], faces)]
    return parts


def _blade(name: str, material: str, sections: list[Array]) -> Part:
    return Part(name, material, *sweep(sections))


def front_end(p: Projector) -> list[Part]:
    parts = [Part("MarcoParrilla", "Negro", *p.line(FRONT, [*GRILLE, GRILLE[0]], 0.016, 0.004))]
    for k, z in enumerate((0.483, 0.523, 0.563, 0.603)):
        half = 0.428 + (z - 0.440) * 0.42
        parts.append(_blade(f"Lama_{k}", "Cromo", p.bar(FRONT, [(-half, z), (half, z)], 0.009, 0.010)))
    parts.append(_blade("LamaCentral", "Negro", p.bar(FRONT, [(-0.485, 0.300), (0.485, 0.300)], 0.012, 0.014)))
    for k, z in enumerate((0.298, 0.348)):
        blade = _corner(FRONT_CORNER, body.front_x, [(0.565 - 0.03 * k, z - 0.014), (0.822, z + 0.014)])
        sections = p.bar(FRONT_CORNER, blade, 0.012, 0.012)
        parts += [_blade(f"LamaLateral_{k}_L", "Negro", sections), _blade(f"LamaLateral_{k}_R", "Negro", [s * [1, -1, 1] for s in sections])]
    lamp = _corner(FRONT_CORNER, body.front_x, [(0.530, 0.585), (0.545, 0.632), (0.700, 0.662), (0.850, 0.690)])
    tip, under = (lamp[-1][0] + 0.12, 0.708), _corner(FRONT_CORNER, body.front_x, [(0.850, 0.620), (0.700, 0.572)])
    shape = rounded([*lamp, tip, *under], [0.02, 0.02, 0.05, 0.05, 0.015, 0.05, 0.05])
    parts += _pair("Faro", "Faro", p.patch(FRONT_CORNER, shape, 0.002))
    drl = _corner(FRONT_CORNER, body.front_x, [(0.560, 0.598), (0.700, 0.590), (0.845, 0.634)])
    parts += _pair("LuzDiurna", "LuzBlanca", p.line(FRONT_CORNER, bend([*drl, (tip[0] - 0.03, 0.697)]), 0.009, 0.004))
    for k, (y, z) in enumerate(((0.640, 0.620), (0.735, 0.636))):
        u, v = _corner(FRONT_CORNER, body.front_x, [(y, z)])[0]
        lens = [(u + 0.021 * np.cos(a), v + 0.021 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 24, endpoint=False)]
        parts += _pair(f"Lente_{k}", "Lente", p.patch(FRONT_CORNER, lens, 0.0035, 0.01))
    return parts


def rear_end(p: Projector) -> list[Part]:
    lamp = _corner(REAR_CORNER, body.rear_x, [(0.500, 0.800), (0.510, 0.875), (0.700, 0.900), (0.840, 0.905)])
    tip, under = (lamp[-1][0] + 0.13, 0.885), _corner(REAR_CORNER, body.rear_x, [(0.850, 0.770), (0.700, 0.745)])
    shape = rounded([*lamp, tip, *under], [0.03, 0.02, 0.05, 0.05, 0.03, 0.08, 0.06])
    parts = _pair("Piloto", "PilotoRojo", p.patch(REAR_CORNER, shape, 0.003))
    for k, lift in enumerate((0.0, 0.045)):
        bar = _corner(REAR_CORNER, body.rear_x, [(0.535, 0.800 + lift), (0.700, 0.790 + lift), (0.840, 0.812 + lift)])
        parts += _pair(f"LuzRoja_{k}", "LuzRoja", p.line(REAR_CORNER, bend([*bar, (tip[0] - 0.05, 0.842 + lift * 0.6)]), 0.010, 0.0045))
    parts.append(Part("Matricula", "Matricula", *p.patch(REAR, rounded(_symmetric([(0.260, 0.822), (0.260, 0.712)]), 0.008), -0.020)))
    diffuser = rounded(_symmetric([(0.440, 0.345), (0.700, 0.325), (0.740, 0.215)]), 0.03)
    parts.append(Part("Difusor", "Carbono", *p.patch(REAR, diffuser, 0.004)))
    for k, y in enumerate((-0.27, -0.09, 0.09, 0.27)):
        base = float(body.rear_x(np.array(y), np.array(0.25)))
        fin = np.array([(base + 0.05, 0.330), (base - 0.012, 0.322), (base - 0.040, 0.175), (base + 0.10, 0.160)])
        parts.append(Part(f"Aleta_{k}", "Carbono", *sweep([np.column_stack([fin[:, 0], np.full(4, y + side), fin[:, 1]]) for side in (-0.006, 0.006)])))
    for k, y in enumerate((-0.590, -0.450, 0.450, 0.590)):
        parts += _tailpipe(k, y)
    return parts


def _tailpipe(index: int, y: float) -> list[Part]:
    base = float(body.rear_x(np.array(y), np.array(0.27)))
    outline = np.array(rounded([(-0.058, -0.034), (0.058, -0.034), (0.058, 0.034), (-0.058, 0.034)], 0.024))
    ring = lambda x, k: np.column_stack([np.full(len(outline), x), y + outline[:, 0] * k, 0.268 + outline[:, 1] * k])
    tube = sweep([ring(base + 0.10, 1.0), ring(base - 0.026, 1.0), ring(base - 0.030, 0.95), ring(base - 0.026, 0.86), ring(base + 0.0, 0.84)])
    hole = sweep([ring(base + 0.004, 0.85), ring(base - 0.004, 0.85)])
    return [Part(f"Escape_{index}", "Cromo", *tube), Part(f"FondoEscape_{index}", "Hueco", *hole)]


def spoiler(p: Projector) -> list[Part]:
    """Cola de pato: alta en el centro, con hombros que caen hacia las puntas."""
    sections = []
    for y in np.linspace(-0.665, 0.665, 81):
        lip = float(body.rear_x(np.array(y), np.array(1.0))) - 0.012
        fall = np.clip((0.655 - abs(y)) / 0.42, 0, 1)
        fall = fall**3 * (10 - 15 * fall + 6 * fall**2)
        tip = np.clip((0.670 - abs(y)) / 0.10, 0, 1) ** 0.5
        height = 0.003 + 0.010 * tip + 0.072 * fall
        start = lip + 0.020 + 0.060 * tip + 0.145 * fall
        depth = np.linspace(0, 1, 12)
        xs = start + (lip - start) * depth
        deck = [p.hit(TOP, (max(x, lip + 0.055), y))[0].z for x in xs]
        top = np.column_stack([xs, np.full(12, y), np.array(deck) + 0.001 + height * depth**1.9])
        bottom = np.column_stack([xs[::-1], np.full(12, y), np.array(deck[::-1]) - 0.008 + np.maximum(height - 0.010, 0) * depth[::-1] ** 4])
        sections.append(np.vstack([top, bottom]))
    return [Part("Aleron", "Carbono", *sweep(sections))]


def aero() -> list[Part]:
    """Faldón delantero y taloneras."""
    lip = []
    for y in np.linspace(-0.86, 0.86, 61):
        x = float(body.front_x(np.array(y), np.array(0.25)))
        reach = 0.034 * min(1.0, (0.86 - abs(y)) / 0.12) ** 0.5
        lip.append(np.array([(x - 0.10, y, 0.180), (x + reach - 0.006, y, 0.168), (x + reach, y, 0.160), (x + reach - 0.006, y, 0.152), (x - 0.10, y, 0.150)]))
    parts = [Part("Faldon", "Carbono", *sweep(lip))]
    for side, name in ((1, "L"), (-1, "R")):
        rows = []
        for x in np.linspace(0.98, -0.98, 41):
            edge = float(body.sill_y(np.array(x)))
            ease = 0.030 * min(1.0, (0.98 - abs(x)) / 0.18 + 0.15)
            rows.append(np.array([(x, side * y, z) for y, z in ((edge - 0.10, 0.182), (edge + ease - 0.004, 0.172), (edge + ease, 0.164), (edge + ease - 0.004, 0.156), (edge - 0.10, 0.154))]))
        parts.append(Part(f"Talonera_{name}", "Carbono", *sweep(rows)))
    return parts


def trim(p: Projector) -> list[Part]:
    """Retrovisores y tiradores."""
    parts = []
    for side, name in ((1, "L"), (-1, "R")):
        shell, faces = pebble((0.0, 0.0, 0.0), (0.062, 0.105, 0.068))
        shell = shell * np.column_stack([np.where(shell[:, 0] > 0, 1.25, 0.55), np.ones(len(shell)), np.ones(len(shell))])
        shell[:, 0] -= 0.16 * shell[:, 1]
        parts.append(Part(f"Retrovisor_{name}", "Pintura", (shell + [0.60, 0.965, 1.015]) * [1, side, 1], faces))
        mirror, mirror_faces = pebble((0.562, 0.965, 1.015), (0.004, 0.090, 0.054))
        mirror[:, 0] -= 0.16 * (mirror[:, 1] - 0.965)
        parts.append(Part(f"Espejo_{name}", "Espejo", mirror * [1, side, 1], mirror_faces))
        arm = [np.array([(0.585, y, z - 0.016), (0.665, y, z - 0.016), (0.665, y, z + 0.016), (0.585, y, z + 0.016)]) * [1, side, 1] for y, z in ((0.76, 0.935), (0.86, 0.950), (0.95, 0.980))]
        parts.append(Part(f"Brazo_{name}", "Negro", *sweep(arm)))
        for door, x in (("Del", -0.075), ("Tra", -0.880)):
            place, normal = p.hit(SIDE, (x, 0.850))
            parts.append(Part(f"Tirador{door}_{name}", "Pintura", *_scaled(pebble(place + normal * 0.020, (0.105, 0.010, 0.014), 2.4), side)))
    return parts


def _scaled(data: tuple[Array, list], side: int) -> tuple[Array, list]:
    return data[0] * [1, side, 1], data[1]
