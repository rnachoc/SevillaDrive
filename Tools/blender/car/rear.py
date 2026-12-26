"""Zaga: pilotos con guías LED, matrícula, difusor, escapes, reflectantes y alerón de cola de pato."""

import numpy as np

from . import body
from .layout import PIPE, PIPE_CENTERS, REAR_VENT, smooth
from .panels import REAR, TOP, Projector, rounded
from .parts import Array, Part, capsule, lathe, pair, ribbon, snapped, solid, sweep, tapered

LAMP_LOW = [(-2.372, 0.555, 0.684), (-2.300, 0.700, 0.676), (-2.215, 0.785, 0.698), (-2.110, 0.838, 0.738)]
LAMP_HIGH = [(-2.378, 0.520, 0.708), (-2.300, 0.608, 0.812), (-2.215, 0.690, 0.876), (-2.050, 0.775, 0.904)]
FINS = (0.085, 0.265)
DIFFUSER_EDGE = [(0.0, 0.446), (0.200, 0.444), (0.362, 0.430), (0.524, 0.392), (0.632, 0.324), (0.690, 0.222)]


def rear_end(p: Projector) -> list[Part]:
    return [*_tail_lights(p), *_plate(p), *_diffuser(p), *_exhausts(), *_bumper(p), *spoiler(p)]


def _back(y: float, z: float) -> float:
    return float(body.rear_x(np.array(y), np.array(z)))


def _between(share: float, start: float = 0.04, end: float = 0.96) -> Array:
    """Trazo a lo largo del piloto, entre su borde inferior (0) y el superior (1)."""
    low, high = (np.array([[np.interp(t, np.linspace(0, 1, 31), smooth(edge)[:, k]) for k in range(3)] for t in np.linspace(start, end, 40)]) for edge in (LAMP_LOW, LAMP_HIGH))
    return low * (1 - share) + high * share


def _tail_lights(p: Projector) -> list[Part]:
    parts = []
    for k, (share, start, end) in enumerate(((0.36, 0.08, 0.92), (0.60, 0.14, 0.93), (0.84, 0.24, 0.90))):
        path = _between(share, start, end)
        parts += pair(f"SoportePiloto_{k}", "ReflectorRojo", ribbon(p.sheet, path, capsule(0.024, 0.014, 0.004), -0.024, tapered(0.05)))
        parts += pair(f"LuzRoja_{k}", "LuzRoja", ribbon(p.sheet, path, capsule(0.0085, 0.0070, 0.0032), -0.0135, tapered(0.03)))
    parts += pair("MarchaAtras", "Led", ribbon(p.sheet, _between(0.10, 0.12, 0.80), capsule(0.016, 0.008, 0.003), -0.015, tapered(0.05)))
    parts += pair("SeparadorPiloto", "Cromo", ribbon(p.sheet, _between(0.21, 0.08, 0.88), capsule(0.0045, 0.010, 0.002), -0.014, tapered(0.05)))
    return parts


def _plate(p: Projector) -> list[Part]:
    """Matrícula, su marco, las luces que la alumbran y la moldura del hueco."""
    low, high = _back(0.0, 0.760), _back(0.0, 0.850)
    slope = (high - low) / 0.090
    level = lambda shape, k, out: np.column_stack([low + 0.0265 - out + slope * (0.040 + shape[:, 1] * k), shape[:, 0] * k, 0.800 + shape[:, 1] * k])
    plate, holder = capsule(0.520, 0.110, 0.008), capsule(0.532, 0.122, 0.011)
    parts = [solid("Matricula", "Matricula", sweep([level(plate, k, out) for k, out in ((1.0, 0.004), (1.0, 0.0085), (0.992, 0.010))])),
             solid("PortaMatriculaTrasera", "Negro", sweep([level(holder, k, out) for k, out in ((1.0, -0.006), (1.0, 0.0045), (0.99, 0.0060))]))]
    lamps = [solid(f"LuzMatricula_{k}", "Led", sweep([np.column_stack([_back(y, 0.880) + 0.016 + bar[:, 0], np.full(len(bar), y + d), 0.8755 + bar[:, 1]]) for d in (-0.022, 0.022)])) for k, y in enumerate((-0.14, 0.14)) for bar in (capsule(0.012, 0.004, 0.0015),)]
    shape = capsule(0.0085, 0.0050, 0.002)
    path = [(_back(y, z), y, z) for y, z in ((0.0, 0.692), (0.180, 0.694), (0.274, 0.706), (0.352, 0.766), (0.392, 0.866))]
    return parts + lamps + pair("MolduraMatricula", "Cromo", ribbon(p.sheet, smooth(path), shape, 0.0010, lambda t: np.clip((1 - t) / 0.08, 0.1, 1) ** 0.5))


def _diffuser(p: Projector) -> list[Part]:
    """Marco del difusor y cuatro aletas de canto afilado."""
    edge = np.array([(-0.0110, -0.004), (-0.0105, 0.0030), (-0.0060, 0.0075), (0.0060, 0.0075), (0.0105, 0.0030), (0.0110, -0.004)])
    parts = pair("MarcoDifusor", "Carbono", ribbon(p.sheet, smooth([(_back(y, z), y, z) for y, z in DIFFUSER_EDGE]), edge, 0.0, lambda t: np.clip((1 - t) / 0.06, 0.1, 1) ** 0.5))
    for k, y in enumerate(FINS):
        base = _back(y, 0.28)
        rows = []
        for t in np.linspace(0, 1, 26):
            top = 0.372 - 0.120 * (1 - t) ** 1.6
            low = 0.128 + 0.070 * t**1.7 + 0.030 * (1 - t) ** 2
            thick = 0.0100 * np.clip(np.minimum(t / 0.12, (1 - t) / 0.35), 0.12, 1) ** 0.6
            shape = capsule(1.0, 1.0, 0.45)
            rows.append(np.column_stack([np.full(len(shape), base + 0.150 - 0.182 * t), y + shape[:, 0] * thick, (top + low) / 2 + np.clip(shape[:, 1] * 2.2, -1, 1) * (top - low) / 2]))
        parts += pair(f"AletaDifusor_{k}", "Carbono", sweep(rows))
    lip = capsule(0.110, 0.009, 0.004)
    parts.append(solid("LabioDifusor", "Carbono", sweep([np.column_stack([_back(y, 0.200) + 0.050 + lip[:, 0], np.full(len(lip), y), 0.176 + 0.030 * (abs(y) / 0.36) ** 4 + lip[:, 1]]) for y in np.linspace(-0.36, 0.36, 40)])))
    return parts


def _exhausts() -> list[Part]:
    """Colas trapezoidales con el canto vuelto y el tubo redondo al fondo."""
    parts = []
    for k, (y, z) in enumerate(PIPE_CENTERS):
        outline = np.array(rounded(PIPE, 0.015))
        skin = np.array([_back(y + a, z + b) for a, b in outline])
        ring = lambda out, size: np.column_stack([skin - out, y + outline[:, 0] * size, z + outline[:, 1] * size])
        rows = [ring(-0.090, 0.99), ring(0.010, 1.0), ring(0.0150, 0.985), ring(0.0168, 0.945), ring(0.0150, 0.895), ring(0.006, 0.865), ring(-0.090, 0.850)]
        parts += pair(f"Escape_{k}", "Cromo", sweep(rows, closed=True))
        parts += pair(f"FondoEscape_{k}", "Hueco", sweep([ring(-0.066, 0.88), ring(-0.070, 0.88)]))
        pipe = [(0.0285, 0.0), (0.0285, 0.050), (0.0275, 0.052), (0.0262, 0.050), (0.0255, 0.0)]
        parts += pair(f"TuboEscape_{k}", "Tornillo", lathe(pipe, (float(skin.mean()) + 0.074, y + 0.004, z + 0.001), (-1, 0, 0), 40))
    return parts


def _bumper(p: Projector) -> list[Part]:
    """Reflectantes, sensores de aparcamiento y deriva de las salidas laterales."""
    path = snapped(p.sheet, np.linspace((-2.440, 0.655, 0.392), (-2.330, 0.775, 0.402), 12))[0]
    parts = pair("Reflectante", "Catadioptrico", ribbon(p.sheet, path, capsule(0.020, 0.0050, 0.002), 0.0006, tapered(0.05)))
    for k, (y, z) in enumerate(((0.290, 0.520), (0.640, 0.500))):
        place, normal = p.hit(REAR, (y, z))
        parts += pair(f"SensorTrasero_{k}", "Pintura", lathe([(0.0135, 0.0), (0.0132, 0.0010), (0.0118, 0.0012), (0.0112, -0.0008), (0.0100, 0.0008), (0.0010, 0.0016), (0.0010, -0.004), (0.0135, -0.004)], place, normal, 32))
    blade = smooth([np.array(q) + [0.004, 0.0, 0.0] for q in REAR_VENT[:5]])
    return parts + pair("DerivaTrasera", "Carbono", ribbon(p.sheet, blade, np.array([(-0.0060, -0.030), (-0.0040, 0.0050), (0.0, 0.0072), (0.0040, 0.0050), (0.0050, -0.030)]), 0.0, tapered(0.12)))


def spoiler(p: Projector) -> list[Part]:
    """Cola de pato: alta en el centro, con hombros que caen hacia las puntas."""
    sections = []
    for y in np.linspace(-0.665, 0.665, 161):
        lip = _back(y, 1.0) - 0.012
        fall = np.clip((0.655 - abs(y)) / 0.42, 0, 1)
        fall = fall**3 * (10 - 15 * fall + 6 * fall**2)
        tip = np.clip((0.670 - abs(y)) / 0.10, 0, 1) ** 0.5
        height = 0.002 + 0.007 * tip + 0.066 * fall
        start = lip + 0.020 + 0.060 * tip + 0.145 * fall
        depth = np.linspace(0, 1, 18)
        xs = start + (lip - start) * depth
        deck = np.array([p.hit(TOP, (max(x, lip + 0.055), y))[0].z for x in xs])
        top = np.column_stack([xs, np.full(18, y), deck + 0.001 + height * depth**1.9])
        edge = [(lip - 0.0035, y, top[-1, 2] - 0.0022), (lip - 0.0035, y, top[-1, 2] - 0.0052)]
        bottom = np.column_stack([xs[::-1], np.full(18, y), deck[::-1] - 0.008 + np.maximum(height - 0.002, 0) * depth[::-1] ** 4])
        sections.append(np.vstack([top, edge, bottom]))
    return [solid("Aleron", "NegroBrillo", sweep(sections))]
