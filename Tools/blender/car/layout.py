"""Despiece de la carrocería: dónde van las juntas, las aberturas y las líneas de carácter.

Los trazos se midieron sobre las fotos de referencia y se dan en metros para el lado izquierdo.
"""

from collections.abc import Sequence

import numpy as np

from . import body
from .panels import FRONT, REAR, SIDE, TOP, View, path_with_corners, rounded
from .shell import Piece, Seam, Sheet, cut

Array = np.ndarray
Path = Sequence[Sequence[float]]

DOOR_GAP, DOOR_RADIUS = 0.0040, 0.0030
FILM = 0.0030

DLO = [(0.745, 0.972), (0.640, 1.060), (0.400, 1.190), (0.160, 1.290), (-0.080, 1.338), (-0.400, 1.352), (-0.700, 1.336), (-0.940, 1.280), (-1.150, 1.185),
       (-1.310, 1.075), (-1.372, 0.985), (-0.700, 0.968), (0.000, 0.957)]
GLASS_FRONT = [(0.545, 0.982), (0.545, 1.092), (0.385, 1.177), (0.150, 1.274), (-0.080, 1.320), (-0.200, 1.328), (-0.182, 0.977)]
GLASS_REAR = [(-0.262, 0.978), (-0.280, 1.332), (-0.400, 1.335), (-0.700, 1.319), (-0.880, 1.279), (-0.965, 0.989)]
GLASS_QUARTER = [(-0.992, 0.990), (-0.908, 1.270), (-0.945, 1.258), (-1.140, 1.168), (-1.290, 1.066), (-1.345, 0.997)]
LAMP = [(2.13, 0.505, 0.560), (2.12, 0.525, 0.625), (2.07, 0.575, 0.682), (1.98, 0.632, 0.722), (1.85, 0.694, 0.748), (1.73, 0.742, 0.762), (1.665, 0.790, 0.750),
        (1.690, 0.830, 0.705), (1.780, 0.830, 0.655), (1.910, 0.780, 0.607), (2.030, 0.690, 0.572), (2.105, 0.590, 0.548)]
LAMP_RADII = (0.012, 0.050, 0.060, 0.030, 0.060, 0.060, 0.035, 0.035, 0.050, 0.060, 0.060, 0.050)
TAIL = [(-1.915, 0.830, 0.880), (-2.000, 0.800, 0.908), (-2.110, 0.755, 0.912), (-2.220, 0.690, 0.882), (-2.310, 0.600, 0.818), (-2.385, 0.505, 0.715), (-2.385, 0.530, 0.685),
        (-2.360, 0.610, 0.668), (-2.300, 0.710, 0.672), (-2.220, 0.790, 0.694), (-2.130, 0.840, 0.725), (-2.020, 0.850, 0.785)]
GRILLE = [(0.0, 0.704), (0.300, 0.703), (0.462, 0.695), (0.470, 0.650), (0.438, 0.565), (0.385, 0.510), (0.270, 0.480), (0.0, 0.468)]
SIDE_INTAKE = [(2.20, 0.425, 0.385), (2.13, 0.570, 0.402), (2.03, 0.725, 0.405), (1.96, 0.800, 0.385), (1.90, 0.835, 0.260), (1.94, 0.800, 0.232), (2.14, 0.530, 0.232), (2.18, 0.490, 0.262)]
CENTRE_INTAKE = [(0.0, 0.330), (0.330, 0.330), (0.375, 0.312), (0.450, 0.215), (0.0, 0.205)]
PLATE_RECESS = [(0.0, 0.888), (0.390, 0.882), (0.345, 0.770), (0.270, 0.712), (0.180, 0.700), (0.0, 0.698)]
REAR_VENT = [(-2.265, 0.790, 0.520), (-2.215, 0.815, 0.485), (-2.150, 0.840, 0.400), (-2.140, 0.845, 0.320), (-2.180, 0.830, 0.285), (-2.195, 0.825, 0.310), (-2.190, 0.825, 0.400)]
PIPE = [(-0.052, 0.036), (0.044, 0.036), (0.062, -0.032), (-0.040, -0.032)]
PIPE_CENTERS = ((0.428, 0.262), (0.562, 0.274))
WINDSCREEN = [(0.945, 0.0), (0.930, 0.350), (0.835, 0.660), (0.780, 0.672), (0.500, 0.602), (0.185, 0.522), (0.150, 0.480), (0.125, 0.0)]
REAR_WINDOW = [(-0.985, 0.0), (-1.010, 0.430), (-1.055, 0.478), (-1.400, 0.520), (-1.640, 0.575), (-1.730, 0.540), (-1.765, 0.300), (-1.775, 0.0)]


class Tracer:
    """Pasa los trazos a la rejilla de la carrocería."""

    def __init__(self, sheet: Sheet) -> None:
        self.sheet = sheet

    def snap(self, path: Path) -> Array:
        """Trazo 3D aproximado, llevado al punto más cercano de la chapa."""
        result = []
        for point in _spread(path):
            place, _, face, _ = self.sheet.tree.find_nearest(tuple(point))
            result.append(self.sheet.near(np.array(place), face))
        return np.array(result)

    def draw(self, view: View, path: Path) -> Array:
        return self.sheet.draw(view, _spread(path))

    def centered(self, grid: Array, *ends: int) -> Array:
        """Lleva los extremos indicados al eje del coche."""
        grid = grid.copy()
        for end in ends:
            grid[end, 1] = 0.0 if grid[end, 1] < self.sheet.points.shape[1] / 2 else self.sheet.points.shape[1] - 1.0
        return grid


def _spread(path: Path, step: float = 0.004) -> Array:
    points = np.array([tuple(p) for p in path], dtype=float)
    lengths = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
    at = np.linspace(0, lengths[-1], max(int(lengths[-1] / step), 2) + 1)
    return np.column_stack([np.interp(at, lengths, points[:, k]) for k in range(points.shape[1])])


def _loop(path: Path, radius: float | Sequence[float]) -> list:
    shape = rounded(path, radius)
    return [*shape, shape[0]]


def smooth(path: Path) -> Array:
    """Curva suave que pasa por los puntos dados."""
    points = np.array(path, dtype=float)
    padded = np.vstack([2 * points[0] - points[1], points, 2 * points[-1] - points[-2]])
    t = np.linspace(0, 1, 10, endpoint=False)[:, None]
    parts = [0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3) for a, b, c, d in zip(padded, padded[1:], padded[2:], padded[3:])]
    return np.vstack([*parts, points[-1:]])


def _glazing(t: Tracer) -> list[Seam]:
    film = lambda grid: Seam(grid, FILM, 0.0015)
    loops = [film(t.draw(SIDE, _loop(shape, radius))) for shape, radius in ((GLASS_FRONT, 0.030), (GLASS_REAR, 0.030), (GLASS_QUARTER, 0.022))]
    trim = Seam(t.draw(SIDE, _loop(DLO, [0.03, *[0.08] * 8, 0.06, 0.035, 0.2, 0.2])), 0.0025, 0.0020)
    screens = [film(t.centered(t.draw(TOP, path_with_corners(shape, 0.07)), 0, -1)) for shape in (WINDSCREEN, REAR_WINDOW)]
    return [trim, *loops, *screens]


def _side(t: Tracer) -> list[Seam]:
    """Puertas, talonera, canaleta del techo y junta de cada aleta con su parachoques."""
    door = lambda grid: Seam(grid, DOOR_GAP, DOOR_RADIUS)
    front = t.draw(SIDE, smooth([(0.811, 0.270), (0.820, 0.420), (0.828, 0.600), (0.812, 0.760), (0.785, 0.880), (0.745, 0.965), (0.700, 0.995)]))
    middle = t.draw(SIDE, path_with_corners([(-0.225, 0.270), (-0.228, 0.760), (-0.222, 0.970), (-0.240, 1.348)], 0.10))
    rear = t.draw(SIDE, smooth([(-1.038, 0.275), (-1.045, 0.420), (-1.075, 0.560), (-1.170, 0.710), (-1.265, 0.825), (-1.325, 0.920), (-1.345, 1.000)]))
    sill = t.draw(SIDE, smooth([(1.080, 0.290), (0.812, 0.294), (0.000, 0.296), (-0.900, 0.302), (-1.068, 0.304)]))
    ditch = t.draw(TOP, smooth([(0.225, 0.485), (0.150, 0.507), (-0.100, 0.516), (-0.500, 0.512), (-0.850, 0.494), (-1.030, 0.468), (-1.090, 0.440)]))
    wing = t.snap(smooth([(1.830, 0.800, 0.690), (1.795, 0.835, 0.655), (1.720, 0.880, 0.646), (1.600, 0.905, 0.622)]))
    quarter = t.snap(smooth([(-2.175, 0.820, 0.708), (-2.120, 0.850, 0.676), (-1.980, 0.880, 0.648), (-1.700, 0.905, 0.604), (-1.640, 0.905, 0.600)]))
    return [door(front), door(middle), door(rear), door(sill), Seam(ditch, 0.0070, 0.0040), door(wing), door(quarter)]


def _covers(t: Tracer) -> list[Seam]:
    """Capó, bandeja del parabrisas y portón del maletero."""
    seam = lambda grid: Seam(grid, DOOR_GAP, DOOR_RADIUS)
    nose = t.centered(t.snap(smooth([(2.13, 0.0, 0.785), (2.12, 0.230, 0.777), (2.09, 0.420, 0.752), (2.055, 0.545, 0.716), (2.045, 0.598, 0.694)])), 0)
    side = t.snap(smooth([(1.80, 0.714, 0.755), (1.700, 0.735, 0.785), (1.500, 0.752, 0.832), (1.250, 0.757, 0.878), (1.000, 0.752, 0.925), (0.880, 0.738, 0.948), (0.850, 0.722, 0.958)]))
    cowl = t.centered(t.snap(smooth([(0.850, 0.722, 0.958), (0.905, 0.640, 0.970), (0.975, 0.350, 0.985), (0.995, 0.0, 0.990)])), -1)
    corner = t.snap([(0.700, 0.750, 0.995), (0.850, 0.722, 0.958), (0.790, 0.610, 1.015)])
    lid = t.snap(path_with_corners([(-1.800, 0.0, 1.085), (-1.795, 0.450, 1.075), (-1.830, 0.625, 1.045), (-1.960, 0.690, 1.010), (-2.180, 0.702, 0.985), (-2.262, 0.688, 0.945),
                                    (-2.330, 0.610, 0.880), (-2.400, 0.500, 0.765), (-2.440, 0.420, 0.680), (-2.465, 0.310, 0.630), (-2.480, 0.120, 0.612), (-2.480, 0.0, 0.610)], 0.09))
    link = t.snap([(-2.385, 0.515, 0.700), (-2.430, 0.435, 0.695)])
    return [seam(nose), seam(side), seam(cowl), seam(corner), seam(t.centered(lid, 0, -1)), seam(link)]


def _openings(t: Tracer) -> list[Seam]:
    """Faros, pilotos, tomas de aire, hueco de la matrícula, rejilla trasera y difusor."""
    lamp = lambda path, radius: Seam(t.snap(_loop(path, radius)), 0.0035, 0.0025)
    mouth = lambda grid: Seam(grid, 0.0020, 0.0070, True)
    centre = lambda view, path, radius: mouth(t.centered(t.draw(view, path_with_corners(path, radius)), 0, -1))
    diffuser = t.centered(t.draw(REAR, smooth([(0.0, 0.440), (0.200, 0.438), (0.360, 0.424), (0.520, 0.386), (0.625, 0.320), (0.680, 0.215)])), 0)
    return [lamp(LAMP, LAMP_RADII), lamp(TAIL, 0.045), centre(FRONT, GRILLE, 0.05), centre(FRONT, CENTRE_INTAKE, 0.03), mouth(t.snap(_loop(SIDE_INTAKE, 0.030))),
            centre(REAR, PLATE_RECESS, 0.045), Seam(t.snap(_loop(REAR_VENT, 0.020)), 0.0020, 0.0050, True), Seam(np.vstack([diffuser, [body.CAP_RINGS + 11.0, body.SILL_ROW]]), DOOR_GAP, DOOR_RADIUS),
            *[mouth(t.draw(REAR, _loop([(y + 1.07 * a, z + 1.09 * b) for a, b in PIPE], 0.018))) for y, z in PIPE_CENTERS]]


def _underside(t: Tracer) -> list[Seam]:
    """Borde de los bajos, pasos de rueda y sus huecos en el suelo."""
    rows = np.array([body.CAP_RINGS + 11.0, len(t.sheet.points) - body.CAP_RINGS - 12.0])
    last = t.sheet.points.shape[1] - 1.0
    edge = lambda grid: Seam(grid, 0.0020, 0.0040, True, True)
    result = [edge(np.array([(rows[0], last), (rows[0], body.SILL_ROW), (rows[1], body.SILL_ROW), (rows[1], last)]))]
    for axle in (body.AXLE_X, -body.AXLE_X):
        arc = t.draw(SIDE, [(axle + body.ARCH_RADIUS * np.cos(a), body.WHEEL_RADIUS + body.ARCH_RADIUS * np.sin(a)) for a in np.linspace(-0.33, np.pi + 0.33, 120)])
        result.append(Seam(np.vstack([[arc[0, 0], body.SILL_ROW], arc, [arc[-1, 0], body.SILL_ROW]]), 0.0020, 0.0060, True, True))
        inner = t.snap([(axle + 0.335, 0.52, body.UNDERBODY_Z), (axle - 0.335, 0.52, body.UNDERBODY_Z)])
        result.append(edge(np.vstack([[arc[0, 0], body.SILL_ROW], [arc[0, 0], inner[0, 1]], [arc[-1, 0], inner[0, 1]], [arc[-1, 0], body.SILL_ROW]])))
    return result


def _creases(t: Tracer) -> list[Array]:
    """Líneas de carácter que la malla debe seguir para que el canto salga limpio."""
    along = lambda curve, start, end: t.draw(SIDE, [(x, float(curve(np.array(x)))) for x in np.linspace(start, end, 60)])
    hood = [(x, float(body.hood_line(x))) for x in np.linspace(1.98, 1.06, 40)]
    return [along(body.shoulder_line, 1.50, -1.05), along(body.haunch_line, -0.75, -2.10), along(body.lower_line, 0.95, -0.95), t.draw(TOP, hood)]


SEEDS = {
    "Capo": (1.50, 0.20, 0.95), "Torpedo": (0.965, 0.10, 1.0), "Techo": (-0.40, 0.20, 1.43), "Costado": (-1.60, 0.88, 0.75), "AletaDelantera": (1.42, 0.90, 0.75),
    "PuertaDelantera": (0.30, 0.90, 0.60), "PuertaTrasera": (-0.60, 0.90, 0.60), "Talonera": (0.0, 0.88, 0.25), "Maletero": (-2.10, 0.20, 1.06),
    "ParagolpesDelantero": (2.20, 0.30, 0.43), "ParagolpesTrasero": (-2.48, 0.20, 0.54), "Difusor": (-2.47, 0.20, 0.36), "Bajos": (0.0, 0.10, 0.165),
    "Parabrisas": (0.60, 0.20, 1.17), "Luneta": (-1.40, 0.20, 1.23), "VentanaDelantera": (0.10, 0.70, 1.12), "VentanaTrasera": (-0.60, 0.70, 1.12), "VentanaFija": (-1.10, 0.70, 1.08),
    "MarcoDelantero": (0.64, 0.74, 1.01), "MarcoTrasero": (-0.947, 0.70, 1.10), "Faro": (1.90, 0.74, 0.67), "Piloto": (-2.20, 0.76, 0.78),
    "FondoParrilla": (2.20, 0.20, 0.60), "FondoCentral": (2.25, 0.20, 0.27), "FondoLateral": (2.07, 0.66, 0.31), "FondoMatricula": (-2.42, 0.20, 0.80), "FondoRejilla": (-2.17, 0.83, 0.38),
}
SINKS = {"Parabrisas": 0.0025, "Luneta": 0.0025, "VentanaDelantera": 0.0060, "VentanaTrasera": 0.0060, "VentanaFija": 0.0060, "Faro": 0.0010, "Piloto": 0.0010,
         "FondoParrilla": 0.085, "FondoCentral": 0.080, "FondoLateral": 0.070, "FondoMatricula": 0.030, "FondoRejilla": 0.035, "CubetaFaro": 0.058, "CubetaPiloto": 0.040}
MATERIALS = {
    "Torpedo": "Negro", "Parabrisas": "Parabrisas", "Difusor": "Carbono", "Bajos": "Hueco", "MarcoDelantero": "Negro", "MarcoTrasero": "Negro", "Faro": "Optica", "Piloto": "OpticaRoja", "CubetaFaro": "Reflector", "CubetaPiloto": "ReflectorRojo",
    **{name: "Cristal" for name in ("Luneta", "VentanaDelantera", "VentanaTrasera", "VentanaFija")},
    **{name: "Hueco" for name in ("FondoParrilla", "FondoCentral", "FondoLateral", "FondoRejilla", "FondoJuntas")},
    **{f"Forro{name}": "Interior" for name in ("Techo", "PuertaDelantera", "PuertaTrasera", "Costado", "MarcoDelantero", "MarcoTrasero")},
}
LINING = 0.030
LININGS = {f"Forro{name}": name for name in ("Techo", "PuertaDelantera", "PuertaTrasera", "Costado", "MarcoDelantero", "MarcoTrasero")}
COPIES = {"CubetaFaro": "Faro", "CubetaPiloto": "Piloto", **LININGS}
OPENINGS = ("CubetaFaro", "CubetaPiloto", "FondoParrilla", "FondoCentral", "FondoLateral", "FondoMatricula", "FondoRejilla")


def pieces(sheet: Sheet, step: float = 0.012) -> dict[str, Piece]:
    tracer = Tracer(sheet)
    seams = _glazing(tracer) + _side(tracer) + _covers(tracer) + _openings(tracer) + _underside(tracer)
    names = {name: tracer.snap([place, place])[0] for name, place in SEEDS.items()}
    # Las tomas se hunden como una cubeta: su pared sube hasta el borde de la abertura.
    depth = lambda name: -SINKS[name] if name in OPENINGS else 0.022
    return cut(sheet, seams, _creases(tracer), names, step, SINKS | dict.fromkeys(LININGS, LINING), depth, COPIES)
