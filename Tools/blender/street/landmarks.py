"""Edificios singulares junto al Puente de Triana: Capilla del Carmen y Faro de Triana.

Usan los ejes de `bridge`. Las plantas salen de la cartografía municipal 1:1.000 (±0,2 m) y las alturas, de proporciones sobre fotografías (±0,5 m).
"""

from collections.abc import Callable

import numpy as np

from car.parts import Array, Part, Solid, lathe, sweep

from .shapes import block, column, moved, part, tube

TOWER = (-0.95, 8.85)
DOME = (-6.05, 9.95)
HALL_X = (-3.4, 2.8)
HALL_Y = (-17.1, -8.2)
ANNEX_X = (-2.9, 3.7)
ANNEX_Y = (-22.7, -17.1)


def _octagon(apothem: float, z: float, center: tuple[float, float] = TOWER) -> Array:
    turns = np.arange(8) * np.pi / 4 + np.pi / 8
    r = apothem / np.cos(np.pi / 8)
    return np.column_stack([center[0] + r * np.cos(turns), center[1] + r * np.sin(turns), np.full(8, z)])


def _stack(rows: list[tuple[float, float]]) -> Solid:
    return sweep([_octagon(a, z) for a, z in rows])


def _faces(center: tuple[float, float], apothem: float) -> list[tuple[Array, Array, Array]]:
    """Centro, tangente y normal de las ocho caras."""
    result = []
    for turn in np.arange(8) * np.pi / 4:
        out = np.array([np.cos(turn), np.sin(turn)])
        result.append((np.array(center) + out * apothem, np.array([-out[1], out[0]]), out))
    return result


def _plate(face: tuple[Array, Array, Array], u: tuple[float, float], z: tuple[float, float], out: tuple[float, float]) -> Solid:
    """Losa pegada a una cara, entre dos separaciones del plano."""
    spot, along, away = face
    corners = [spot + along * a + away * d for a, d in ((u[0], out[0]), (u[1], out[0]), (u[1], out[1]), (u[0], out[1]))]
    return sweep([np.column_stack([np.array(corners), np.full(4, h)]) for h in z])


def _arch(face: tuple[Array, Array, Array], half: float, z: tuple[float, float], out: tuple[float, float]) -> Solid:
    """Relleno con forma de medio punto."""
    spot, along, away = face
    turns = np.linspace(0, np.pi, 13)
    line = [(half, z[0]), *((half * np.cos(a), z[1] - half + half * np.sin(a)) for a in turns), (-half, z[0])]
    return sweep([np.array([(*(spot + along * u + away * d), h) for u, h in line]) for d in out])


def chapel() -> list[Part]:
    brick: list[Solid] = [
        _stack([(1.32, -9.5), (1.32, 0.5), (1.22, 0.6), (1.22, 3.9), (1.34, 3.95), (1.34, 4.12), (1.20, 4.2), (1.20, 6.2), (1.34, 6.28), (1.34, 6.42), (1.18, 6.5), (1.18, 8.75), (1.28, 8.82), (1.28, 8.98), (1.42, 9.08), (1.55, 9.3), (1.55, 9.45), (0.9, 9.55)])]
    dark, tile = [], []
    for face in _faces(TOWER, 1.20):
        brick += [_plate(face, (-0.36, 0.36), z, (-0.02, 0.035)) for z in ((0.9, 1.9), (2.15, 3.6), (4.45, 5.95))]
        brick += [_plate(face, (u, u + 0.07), (4.25, 8.8), (-0.06, 0.06)) for u in (-0.49, 0.42)]
    for face in _faces(TOWER, 1.18):
        dark.append(_arch(face, 0.27, (6.75, 8.35), (-0.01, 0.012)))
        brick += [_plate(face, (u, u + 0.10), (6.6, 8.1), (-0.02, 0.07)) for u in (-0.40, 0.30)]
        brick.append(_plate(face, (-0.40, 0.40), (6.52, 6.72), (-0.02, 0.09)))
    tile.append(_stack([(0.98, 9.5), (1.0, 9.75), (0.96, 10.1), (0.84, 10.5), (0.60, 10.85), (0.34, 11.1), (0.30, 11.25)]))
    brick.append(column([(0.30, 11.2), (0.42, 11.3), (0.42, 11.4), (0.24, 11.5), (0.20, 11.8), (0.36, 11.95), (0.36, 12.05), (0.18, 12.15), (0.14, 12.4), (0.28, 12.55), (0.26, 12.75), (0.10, 12.9), (0.16, 13.05), (0.0, 13.3)], (*TOWER, 0.0), 16))
    iron = [tube([(*TOWER, 13.2), (*TOWER, 14.8)], 0.02, 6), tube([(TOWER[0] - 0.3, TOWER[1], 14.3), (TOWER[0] + 0.3, TOWER[1], 14.3)], 0.018, 6)]
    brick += _drum() + [block((-4.6, -2.0), (8.6, 11.9), (-9.5, 2.3), 0.05), block((-4.7, -1.9), (8.5, 12.0), (2.3, 2.5), 0.03)]
    angles = np.linspace(0, np.pi / 2 - 0.16, 14)
    tile.append(column([(1.98 * np.cos(a), 3.35 + 2.05 * np.sin(a)) for a in angles], (*DOME, 0.0), 48))
    ribs = [tube([(DOME[0] + 2.0 * np.cos(a) * np.cos(t), DOME[1] + 2.0 * np.cos(a) * np.sin(t), 3.35 + 2.07 * np.sin(a)) for a in angles], 0.045, 6) for t in np.arange(8) * np.pi / 4]
    x, y = DOME
    iron += [tube([(x, y, 8.3), (x, y, 9.7)], 0.02, 6), tube([(x, y - 0.32, 9.3), (x, y + 0.32, 9.3)], 0.02, 6)]
    return [part("Ladrillo", "LadrilloTallado", *brick, *_lantern()), part("Azulejo", "Azulejo", *tile), part("Nervios", "Barro", *ribs), part("Vanos", "Sombra", *dark), part("Cruz", "Hierro", *iron)]


def _drum() -> list[Solid]:
    """Tambor de la cúpula con arquillos ciegos."""
    center = (*DOME, 0.0)
    solids = [column([(1.95, -9.5), (1.95, 2.7), (2.02, 2.75), (2.02, 2.9), (2.12, 3.0), (2.25, 3.15), (2.25, 3.28), (2.0, 3.36)], center, 48)]
    for face in _faces(DOME, 1.93):
        solids += [_plate(face, (u, u + 0.14), (0.3, 2.7), (-0.05, 0.09)) for u in (-0.75, 0.61)]
        solids.append(_plate(face, (-0.75, 0.75), (2.3, 2.7), (-0.08, 0.07)))
    return solids


def _lantern() -> list[Solid]:
    """Linterna abierta de la cúpula."""
    x, y = DOME
    solids = [column([(0.55, 5.3), (0.62, 5.45), (0.62, 5.6), (0.0, 5.6)], (x, y, 0), 24), column([(0.0, 6.95), (0.58, 6.95), (0.64, 7.05), (0.64, 7.15), (0.50, 7.2), (0.46, 7.5), (0.30, 7.8), (0.08, 7.95), (0.14, 8.1), (0.0, 8.35)], (x, y, 0), 24)]
    return solids + [column([(0.10, 5.55), (0.075, 5.7), (0.075, 6.8), (0.11, 6.96)], (x + 0.45 * np.cos(t), y + 0.45 * np.sin(t), 0), 10) for t in np.arange(8) * np.pi / 4]


def _framed(x: float, y: tuple[float, float], z: tuple[float, float], width: float = 0.10) -> list[Solid]:
    """Recerco de un hueco en una pared que mira a +X."""
    return [block((x - 0.02, x + 0.06), (a, b), (c, d), 0.01) for a, b, c, d in ((y[0] - width, y[0], z[0] - width, z[1] + width), (y[1], y[1] + width, z[0] - width, z[1] + width), (y[0], y[1], z[1], z[1] + width), (y[0], y[1], z[0] - width, z[0]))]


def lighthouse() -> list[Part]:
    """Faro de Triana: sala sobre el estribo, cuerpo bajo hacia Betis y torrecilla del reloj."""
    (x0, x1), (y0, y1) = HALL_X, HALL_Y
    wide, tall = (-14.5, -10.8), (0.8, 4.6)
    wall = [block((x0, x1 - 0.35), (y0, y1), (-1.3, 5.5)), block((x1 - 0.35, x1), (y0, wide[0]), (-1.3, 5.5)), block((x1 - 0.35, x1), (wide[1], y1), (-1.3, 5.5)), block((x1 - 0.35, x1), wide, (-1.3, tall[0])), block((x1 - 0.35, x1), wide, (tall[1], 5.5)),
            block((x0 + 0.1, x1 - 0.1), (y0 + 0.1, y0 + 0.3), (5.5, 6.4)), block((x1 - 0.3, x1 - 0.1), (y0 + 0.1, y1 - 1.7), (5.5, 5.95)), block((x0 + 0.1, x0 + 0.3), (y0 + 0.1, y1 - 0.1), (5.5, 5.95))]
    trim = [block((x0 - d, x1 + d), (y0 - d, y1 + d), z, 0.03) for d, z in ((0.10, (5.0, 5.12)), (0.28, (5.12, 5.42)))] + _framed(x1, wide, tall, 0.18)
    wall += [block((x1 - 0.02, x1 + 0.04), (a, b), (z, z + 0.42), 0.02) for a, b in ((-16.9, -15.6), (-9.8, -8.3)) for z in np.arange(-0.6, 4.6, 0.5)]
    turret = (x1 - 1.55, x1 + 0.05), (y1 - 1.75, y1 + 0.02)
    wall.append(block(*turret, (5.4, 8.1), 0.02))
    trim += [block((turret[0][0] - d, turret[0][1] + d), (turret[1][0] - d, turret[1][1] + d), z, 0.02) for d, z in ((0.10, (7.75, 7.85)), (0.24, (7.85, 8.1)))]
    cx, cy = sum(turret[0]) / 2, sum(turret[1]) / 2
    trim += [column([(0.72, 8.1), (0.74, 8.4), (0.68, 8.75), (0.50, 9.1), (0.20, 9.3), (0.10, 9.4), (0.17, 9.6), (0.05, 9.8), (0.0, 10.2)], (cx, cy, 0), 24)]
    trim += [column([(0.09, 8.1), (0.05, 8.2), (0.12, 8.35), (0.08, 8.5), (0.0, 8.75)], (cx + a, cy + b, 0), 12) for a in (-0.72, 0.72) for b in (-0.8, 0.8)]
    clock = lathe([(0.0, 0.0), (0.42, 0.0), (0.42, 0.05), (0.0, 0.05)], (turret[0][1] - 0.01, cy, 6.9), (1, 1e-9, 0), 32)
    hands = [moved(block((0, 0.012), (-0.02, 0.02), z), (turret[0][1] + 0.045, cy, 6.9)) for z in ((-0.05, 0.30), (-0.22, 0.03))]
    stone = [block((x0, x1 + 0.05), (y0, y1), (-11.0, -1.3), 0.03)]
    slots = [block((x1 + 0.03, x1 + 0.06), (y - 0.32, y + 0.32), z) for y in (-15.6, -12.7, -9.9) for z in ((-4.3, -2.1), (-6.3, -5.6))]
    glass = [block((x1 - 0.20, x1 - 0.17), wide, tall)]
    bars = [block((x1 - 0.22, x1 - 0.13), (y - 0.02, y + 0.02), tall) for y in np.linspace(*wide, 9)] + [block((x1 - 0.22, x1 - 0.13), wide, (z - 0.02, z + 0.02)) for z in np.linspace(*tall, 7)]
    body, edge, dark = _annex()
    rail = _rail([(x0 + 0.2, y1 - 1.9), (x0 + 0.2, y0 + 0.2), (x1 - 0.2, y0 + 0.2), (x1 - 0.2, y1 - 1.9)], 5.95) + _rail([(ANNEX_X[0], ANNEX_Y[1]), (ANNEX_X[0], ANNEX_Y[0]), (ANNEX_X[1], ANNEX_Y[0]), (ANNEX_X[1], ANNEX_Y[1])], 4.05)
    return [part("Muros", "Enfoscado", *wall, *body), part("Molduras", "Jamba", *trim, *edge), part("Base", "Sillar", *stone), part("Huecos", "Sombra", *slots, *dark), part("Ventanal", "VidrioComercio", *glass),
            part("Carpinteria", "Hierro", *bars, *hands, *rail), part("Reloj", "Esfera", clock)]


def _annex() -> tuple[list[Solid], list[Solid], list[Solid]]:
    (x0, x1), (y0, y1) = ANNEX_X, ANNEX_Y
    walls = [block((x0, x1), (y0, y1), (-11.0, 3.9), 0.05)]
    trim = [block((x0 - d, x1 + d), (y0 - d, y1), z, 0.03) for d, z in ((0.08, (3.45, 3.55)), (0.25, (3.55, 3.95)))] + _framed(x1, (-22.0, -21.4), (1.6, 2.6)) + _framed(x1, (-19.0, -18.4), (1.6, 2.6)) + _framed(x1, (-20.6, -19.8), (-1.6, 0.0), 0.06)
    dark = [block((x1 - 0.02, x1 + 0.012), y, z) for y, z in (((-22.0, -21.4), (1.6, 2.6)), ((-19.0, -18.4), (1.6, 2.6)), ((-20.6, -19.8), (-1.6, 0.0)), ((-19.2, -18.0), (-10.4, -8.2)))]
    trim += [lathe([(0.30, -0.02), (0.37, -0.02), (0.37, 0.04), (0.30, 0.04)], (x1, y, 2.1), (1, 1e-9, 0), 28) for y in (-20.2, -17.7)]
    return walls, trim, dark


def _rail(path: list[tuple[float, float]], z: float) -> list[Solid]:
    points = np.array(path)
    solids: list[Solid] = [tube([(*a, z + h), (*b, z + h)], 0.022, 6) for a, b in zip(points[:-1], points[1:]) for h in (0.12, 0.95)]
    for a, b in zip(points[:-1], points[1:]):
        for t in np.linspace(0, 1, max(2, int(np.linalg.norm(b - a) / 0.14))):
            solids.append(tube([(*(a + (b - a) * t), z + 0.0), (*(a + (b - a) * t), z + 0.95)], 0.008, 5))
    return solids


def bank_walls() -> list[Part]:
    """Muros que sostienen la calle sobre los muelles, a los dos lados del estribo."""
    wall = lambda a, b, low, high, half: sweep([np.array([(a[0] - half, a[1], z), (a[0] + half, a[1], z), (b[0] + half, b[1], z), (b[0] - half, b[1], z)]) for z in (low, high)])
    north, south = ((-1.0, 10.2), (-2.95, 42.5)), ((-1.65, -36.0), (-1.65, -22.7))
    white = [wall(*north, -10.5, 0.55, 0.22), wall(*south, -11.0, -3.7, 0.20)]
    coping = [wall(*north, 0.55, 0.68, 0.30), wall(*south, -3.7, -3.58, 0.28)]
    return [part("Muro", "Jamba", *white), part("Albardilla", "Sillar", *coping)]


PIECES: dict[str, Callable[[], list[Part]]] = {"CapillaCarmen": chapel, "FaroTriana": lighthouse, "MurosOrilla": bank_walls}
