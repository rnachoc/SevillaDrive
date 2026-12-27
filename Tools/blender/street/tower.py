"""Torre del Oro, con la puerta hacia -Y; Z = 0 es el suelo.

El diámetro (15,20 m) y la altura total (36,75 m) están documentados y la planta coincide con ellos. Las demás alturas son
proporciones medidas sobre una fotografía con licencia libre (±0,5 m).
"""

from collections.abc import Callable, Sequence

import numpy as np
from mathutils.geometry import tessellate_polygon

from car.parts import Array, Part, Solid, join, sweep

from .shapes import column, part, tube

SIDES = 12
APOTHEM = 7.60
TOP = 24.0
UPPER_APOTHEM = 2.55
UPPER_TOP = 30.7
MERLONS = 28
UPPER_MERLONS = 20
DEPTH = 0.55
Outline = list[tuple[float, float]]


def polygon(apothem: float, z: float) -> Array:
    turns = (np.arange(SIDES) + 0.5) * 2 * np.pi / SIDES
    r = apothem / np.cos(np.pi / SIDES)
    return np.column_stack([r * np.cos(turns), r * np.sin(turns), np.full(SIDES, z)])


def stack(rows: Sequence[tuple[float, float]]) -> Solid:
    return sweep([polygon(a, z) for a, z in rows])


def arch(center: float, half: float, low: float, high: float, steps: int = 8) -> Outline:
    """Hueco de medio punto."""
    turns = np.linspace(0, np.pi, steps + 1)
    return [(center + half, low), *((center + half * np.cos(a), high - half + half * np.sin(a)) for a in turns), (center - half, low)]


def slot(center: float, half: float, low: float, high: float) -> Outline:
    return [(center + half, low), (center + half, high), (center - half, high), (center - half, low)]


class Side:
    """Cara de la torre: pasa de (avance, altura) a la posición en el espacio."""

    def __init__(self, index: int, apothem: float) -> None:
        turn = index * 2 * np.pi / SIDES - np.pi / 2
        self.out, self.along = np.array([np.cos(turn), np.sin(turn), 0.0]), np.array([-np.sin(turn), np.cos(turn), 0.0])
        self.apothem, self.half = apothem, apothem * np.tan(np.pi / SIDES)

    def at(self, outline: Sequence[tuple[float, float]], out: float = 0.0) -> Array:
        rows = np.array(outline, dtype=float)
        return self.out * (self.apothem + out) + np.outer(rows[:, 0], self.along) + np.outer(rows[:, 1], [0.0, 0.0, 1.0])

    def wall(self, low: float, high: float, holes: Sequence[Outline]) -> Solid:
        """Muro con huecos."""
        loops = [slot(0.0, self.half, low, high), *(hole[::-1] for hole in holes)]
        flat = [[(u, z, 0.0) for u, z in loop] for loop in loops]
        points = np.vstack([self.at(loop) for loop in loops])
        faces = []
        for a, b, c in tessellate_polygon(flat):
            normal = np.cross(points[b] - points[a], points[c] - points[a])
            faces.append((a, b, c) if normal @ self.out > 0 else (a, c, b))
        return points, faces

    def reveal(self, hole: Outline, depth: float = DEPTH) -> Solid:
        """Canto del hueco, del muro hacia dentro."""
        count = len(hole)
        middle = self.at([tuple(np.mean(hole, axis=0))])[0]
        points = np.vstack([self.at(hole), self.at(hole, -depth)])
        faces = []
        for k in range(count):
            quad = (k, (k + 1) % count, count + (k + 1) % count, count + k)
            normal = np.cross(points[quad[1]] - points[quad[0]], points[quad[3]] - points[quad[0]])
            faces.append(quad if normal @ (middle - points[quad[0]]) > 0 else quad[::-1])
        return points, faces

    def panel(self, outline: Outline, out: float) -> Solid:
        """Fondo de un hueco."""
        points = self.at(outline, out)
        normal = np.cross(points[1] - points[0], points[2] - points[0])
        order = tuple(range(len(outline)))
        return points, [order if normal @ self.out > 0 else order[::-1]]

    def slab(self, outline: Outline, out: float, inner: float = -0.05) -> Solid:
        """Resalto macizo sobre el muro."""
        rows = outline if self._turns_out(outline) else outline[::-1]
        return sweep([self.at(rows, d) for d in (inner, out)])

    def _turns_out(self, outline: Outline) -> bool:
        points = self.at(outline)
        return bool(np.cross(points[1] - points[0], points[2] - points[0]) @ self.out > 0)

    def hoop(self, center: float, half: float, low: float, high: float, width: float, out: float) -> Solid:
        """Rosca de un arco, con sus jambas."""
        inner, outer = arch(center, half, low, high), arch(center, half + width, low, high + width)
        pairs = [np.vstack([self.at([a], out), self.at([b], out), self.at([b], -0.03), self.at([a], -0.03)]) for a, b in zip(inner, outer)]
        return sweep(pairs)


def merlon(spot: Array, along: Array, out: Array, size: tuple[float, float, float], tip: float) -> Solid:
    """Almena con remate en punta."""
    half, thick, height = size[0] / 2, size[1] / 2, size[2]
    corners = [(-half, -thick), (half, -thick), (half, thick), (-half, thick)]
    rings = [np.array([spot + along * a * k + out * b * k + [0, 0, h] for a, b in corners]) for k, h in ((1.0, 0.0), (1.0, height), (0.06, height + tip))]
    return sweep(rings if np.cross(along, out)[2] > 0 else [r[::-1] for r in rings])


def battlement(apothem: float, z: float, count: int, size: tuple[float, float, float], tip: float) -> list[Solid]:
    """Almenas a distancias iguales por todo el contorno."""
    corners = polygon(apothem, z)
    side = float(np.linalg.norm(corners[1] - corners[0]))
    result = []
    for s in (np.arange(count) + 0.5) * side * SIDES / count:
        index = int(s // side)
        a, b = corners[index], corners[(index + 1) % SIDES]
        along = (b - a) / side
        result.append(merlon(a + along * (s % side), along, np.array([along[1], -along[0], 0.0]), size, tip))
    return result


def openings(index: int) -> tuple[list[Outline], list[Outline]]:
    """Huecos con ventana y saeteras de una cara."""
    glazed, dark = [arch(0.0, 0.42, 16.8, 18.5)], [slot(0.0, 0.10, 12.6, 14.0)]
    if index % 2 == 0:
        glazed.append(arch(0.0, 0.95, 8.2, 11.4))
    else:
        dark += [slot(0.0, 0.10, 8.6, 10.0), slot(0.0, 0.10, 3.2, 4.6)]
    if index == 0:
        dark.append(arch(0.0, 0.95, 1.1, 4.4))
    return glazed, dark


def _main_body(add: Callable[[str, Solid], None]) -> None:
    add("Hueco", stack([(APOTHEM - DEPTH - 0.02, z) for z in (-3.0, 22.0)]))
    for index in range(SIDES):
        side = Side(index, APOTHEM)
        glazed, dark = openings(index)
        blind = [arch(u, 0.40, 20.2, 21.8) for u in (-0.72, 0.72)]
        add("Tapial", side.wall(-3.0, 19.3, glazed + dark))
        add("LadrilloTorre", side.wall(19.3, TOP, blind))
        for hole in glazed + dark:
            add("Tapial", side.reveal(hole))
        for hole in glazed:
            add("VidrioTorre", side.panel(hole, -DEPTH + 0.04))
            low, high, half = hole[0][1], max(z for _, z in hole), hole[0][0]
            for u in (-half + 0.05, 0.0, half - 0.05):
                add("MaderaTorre", side.slab(slot(u, 0.05, low, high - (0.0 if u == 0.0 else half * 0.75)), -DEPTH + 0.12, -DEPTH))
            add("MaderaTorre", side.slab(slot(0.0, half, low + (high - low) * 0.62, low + (high - low) * 0.62 + 0.09), -DEPTH + 0.12, -DEPTH))
        for hole in dark:
            add("MaderaTorre" if hole[0][1] == 1.1 else "Hueco", side.panel(hole, -DEPTH + 0.02))
        for hole in blind:
            add("LadrilloTorre", side.reveal(hole, 0.28))
            add("LadrilloTorre", side.panel(hole, -0.28))
            add("Hueco", side.panel(slot((hole[0][0] + hole[-1][0]) / 2, 0.17, 20.35, 21.2), -0.27))
        for u in (-0.72, 0.72):
            add("LadrilloTorre", side.hoop(u, 0.50, 20.2, 21.95, 0.11, 0.07))
        for edge in (-1.62, 1.62):
            add("LadrilloTorre", side.slab(slot(edge, 0.07, 19.8, 22.45), 0.07))
        if index % 2 == 0:
            for k in range(13):
                u = -0.88 + k * 1.76 / 12
                add("MaderaTorre", tube(side.at([(u, 8.2), (u, 9.15)], -0.12), 0.022, 6))
            add("MaderaTorre", tube(side.at([(-0.95, 9.17), (0.95, 9.17)], -0.12), 0.04, 6))
    for low, high, out in ((19.25, 19.45, 0.10), (22.45, 22.62, 0.10), (23.75, 24.0, 0.08)):
        add("LadrilloTorre", band(APOTHEM, low, high, out))
    for solid in battlement(APOTHEM - 0.22, TOP, MERLONS, (0.86, 0.44, 0.95), 0.55):
        add("Tapial", solid)
    add("LadrilloTorre", stack([(APOTHEM - 0.44, 22.6), (APOTHEM - 0.44, 22.65)]))
    parapet = [polygon(APOTHEM - 0.44, z)[::-1] for z in (22.6, TOP)]
    add("Tapial", open_band(parapet))
    add("Tapial", open_band([polygon(APOTHEM, TOP), polygon(APOTHEM - 0.44, TOP)]))


def open_band(rings: Sequence[Array]) -> Solid:
    """Tira cerrada sobre sí misma, sin tapas."""
    count = len(rings[0])
    return np.vstack(rings), [(k, (k + 1) % count, count + (k + 1) % count, count + k) for k in range(count)]


def band(apothem: float, low: float, high: float, out: float) -> Solid:
    """Imposta corrida."""
    return stack([(apothem - 0.02, low - out * 0.4), (apothem + out, low), (apothem + out, high), (apothem - 0.02, high + out * 0.4)])


def _upper_body(add: Callable[[str, Solid], None]) -> None:
    add("LadrilloTorre", stack([(UPPER_APOTHEM, 22.5), (UPPER_APOTHEM, UPPER_TOP)]))
    half = UPPER_APOTHEM * np.tan(np.pi / SIDES)
    for index in range(SIDES):
        side = Side(index, UPPER_APOTHEM)
        for u in (-half, half):
            add("LadrilloTorre", side.slab(slot(u * 0.86, half * 0.14, 23.0, 28.9), 0.07))
        add("Hueco" if index % 3 == 0 else "Enfoscado", side.slab(arch(0.0, half * 0.55, 23.6, 26.4), 0.02))
        add("LadrilloTorre", side.hoop(0.0, half * 0.55, 23.6, 26.4, 0.09, 0.06))
        add("AzulejoVerde", side.slab(slot(0.0, half * 0.70, 26.6, 26.95), 0.04))
    add("LadrilloTorre", band(UPPER_APOTHEM, 28.95, 29.15, 0.12))
    add("AzulejoVerde", band(UPPER_APOTHEM, 29.45, 29.55, 0.10))
    add("LadrilloTorre", band(UPPER_APOTHEM, 30.35, 30.6, 0.14))
    for solid in battlement(UPPER_APOTHEM - 0.10, UPPER_TOP, UPPER_MERLONS, (0.42, 0.26, 0.55), 0.22):
        add("Tapial", solid)


def _lantern(add: Callable[[str, Solid], None]) -> None:
    add("LadrilloTorre", column([(1.30, 30.6), (1.30, 32.7), (1.42, 32.78), (1.42, 32.95), (1.34, 33.0), (1.48, 33.3), (1.78, 33.6), (1.98, 33.85), (1.98, 34.0), (1.80, 34.05)], segments=40))
    for turn in np.arange(4) * np.pi / 2:
        out, along = np.array([np.cos(turn), np.sin(turn), 0.0]), np.array([-np.sin(turn), np.cos(turn), 0.0])
        rows = np.array(arch(0.0, 0.36, 30.95, 32.4))
        bend = np.sqrt(np.maximum(1.30**2 - rows[:, 0] ** 2, 0.0))
        rings = [np.outer(bend + d, out) + np.outer(rows[:, 0], along) + np.outer(rows[:, 1], [0, 0, 1.0]) for d in (-0.05, 0.03)]
        add("Hueco", sweep(rings))
    add("Dorado", column([(1.72, 34.0), (1.66, 34.2), (1.46, 34.5), (1.12, 34.78), (0.72, 34.98), (0.42, 35.06), (0.40, 35.10)], segments=40))
    add("LadrilloTorre", column([(0.40, 35.0), (0.40, 35.75), (0.52, 35.82), (0.52, 35.92), (0.22, 36.02), (0.10, 36.10)], segments=16))
    add("Hueco", column([(0.03, 36.05), (0.05, 36.2), (0.16, 36.3), (0.16, 36.4), (0.05, 36.5), (0.025, 36.55), (0.012, 36.75)], segments=12))


def _steps(add: Callable[[str, Solid], None]) -> None:
    """Escalera de la puerta, entre dos pilares con bola."""
    for k in range(6):
        x, z = APOTHEM + 2.4 - k * 0.38, 0.183 * (k + 1)
        add("Tapial", sweep([np.array([(-2.1, 0.3 - APOTHEM, h), (-2.1, -x, h), (2.1, -x, h), (2.1, 0.3 - APOTHEM, h)]) for h in (-0.6, z)]))
    for x in (-2.45, 2.45):
        spot = (x, -APOTHEM - 2.2, -0.6)
        add("LadrilloTorre", column([(0.42, 0.0), (0.42, 1.9), (0.52, 1.95), (0.52, 2.08), (0.30, 2.16)], spot, 4))
        add("Tapial", column([(0.10, 2.14), (0.28, 2.3), (0.33, 2.46), (0.28, 2.64), (0.12, 2.76), (0.03, 2.8)], spot, 16))


def tower() -> list[Part]:
    groups: dict[str, list[Solid]] = {}
    for build in (_main_body, _upper_body, _lantern, _steps):
        build(lambda material, solid: groups.setdefault(material, []).append(solid))
    return [part(material, material, join(solids)) for material, solids in groups.items()]


PIECES = {"TorreOro": tower}
