"""Cuerpo central de la fachada de la plaza de toros, con la Puerta del Príncipe.

Ancho y altura del cuerpo, del Catastro y del LiDAR; el resto, medido en proporción sobre una foto frontal con licencia libre (±0,3 m).
El origen está en el centro de la base de la fachada, con Y negativa hacia el paseo.
"""

import numpy as np

from car.parts import Part, Solid, lathe, sweep

from .facade import arch, moulding
from .shapes import bar, block, column, part, tube

HALF_M, DEPTH_M, EAVE_M = 9.15, 8.0, 13.0
DOOR_M, DOOR_TOP_M = 3.6, 5.05
SIDE_M = 5.5
WINDOW_Z = (8.1, 10.8)
FINIAL = [(0.24, 0.0), (0.24, 0.18), (0.14, 0.24), (0.09, 0.34), (0.20, 0.52), (0.22, 0.66), (0.10, 0.80), (0.07, 0.90), (0.13, 1.0), (0.06, 1.12), (0.02, 1.45), (0.0, 1.5)]


def _wall() -> list[Solid]:
    """Muro frontal con el hueco de la puerta grande, y el resto del cuerpo."""
    path = arch(DOOR_M, DOOR_TOP_M, 28)
    outline = np.vstack([path, [(HALF_M, 0.0), (HALF_M, EAVE_M), (-HALF_M, EAVE_M), (-HALF_M, 0.0)]])
    front = sweep([np.column_stack([outline[:, 0], np.full(len(outline), y), outline[:, 1]]) for y in (0.0, 0.7)])
    return [front, block((-HALF_M, HALF_M), (0.7, DEPTH_M), (0.0, EAVE_M)), block((-HALF_M, HALF_M), (0.0, DEPTH_M), (-1.5, 0.0))]


def _roof(center: float) -> tuple[list[Solid], list[Solid]]:
    """Tejado a cuatro aguas de una de las dos torres, con canales de teja y remates."""
    half, depth, low, high = 4.0, DEPTH_M / 2 + 0.35, EAVE_M + 0.25, EAVE_M + 2.4
    base = np.array([(center - half, -0.45), (center + half, -0.45), (center + half, 2 * depth - 0.45), (center - half, 2 * depth - 0.45)])
    peak = np.array([center, depth - 0.45])
    ring = lambda t, z: np.column_stack([base + (peak - base) * t, np.full(4, z)])
    tiles = [sweep([ring(0.0, low - 0.08), ring(0.0, low), ring(0.9, high - 0.2)])]
    for k, (a, b) in enumerate(zip(base, np.roll(base, -1, axis=0))):
        length = float(np.linalg.norm(b - a))
        for u in np.arange(0.14, length, 0.28):
            reach = min(u, length - u) / (length / 2) * 0.9
            foot, top = a + (b - a) * u / length, a + (b - a) * u / length + (peak - (a + b) / 2) * reach
            if reach > 0.03:
                tiles.append(tube([(*foot, low + 0.02), (*top, low + 0.02 + (high - 0.2 - low) * reach / 0.9)], 0.085, 6))
    trim = [column([(0.62, high - 0.35), (0.62, high), (0.42, high + 0.12), (0.34, high + 0.45), (0.40, high + 0.50)], (*peak, 0.0), 16), column([(r * 1.15, z * 1.15) for r, z in FINIAL], (*peak, high + 0.5), 14)]
    for x in (center - half + 0.35, center + half - 0.35):
        trim += [block((x - 0.26, x + 0.26), (-0.35, 0.17), (low - 0.1, low + 0.75), 0.03), column(FINIAL, (x, -0.09, low + 0.75), 12)]
    trim += [tube([(*corner, low + 0.08), (*(corner + (peak - corner) * 0.88), high - 0.16)], 0.12, 7) for corner in base]
    return tiles, trim


def _portal() -> tuple[list[Solid], list[Solid]]:
    """Portada de piedra: columnas, arco, entablamento y balcón con balaustrada."""
    stone = [moulding(arch(DOOR_M, DOOR_TOP_M, 28), 0.0, 0.55, (-0.22, 0.0)), block((-3.5, 3.5), (-1.30, 0.0), (7.0, 7.22), 0.04), block((-3.3, 3.3), (-1.10, 0.0), (6.75, 7.0), 0.04), block((-3.25, 3.25), (-0.95, 0.0), (6.15, 6.75), 0.02)]
    for x in (-2.85, 2.85):
        stone += [block((x - 0.45, x + 0.45), (-0.95, 0.0), (-0.3, 0.9), 0.03), block((x - 0.38, x + 0.38), (-0.35, 0.0), (0.9, 6.15), 0.02)]
        stone.append(column([(0.38, 0.9), (0.38, 1.0), (0.30, 1.12), (0.30, 2.6), (0.255, 5.55), (0.30, 5.60), (0.30, 5.68), (0.26, 5.72), (0.36, 5.95), (0.40, 6.0), (0.40, 6.15)], (x, -0.55, 0.0), 28))
    rail = [block((-3.4, 3.4), (-1.22, -1.0), (8.02, 8.16), 0.02), block((-3.4, 3.4), (-1.22, -1.0), (7.22, 7.34), 0.02)]
    rail += [block((x - 0.2, x + 0.2), (-1.24, -0.98), (7.22, 8.16), 0.02) for x in (-3.2, -1.1, 1.1, 3.2)] + [block((x - 0.09, x + 0.09), (-1.0, 0.0), z, 0.01) for x in (-3.3, 3.3) for z in ((8.02, 8.16), (7.22, 7.34))]
    baluster = [(0.06, 7.34), (0.035, 7.42), (0.075, 7.58), (0.035, 7.86), (0.06, 8.02)]
    rail += [column(baluster, (x, -1.11, 0.0), 10) for x in np.arange(-2.85, 2.9, 0.3) if min(abs(x - 1.1), abs(x + 1.1)) > 0.25]
    rail += [column(baluster, (x, y, 0.0), 10) for x in (-3.3, 3.3) for y in (-0.75, -0.5, -0.25)]
    chain = [tube([(side * 2.6 * (1 - t), -0.5 - 0.1 * t, 6.4 - 2.2 * np.sin(np.pi * t * 0.5) + 2.2 * t) for t in np.linspace(0, 1, 14)], 0.025, 6) for side in (-1, 1)]
    return stone + rail, chain


def _trim() -> list[Solid]:
    """Molduras de albero: ventana del balcón, óculos, puertas laterales y cornisa."""
    solids = [block((side * a, side * b) if side > 0 else (-b, -a), (-0.12, 0.0), (7.22, 11.6), 0.02) for side in (-1, 1) for a, b in ((1.15, 1.5), (1.85, 2.5))]
    solids += [block((-1.15, 1.15), (-0.12, 0.0), (WINDOW_Z[1], 11.2), 0.02), block((-2.6, 2.6), (-0.22, 0.0), (11.6, 12.1), 0.03), block((-2.85, 2.85), (-0.42, 0.0), (12.1, 12.5), 0.05)]
    solids += [bar((side * 2.85, -0.2, 12.55), (0.0, -0.2, 13.75), 0.28, 0.5) for side in (-1, 1)]
    for side in (-1, 1):
        x0, x1 = sorted((side * 2.8, side * (HALF_M + 0.15)))
        solids += [block((x0, x1), (-out, 0.0), z, 0.03) for out, z in ((0.12, (12.35, 12.6)), (0.28, (12.6, 12.85)), (0.42, (12.85, 13.15)))]
        solids.append(lathe([(1.32, -0.02), (1.36, 0.12), (1.52, 0.17), (1.66, 0.10), (1.68, -0.02)], (side * SIDE_M, 0.0, 9.7), (0, -1, 0), 56))
        c = side * SIDE_M
        solids += [block((c - 1.9, c - 1.15), (-0.08, 0.0), (0.0, 3.3), 0.01), block((c + 1.15, c + 1.9), (-0.08, 0.0), (0.0, 3.3), 0.01), block((c - 1.15, c + 1.15), (-0.08, 0.0), (2.35, 3.3), 0.01), block((c - 2.05, c + 2.05), (-0.25, 0.0), (3.3, 3.55), 0.04)]
        solids += [tube([(c + way * x, -0.10, z) for x, z in ((1.75, 3.75), (1.45, 4.15), (0.95, 4.45), (0.62, 5.0), (0.55, 5.6))], 0.20, 8) for way in (-1, 1)]
        solids += [block((c - 1.25, c + 1.25), (-0.22, 0.0), (5.65, 5.85), 0.05), tube([(c + 1.25 * np.cos(a), -0.10, 5.80 + 0.42 * np.sin(a)) for a in np.linspace(0, np.pi, 15)], 0.11, 8)]
        solids.append(lathe([(0.20, -0.02), (0.20, 0.08), (0.34, 0.08), (0.34, -0.02)], (c, 0.0, 4.75), (0, -1, 0), 24))
    return solids


def _doors() -> list[Solid]:
    """Hojas granates: puerta grande con clavos, ventana de lamas y puertas laterales."""
    path = arch(DOOR_M, DOOR_TOP_M, 28)
    wood = [sweep([np.column_stack([path[:, 0], np.full(len(path), y), path[:, 1]]) for y in (0.35, 0.45)])]
    wood += [block((x - 0.03, x + 0.03), (0.30, 0.36), (0.0, 3.3 if abs(x) > 1.5 else 4.6)) for x in np.linspace(-1.75, 1.75, 6)] + [block((-1.78, 1.78), (0.30, 0.36), (z, z + 0.10)) for z in (0.05, 1.6, 3.2)]
    wood += [block((x0, x1), (-0.06, 0.02), WINDOW_Z, 0.01) for x0, x1 in ((-1.12, -0.03), (0.03, 1.12))]
    wood += [block((x0, x1), (-0.09, -0.05), (z, z + 0.05)) for x0, x1 in ((-1.0, -0.13), (0.13, 1.0)) for z in np.arange(WINDOW_Z[0] + 0.12, WINDOW_Z[1] - 0.12, 0.085)]
    return wood + [block((side * SIDE_M - 1.12, side * SIDE_M + 1.12), (-0.03, 0.02), (0.0, 2.33), 0.01) for side in (-1, 1)]


def princes_gate() -> list[Part]:
    roofs = [_roof(side * 4.95) for side in (-1, 1)]
    stone, chain = _portal()
    gable = sweep([np.array([(-2.7, y, 12.5), (2.7, y, 12.5), (0.0, y, 13.65)]) for y in (-0.12, 1.5)])
    dark = [lathe([(0.0, -0.01), (0.0, 0.03), (0.92, 0.03), (0.92, -0.01)], (side * SIDE_M, 0.0, 9.7), (0, -1, 0), 40) for side in (-1, 1)]
    spokes = [tube([(side * SIDE_M, -0.05, 9.7), (side * SIDE_M + 0.9 * np.cos(a), -0.05, 9.7 + 0.9 * np.sin(a))], 0.018, 5) for side in (-1, 1) for a in np.linspace(0, 2 * np.pi, 12, endpoint=False)]
    return [part("Muros", "MuroBlanco", *_wall(), gable), part("Remates", "MuroBlanco", *(s for _, trim in roofs for s in trim)), part("Tejados", "Teja", *(s for tiles, _ in roofs for s in tiles)),
            part("Molduras", "MuroAlbero", *_trim()), part("Portada", "Sillar", *stone), part("Puertas", "MaderaGranate", *_doors()), part("Oculos", "Sombra", *dark), part("Hierros", "Hierro", *chain, *spokes)]


PIECES = {"PuertaPrincipe": princes_gate}
