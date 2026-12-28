"""Miradores de hierro, terrazas de bloque, balaustradas y otros módulos de fachada vistos en las fotos de referencia.

El origen está en el plano del muro, a la altura del suelo de la planta, con Y negativa hacia la calle.
"""

import numpy as np

from car.parts import Part, Solid, sweep

from .facade import arch, moulding, reveal
from .shapes import bar, block, column, part, ring, tube

GALLERY_OUT_M, GALLERY_M = 0.72, 2.75
TERRACE_OUT_M = 1.15
RAIL_M = 1.02


def _iron_frame(x0: float, x1: float, y: float) -> list[Solid]:
    """Montantes, travesaños y arquillos de un paño del mirador, en el plano `y`."""
    width = x1 - x0
    solids = [block((x - 0.022, x + 0.022), (y - 0.022, y + 0.022), (0.0, GALLERY_M), 0.004) for x in (x0 + 0.022, (x0 + x1) / 2, x1 - 0.022)]
    solids += [block((x0, x1), (y - 0.018, y + 0.018), (z - 0.016, z + 0.016)) for z in (0.05, 0.86, 1.95, 2.30)]
    solids += [block((x - 0.009, x + 0.009), (y - 0.012, y + 0.012), (0.86, 1.95)) for x in (x0 + width / 4, x1 - width / 4)]
    solids += [block((x0, x1), (y - 0.010, y + 0.010), (z - 0.008, z + 0.008)) for z in (1.22, 1.58)]
    solids += [tube([(x, y, 0.05), (x, y, 0.86)], 0.008, 6) for x in np.linspace(x0, x1, 9)[1:-1]]
    half = width / 4
    for center in (x0 + half, x1 - half):
        solids.append(ring((center, y, 2.46), half * 0.42, 0.014, 0.014, 20))
        solids.append(tube([(center + half * 0.94 * np.cos(a), y, 1.97 + 0.31 * np.sin(a)) for a in np.linspace(0, np.pi, 13)], 0.009, 5))
    return solids


def gallery() -> list[Part]:
    """Módulo de 1 m de mirador corrido de hierro y vidrio."""
    out = -GALLERY_OUT_M
    slab = [block((-0.5, 0.5), (out - 0.10, 0.0), (-0.16, -0.05)), block((-0.5, 0.5), (out - 0.05, 0.0), (-0.24, -0.16)), block((-0.5, 0.5), (out - 0.03, 0.0), (-0.05, 0.0))]
    eave = [block((-0.5, 0.5), (out - 0.04, 0.0), (GALLERY_M, GALLERY_M + 0.07)), block((-0.5, 0.5), (out - 0.10, 0.0), (GALLERY_M + 0.07, GALLERY_M + 0.13))]
    glass = [block((-0.5, 0.5), (out + 0.03, out + 0.036), (0.05, GALLERY_M))]
    return [part("Losa", "Recerco", *slab, *eave), part("Hierro", "Hierro", *_iron_frame(-0.5, 0.5, out)), part("Vidrio", "Vidrio", *glass)]


def gallery_end() -> list[Part]:
    """Costado del mirador, simétrico: sirve para los dos extremos."""
    turn = lambda data: (np.column_stack([-(np.asarray(data[0])[:, 1]), np.asarray(data[0])[:, 0] - GALLERY_OUT_M / 2, np.asarray(data[0])[:, 2]]), data[1])
    glass = [block((-0.004, 0.004), (-GALLERY_OUT_M, 0.0), (0.05, GALLERY_M))]
    return [part("Hierro", "Hierro", *(turn(s) for s in _iron_frame(-GALLERY_OUT_M / 2, GALLERY_OUT_M / 2, 0.0))), part("Vidrio", "Vidrio", *glass)]


def sliding_window() -> list[Part]:
    """Puerta corredera de terraza con cajón y persiana."""
    w, h, y = 1.05, 2.2, 0.17
    metal = [block((x0, x1), (y - 0.03, y + 0.03), (0.0, h), 0.004) for x0, x1 in ((-w, -w + 0.05), (-0.04, 0.04), (w - 0.05, w))]
    metal += [block((-w, w), (y - 0.03, y + 0.03), z, 0.004) for z in ((0.0, 0.06), (h - 0.05, h))]
    slats = [block((-w + 0.02, w - 0.02), (0.075 + 0.004 * (k % 2), 0.095), (h - (k + 1) * 0.045, h - k * 0.045 - 0.006)) for k in range(14)]
    return [*reveal(2 * w, h, 0.0, sill=False)[:1], part("Marco", "Aluminio", *metal), part("Vidrio", "Vidrio", block((-w, w), (y, y + 0.008), (0.05, h - 0.05))), part("Persiana", "Persiana", *slats)]


def terrace() -> list[Part]:
    """Módulo de 1 m de terraza de bloque: losa, canto enlucido y barandilla de barrotes."""
    out = -TERRACE_OUT_M
    slab = [block((-0.5, 0.5), (out, 0.0), (-0.20, 0.0)), block((-0.5, 0.5), (out - 0.02, out + 0.12), (-0.28, 0.16))]
    iron = [block((-0.5, 0.5), (out + 0.03, out + 0.08), (RAIL_M - 0.03, RAIL_M), 0.006), block((-0.5, 0.5), (out + 0.04, out + 0.07), (0.24, 0.265))]
    iron += [block((x - 0.007, x + 0.007), (out + 0.045, out + 0.065), (0.16, RAIL_M - 0.03)) for x in np.arange(-0.45, 0.5, 0.1)]
    return [part("Losa", "Recerco", *slab), part("Barandilla", "Hierro", *iron)]


def terrace_end() -> list[Part]:
    """Muro lateral de la terraza."""
    return [part("Costado", "Recerco", block((-0.07, 0.07), (-TERRACE_OUT_M, 0.0), (-0.28, 1.05), 0.01), block((-0.10, 0.10), (-TERRACE_OUT_M - 0.02, 0.0), (1.05, 1.09), 0.006))]


def terrace_awning() -> list[Part]:
    """Toldo de brazos de terraza, a medio extender y con faldón recto."""
    w, top, out, low = 1.25, 2.42, -TERRACE_OUT_M - 0.22, 1.72
    rows = [np.array([(-w, y, z), (w, y, z)]) for y, z in ((-0.12, top), ((out - 0.12) / 2, (top + low) / 2 - 0.02), (out, low), (out - 0.004, low - 0.20))]
    points = np.vstack(rows)
    faces = [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(3)]
    cloth = Part("Lona", "Lona", np.vstack([points, points + [0, 0.004, -0.006]]), faces + [tuple(i + 8 for i in f[::-1]) for f in faces])
    iron = [tube([(-w, -0.10, top + 0.02), (w, -0.10, top + 0.02)], 0.035, 10), tube([(-w, out, low), (w, out, low)], 0.017, 8)]
    iron += [tube([(x, -0.10, top - 0.55), (x, out + 0.02, low)], 0.012, 6) for x in (-w + 0.06, w - 0.06)]
    return [cloth, part("Brazos", "Chapa", *iron)]


def balustrade() -> list[Part]:
    """Tramo de 2 m de balaustrada de piedra."""
    stone = [block((-1.0, 1.0), (-0.12, 0.12), (0.0, 0.14), 0.01), block((-1.0, 1.0), (-0.14, 0.14), (0.82, 0.95), 0.02)]
    profile = [(0.055, 0.14), (0.055, 0.18), (0.035, 0.21), (0.062, 0.34), (0.055, 0.44), (0.030, 0.62), (0.028, 0.70), (0.050, 0.76), (0.050, 0.82)]
    stone += [column(profile, (x, 0.0, 0.0), 10) for x in np.arange(-0.875, 1.0, 0.25)]
    return [part("Balaustrada", "Recerco", *stone)]


def pediment() -> list[Part]:
    """Frontón recto que corona un balcón de 1 m."""
    slope = [bar((side * 0.86, -0.07, 0.0), (0.0, -0.07, 0.34), 0.09, 0.18) for side in (-1, 1)]
    return [part("Fronton", "Recerco", block((-0.88, 0.88), (-0.17, 0.02), (-0.12, 0.0), 0.02), *slope, sweep([np.array([(-0.80, y, 0.0), (0.80, y, 0.0), (0.0, y, 0.31)]) for y in (-0.05, 0.02)]))]


def tiled_hood() -> list[Part]:
    """Tejadillo de tejas sobre un cierro."""
    turns = np.linspace(0, np.pi, 7)
    tiles = []
    for x in np.arange(-0.80, 0.85, 0.16):
        path = [np.column_stack([x + 0.072 * np.cos(turns), np.full(7, y), z + 0.072 * np.sin(turns)]) for y, z in ((-0.78, 0.0), (0.0, 0.42))]
        tiles.append(sweep([np.vstack([row, row[::-1] - [0, 0, 0.014]]) for row in path]))
    board = sweep([np.array([(x, -0.76, -0.05), (x, -0.76, 0.0), (x, 0.0, 0.42), (x, 0.0, -0.05)]) for x in (-0.88, 0.88)])
    return [part("Tejas", "Teja", *tiles), part("Tabla", "Recerco", board)]


def tile_panel() -> list[Part]:
    """Panel vertical de azulejos entre pilastras."""
    return [part("Azulejos", "Azulejo", block((-0.17, 0.17), (-0.02, 0.0), (0.0, 1.5))), part("Cerco", "Recerco", *(block(x, (-0.035, 0.0), z, 0.006) for x, z in (((-0.21, -0.17), (-0.04, 1.54)), ((0.17, 0.21), (-0.04, 1.54)), ((-0.17, 0.17), (-0.04, 0.0)), ((-0.17, 0.17), (1.5, 1.54)))))]


def arcade() -> list[Part]:
    """Módulo de 2,5 m de galería alta de arcos sobre columnas, con la carpintería al fondo."""
    height, depth = 2.7, 0.5
    path = arch(1.9, 2.35)
    outline = np.vstack([path, [(1.25, 0.0), (1.25, height), (-1.25, height), (-1.25, 0.0)]])
    front = sweep([np.column_stack([outline[:, 0], np.full(len(outline), y), outline[:, 1]]) for y in (-0.06, 0.16)])
    shaft = [column([(0.17, 0.0), (0.17, 0.08), (0.11, 0.12), (0.10, 1.10), (0.16, 1.22), (0.18, 1.30)], (x, -0.02, 0.0), 14) for x in (-1.1, 1.1)]
    glass = [block((-1.25, 1.25), (depth, depth + 0.01), (0.0, height))]
    wood = [block((x - 0.03, x + 0.03), (depth - 0.03, depth + 0.02), (0.0, height)) for x in np.linspace(-0.95, 0.95, 5)]
    return [part("Arcos", "Jamba", front, *shaft), part("Rosca", "Recerco", moulding(path, 0.0, 0.10, (-0.085, -0.06))), part("Vidrio", "Vidrio", *glass), part("Marcos", "CarpinteriaClara", *wood)]


PIECES = {
    "Mirador": gallery, "MiradorLado": gallery_end, "Corredera": sliding_window, "Terraza": terrace, "TerrazaLado": terrace_end, "ToldoTerraza": terrace_awning,
    "Balaustrada": balustrade, "Fronton": pediment, "Tejadillo": tiled_hood, "PanelAzulejo": tile_panel, "ArcoGaleria": arcade,
}
