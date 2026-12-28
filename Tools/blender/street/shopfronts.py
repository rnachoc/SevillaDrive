"""Fachadas comerciales: madera, aluminio y taberna, la persiana echada y la luna. Mismo hueco y origen que `facade.shop`."""

from collections.abc import Callable

import numpy as np

from car.parts import Part, solid, sweep

from .facade import reveal, shop
from .shapes import block, column, part, tube

HALF_M, HIGH_M, GLASS_Y = 1.15, 2.6, 0.12


def threshold() -> Part:
    return part("Umbral", "Granito", block((-HALF_M, HALF_M), (-0.06, 0.24), (-0.4, 0.0), 0.012))


def wooden() -> list[Part]:
    """La carpintería de siempre, sin el vidrio: la luna va aparte."""
    return [p for p in shop() if p.name != "Vidrio"]


def metal() -> list[Part]:
    """Perfiles finos de aluminio con el vidrio hasta el suelo y puerta con tirador vertical."""
    w, h, y, f = HALF_M, HIGH_M, GLASS_Y, 0.045
    frame = [block((x - f / 2, x + f / 2), (y - 0.03, y + 0.03), (0.0, h), 0.004) for x in (-w + f / 2, 0.28, w - f / 2)]
    frame += [block((-w, w), (y - 0.03, y + 0.03), (z0, z1), 0.004) for z0, z1 in ((h - 0.32, h - 0.27), (h - 0.05, h))] + [block((-w, 0.28), (y - 0.03, y + 0.03), (0.0, 0.10), 0.004)]
    frame += [block((x0, x1), (y - 0.022, y + 0.022), (z0, z1), 0.004) for x0, x1, z0, z1 in ((0.31, 0.36, 0.01, h - 0.33), (1.05, 1.10, 0.01, h - 0.33), (0.36, 1.05, 0.01, 0.09), (0.36, 1.05, h - 0.38, h - 0.33))]
    box = [block((-w, w), (y - 0.05, y + 0.05), (h - 0.27, h - 0.05), 0.006), *(block((-w, w), (y - 0.054, y - 0.05), (z, z + 0.008)) for z in np.arange(h - 0.25, h - 0.06, 0.03))]
    handle = [tube([(0.42, y - 0.07, 0.80), (0.42, y - 0.07, 1.50)], 0.014, 8), *(tube([(0.42, y - 0.02, z), (0.42, y - 0.07, z)], 0.008, 6) for z in (0.90, 1.40))]
    return [*reveal(2 * w, h, 0.10, sill=False), part("Perfiles", "Chasis", *frame), part("Cajon", "Aluminio", *box), part("Tirador", "Aluminio", *handle), threshold()]


def tavern() -> list[Part]:
    """Taberna: zócalo de azulejo, montante con balaustres y las dos hojas abiertas hacia dentro."""
    w, h, y = HALF_M, HIGH_M, GLASS_Y
    wood = [block((-w, w), (y - 0.05, y + 0.05), (z0, z1), 0.01) for z0, z1 in ((h - 0.12, h), (2.02, 2.10))] + [block((x - 0.045, x + 0.045), (y - 0.05, y + 0.05), (0.0, h), 0.01) for x in (-w + 0.045, 0.28, w - 0.045)]
    wood += [block((-w, 0.28), (-0.10, y + 0.05), (0.90, 0.95), 0.015), block((-0.46, -0.41), (y - 0.03, y + 0.03), (0.95, 2.02), 0.006)]
    wood += [column([(0.012, 2.10), (0.022, 2.16), (0.012, 2.20), (0.020, 2.29), (0.012, 2.38), (0.022, 2.42), (0.012, 2.48)], (x, y - 0.02, 0.0), 10) for x in np.linspace(-w + 0.18, w - 0.18, 14)]
    for x, side in ((0.335, 1), (w - 0.10, -1)):
        wood += [block((x - 0.02, x + 0.02), (y + 0.06, y + 0.46), (0.02, 2.0), 0.006), *(block((x + side * 0.02 - 0.006, x + side * 0.02 + 0.006), (y + 0.12, y + 0.40), (z0, z1), 0.004) for z0, z1 in ((0.15, 0.80), (0.95, 1.80)))]
    tiles = [block((x + 0.004, x + 0.146), (y - 0.055, y - 0.045), (z + 0.004, z + 0.146)) for x in np.arange(-1.06, 0.15, 0.15) for z in np.arange(0.14, 0.80, 0.15)]
    base = [block((-w, 0.28), (y - 0.045, y + 0.05), (0.0, 0.90))]
    return [*reveal(2 * w, h, 0.10, sill=False), part("Carpinteria", "Madera", *wood), part("Zocalo", "Jamba", *base), part("Azulejos", "Azulejo", *tiles), threshold()]


def shut() -> list[Part]:
    """Persiana metálica echada, con sus guías y su cerradura."""
    w, h, y = HALF_M, HIGH_M, GLASS_Y
    path = [(y - 0.012 if k % 2 else y + 0.012, z) for k, z in enumerate(np.arange(0.06, h - 0.24, 0.04))]
    outline = [*path, (y + 0.03, path[-1][1]), (y + 0.03, path[0][1])]
    # Cerrada por detrás: en una lámina abierta el exportador puede dejar las caras mirando hacia dentro.
    slats = solid("Lamas", "Galvanizado", sweep([np.array([(x, a, z) for a, z in outline]) for x in (-w + 0.03, w - 0.03)]))
    rails = [block((x - 0.03, x + 0.03), (y - 0.05, y + 0.04), (0.0, h - 0.24), 0.005) for x in (-w + 0.03, w - 0.03)] + [block((-w, w), (y - 0.08, y + 0.05), (h - 0.26, h), 0.012), block((-w, w), (y - 0.03, y + 0.03), (0.0, 0.07), 0.006)]
    return [*reveal(2 * w, h, 0.10, sill=False), slats, part("Guias", "Chasis", *rails), part("Cerradura", "Aluminio", block((-0.06, 0.06), (y - 0.045, y - 0.03), (0.015, 0.055), 0.004)), threshold()]


def pane() -> list[Part]:
    """Luna: una sola hoja, sin Nanite, porque es transparente."""
    w, h, y = HALF_M - 0.03, HIGH_M - 0.05, GLASS_Y - 0.004
    return [Part("Luna", "Luna", np.array([(-w, y, 0.02), (w, y, 0.02), (w, y, h), (-w, y, h)]), [(0, 1, 2, 3)])]


def pharmacy_cross() -> list[Part]:
    """Cruz de farmacia en banderola, luminosa por las dos caras."""
    y, z, r = -0.52, 0.34, 0.30
    plus = lambda k, half: [block((-half, half), (y - k * r, y + k * r), (z - k * r * 0.36, z + k * r * 0.36)), block((-half, half), (y - k * r * 0.36, y + k * r * 0.36), (z - k * r, z + k * r))]
    arm = [tube([(0, 0, z + dz), (0, y + 0.10, z + dz)], 0.014, 7) for dz in (-0.05, 0.05)] + [block((-0.05, 0.05), (-0.015, 0.0), (z - 0.12, z + 0.12), 0.005)]
    return [part("Caja", "Aluminio", *plus(1.0, 0.055)), part("Luz", "LuzVerde", *plus(0.88, 0.060)), part("Brazo", "Chasis", *arm)]


PIECES: dict[str, Callable[[], list[Part]]] = {"TiendaMadera": wooden, "TiendaMetal": metal, "TiendaTaberna": tavern, "TiendaCerrada": shut, "Luna": pane, "CruzFarmacia": pharmacy_cross}
