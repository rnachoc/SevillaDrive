"""Farolas de fundición con farol de cuatro caras. `LIGHTS` da dónde va la luz de cada pieza."""

import numpy as np

from car.parts import Part, Solid, lathe, sweep

from .shapes import bar, block, column, curved, moved, part, ring, tube

LIGHTS = {"FarolMural": [(0.0, -0.72, -0.36)], "Farola": [(0.0, -1.05, 5.75)], "FarolaPuente": [(-0.95, 0.0, 4.55), (0.0, 0.0, 5.35), (0.95, 0.0, 4.55)]}


def _square(half: float, z: float) -> np.ndarray:
    return np.array([(-half, -half, z), (half, -half, z), (half, half, z), (-half, half, z)])


def lantern(base: tuple[float, float, float], size: float = 1.0) -> list[Part]:
    """Farol troncopiramidal con cubierta y remate; `base` es el centro de su pie."""
    low, high, tall = 0.10 * size, 0.17 * size, 0.42 * size
    iron: list[Solid] = [sweep([_square(low * 0.6, 0.0), _square(low * 1.15, 0.03), _square(low * 1.15, 0.05)]),
                         sweep([_square(high * 1.18, tall), _square(high * 1.18, tall + 0.03), _square(high * 0.62, tall + 0.14 * size), _square(high * 0.62, tall + 0.18 * size), _square(high * 0.2, tall + 0.24 * size)]),
                         column([(0.01, 0.0), (0.024, 0.02), (0.006, 0.05), (0.014, 0.07), (0.001, 0.11)], (0, 0, tall + 0.23 * size), 10)]
    for a, b in zip(_square(low * 1.08, 0.05), _square(high * 1.08, tall)):
        iron.append(tube([a, b], 0.009 * size, 5))
    glass = [sweep([_square(low, 0.05), _square(high, tall)])]
    offset = np.array(base, dtype=float)
    return [part("Farol", "Hierro", *(moved(s, offset) for s in iron)), part("Luz", "LuzFarol", *(moved(s, offset) for s in glass))]


def post(height: float, radius: float) -> list[Solid]:
    """Fuste estriado sobre basa moldurada."""
    turns = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    flute = 1.0 - 0.10 * (np.cos(turns * 12) > 0.2)
    unit = np.column_stack([np.cos(turns), np.sin(turns)])
    shaft = sweep([np.column_stack([unit * (r * flute)[:, None], np.full(48, z)]) for r, z in ((radius * 1.25, 0.85), (radius, 1.3), (radius * 0.72, height))])
    base = column([(0.24, -0.1), (0.24, 0.10), (0.19, 0.14), (0.17, 0.45), (0.20, 0.49), (0.20, 0.55), (0.13, 0.62), (0.11, 0.78), (0.135, 0.82), (0.135, 0.87), (0.08, 0.92)], segments=24)
    rings = [column([(0.05, z), (radius * 1.5, z + 0.03), (radius * 1.5, z + 0.06), (0.05, z + 0.10)], segments=20) for z in (1.28, height - 0.55, height - 0.06)]
    return [base, shaft, *rings]


def street_lamp() -> list[Part]:
    """Farola de Betis: fuste liso de fundición y brazo con campana colgada. Alturas estimadas en fotos, ±0,5 m."""
    pole = [column([(0.13, -0.1), (0.13, 0.05), (0.105, 0.10), (0.105, 0.95), (0.115, 1.0), (0.085, 1.08), (0.070, 1.2), (0.050, 6.6), (0.062, 6.62), (0.062, 6.68), (0.03, 6.74), (0.045, 6.80), (0.0, 6.87)], segments=20)]
    pole += [column([(0.05, z), (0.075, z + 0.02), (0.075, z + 0.05), (0.05, z + 0.07)], segments=16) for z in (3.2, 5.75, 6.3)]
    arm = [tube([(0, 0, 6.36), (0, -0.6, 6.40), (0, -1.05, 6.40)], 0.024, 8), tube([(0, 0, 5.80), (0, -0.25, 5.95), (0, -0.55, 6.22), (0, -0.70, 6.39)], 0.016, 7),
           tube([(0, -1.05, 6.42), (0, -1.05, 6.12)], 0.018, 7)]
    bell = lathe([(0.03, 0.42), (0.07, 0.40), (0.09, 0.30), (0.20, 0.22), (0.27, 0.06), (0.275, 0.0), (0.262, 0.0), (0.19, 0.20), (0.06, 0.28)], (0, -1.05, 5.80), (1e-9, 0, 1), 28)
    glow = column([(0.0, -0.06), (0.10, -0.04), (0.17, 0.02), (0.19, 0.08), (0.0, 0.10)], (0, -1.05, 5.80), 20)
    return [part("Fuste", "HierroGranate", *pole, *arm), part("Campana", "HierroGranate", bell), part("Luz", "LuzFarol", glow)]


def _scroll(center: tuple[float, float], radius: float, turns: float, start: float, side: float) -> list[tuple[float, float, float]]:
    """Voluta en el plano XZ que se cierra hacia el centro."""
    t = np.linspace(0, 1, 26)
    angle = start + side * turns * 2 * np.pi * t
    r = radius * (1 - 0.78 * t)
    return [(center[0] + a * np.cos(b), 0.0, center[1] + a * np.sin(b)) for a, b in zip(r, angle)]


def bridge_lamp() -> list[Part]:
    """Candelabro del puente: farol central y dos en brazos con volutas, en línea con la barandilla."""
    parts = [part("Fuste", "Hierro", *post(4.95, 0.095), column([(0.30, -0.1), (0.30, 0.30), (0.24, 0.36), (0.22, 0.95), (0.27, 1.0), (0.27, 1.06), (0.16, 1.14), (0.13, 1.7), (0.17, 1.74), (0.17, 1.8), (0.09, 1.86)], segments=8))]
    iron = []
    for side in (-1.0, 1.0):
        iron.append(tube(curved([(side * x, 0, z) for x, z in ((0.05, 4.05), (0.25, 4.26), (0.48, 4.12), (0.70, 3.88), (0.92, 3.90), (0.95, 4.10), (0.95, 4.28))]), 0.022, 8))
        iron.append(tube(_scroll((side * 0.30, 4.03), 0.17, 1.4, np.pi / 2, -side), 0.013, 6))
        iron.append(tube(_scroll((side * 0.62, 4.15), 0.10, 1.2, -np.pi / 2, side), 0.010, 6))
        iron.append(tube(_scroll((side * 0.16, 4.45), 0.13, 1.3, -np.pi / 2, side), 0.011, 6))
        parts += lantern((side * 0.95, 0.0, 4.28), 1.25)
    return [*parts, part("Brazos", "Hierro", *iron), *lantern((0, 0, 5.05), 1.4)]


def bridge_railing() -> list[Part]:
    """Tramo de 2 m de la barandilla del puente: balaustres finos, cenefa de volutas y pilarote con bola."""
    iron = [tube([(-1, 0, z), (1, 0, z)], r, 6) for z, r in ((0.09, 0.014), (0.86, 0.012), (1.05, 0.022))]
    for x in np.arange(-1 + 0.0625, 1, 0.125):
        iron += [tube([(x, 0, 0.0), (x, 0, 0.86)], 0.009, 6), column([(0.009, 0.36), (0.020, 0.40), (0.009, 0.44)], (x, 0, 0), 6)]
    for x in np.arange(-0.875, 1, 0.25):
        iron += [tube(_scroll((x + side * 0.055, 0.955), 0.062, 1.1, np.pi / 2, side), 0.007, 5) for side in (-1.0, 1.0)]
    iron.append(column([(0.045, 0.0), (0.045, 0.05), (0.026, 0.10), (0.026, 0.50), (0.038, 0.54), (0.026, 0.58), (0.026, 1.06), (0.036, 1.08), (0.015, 1.11), (0.034, 1.15), (0.034, 1.17), (0.0, 1.21)], (-1.0, 0, 0), 12))
    return [part("Barandilla", "Hierro", *iron)]


def bridge_pedestal() -> list[Part]:
    """Pilarote de fundición a los lados de cada farola, con basa, remate y bola."""
    body = [block((-0.22, 0.22), (-0.22, 0.22), (-0.05, 0.16), 0.015), block((-0.17, 0.17), (-0.17, 0.17), (0.16, 1.18), 0.012), block((-0.24, 0.24), (-0.24, 0.24), (1.18, 1.27), 0.03),
            column([(0.17, 1.27), (0.09, 1.34), (0.045, 1.40), (0.10, 1.47), (0.115, 1.53), (0.09, 1.60), (0.0, 1.64)], segments=16)]
    body += [block((x - 0.012, x + 0.012), (y - 0.012, y + 0.012), (0.24, 1.10)) for x, y in ((-0.17, -0.17), (0.17, -0.17), (-0.17, 0.17), (0.17, 0.17))]
    return [part("Pilarote", "Hierro", *body)]


def bollard() -> list[Part]:
    """Bolardo de fundición rematado en bola."""
    ball = [(0.082 * np.cos(a), 0.86 + 0.082 * np.sin(a)) for a in np.linspace(-1.15, np.pi / 2, 9)]
    return [part("Bolardo", "Hierro", column([(0.095, -0.1), (0.095, 0.09), (0.075, 0.13), (0.062, 0.15), (0.055, 0.68), (0.072, 0.70), (0.072, 0.735), (0.036, 0.76), *ball], segments=18))]


def bench() -> list[Part]:
    """Banco de fundición y tablas; el respaldo queda hacia +Y."""
    iron, wood = [], []
    for x in (-0.78, 0.78):
        iron += [tube([(x, -0.26, 0.0), (x, -0.22, 0.22), (x, -0.25, 0.42), (x, 0.16, 0.40), (x, 0.24, 0.62), (x, 0.32, 0.88)], 0.020, 7), tube([(x, 0.26, 0.0), (x, 0.17, 0.20), (x, 0.16, 0.40)], 0.020, 7),
                 tube([(x, -0.25, 0.42), (x, -0.27, 0.60), (x, -0.12, 0.66), (x, 0.22, 0.62)], 0.016, 7), tube([(x, -0.22, 0.20), (x, 0.0, 0.28), (x, 0.17, 0.20)], 0.012, 6)]
    wood += [block((-0.92, 0.92), (y, y + 0.085), (0.425, 0.460), 0.008) for y in np.linspace(-0.25, 0.09, 4)]
    wood += [bar((-0.92, 0.20 + 0.36 * (z - 0.52), z), (0.92, 0.20 + 0.36 * (z - 0.52), z), 0.09, 0.032) for z in (0.56, 0.69, 0.82)]
    return [part("Patas", "Hierro", *iron), part("Tablas", "Madera", *wood)]


def railing() -> list[Part]:
    """Tramo de 2 m de la barandilla de aros que corona el pretil del río."""
    height, count = 0.40, 7
    iron = [block((-1.0, 1.0), (-0.028, 0.028), (height - 0.035, height), 0.008), block((-1.0, 1.0), (-0.020, 0.020), (0.06, 0.09), 0.006)]
    iron += [block((x - 0.02, x + 0.02), (-0.02, 0.02), (-0.02, height - 0.03), 0.005) for x in (-1.0, 0.0)]
    iron += [ring((x, 0.0, 0.227), 0.136, 0.022, 0.022, 28) for x in (np.arange(count) + 0.5) * 2 / count - 1]
    return [part("Barandilla", "Hierro", *iron)]


def parasol() -> list[Part]:
    turns = np.linspace(0, 2 * np.pi, 9)[:-1] + np.pi / 8
    rim = np.column_stack([np.cos(turns), np.sin(turns)]) * 1.45
    hoop = lambda r, z: np.column_stack([rim * r, np.full(8, z)])
    cloth = sweep([hoop(1.0, 2.10), hoop(1.005, 2.28), hoop(0.5, 2.55), hoop(0.02, 2.80), hoop(0.018, 2.79), hoop(0.5, 2.54), hoop(0.995, 2.27), hoop(0.992, 2.10)], closed=True)
    pole = [column([(0.24, 0.0), (0.24, 0.07), (0.03, 0.10), (0.024, 0.12), (0.024, 2.84), (0.0, 2.88)], segments=16)]
    return [part("Lona", "Lona", cloth), part("Mastil", "Madera", *pole)]


def table() -> list[Part]:
    metal = [column([(0.24, 0.0), (0.24, 0.02), (0.03, 0.05), (0.025, 0.71), (0.36, 0.72), (0.36, 0.745), (0.0, 0.745)], (0.0, -0.75, 0.0), 24)]
    seats = []
    for k in range(4):
        turn = np.pi / 4 + k * np.pi / 2
        c, s = np.cos(turn), np.sin(turn)
        place = lambda x, y, z: (0.72 * c + x * -s - y * c * -1, -0.75 + 0.72 * s + x * c + y * s, z)
        metal += [tube([place(x, -0.18, 0.0), place(x, -0.18, 0.45)], 0.011, 6) for x in (-0.19, 0.19)]
        metal += [tube([place(x, 0.20, 0.0), place(x, 0.18, 0.45), place(x, 0.24, 0.86)], 0.011, 6) for x in (-0.19, 0.19)]
        seats += [tube([place(-0.20, y, 0.455), place(0.20, y, 0.455)], 0.020, 6) for y in np.linspace(-0.18, 0.18, 9)]
        seats += [tube([place(-0.20, 0.20 + (z - 0.6) * 0.15, z), place(0.20, 0.20 + (z - 0.6) * 0.15, z)], 0.016, 6) for z in np.linspace(0.62, 0.84, 6)]
    return [part("Velador", "Aluminio", *metal), part("Asientos", "Mimbre", *seats)]
