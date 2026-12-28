"""Mobiliario propio de cada zona, según fotos con licencia libre (docs/REFERENCIAS.md). Medidas estimadas en foto, ±10 %, y sin marcas."""

from collections.abc import Callable

import numpy as np

from car.parts import Part, Solid, lathe, sweep

from .fixtures import _disc, _head
from .lamps import _scroll, lantern, post
from .shapes import bar, block, column, curved, moved, part, ring, tube

UP = (1e-9, 0, 1)
Offset = tuple[float, float, float]


def _spin(data: Solid, degrees: float) -> Solid:
    angle = np.radians(degrees)
    c, s = np.cos(angle), np.sin(angle)
    return np.asarray(data[0], dtype=float) @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]), data[1]


def plaza_lamp() -> list[Part]:
    """Fernandina del Altozano: columna de fundición, cuatro brazos de volutas con farol y otro en lo alto."""
    base = [column([(0.34, -0.1), (0.34, 0.08), (0.29, 0.12), (0.26, 0.30), (0.20, 0.42), (0.19, 1.05), (0.24, 1.10), (0.24, 1.16), (0.17, 1.24), (0.15, 1.95), (0.20, 2.02), (0.15, 2.10), (0.12, 2.16)], segments=16)]
    iron = [*base, *(moved(s, (0, 0, 1.0)) for s in post(3.55, 0.10)[1:]), column([(0.05, 4.45), (0.13, 4.50), (0.15, 4.58), (0.08, 4.66), (0.05, 4.75), (0.05, 5.10), (0.09, 5.14), (0.05, 5.20)], segments=16)]
    parts: list[Part] = []
    for k in range(4):
        arm = [tube(curved([(x, 0, z) for x, z in ((0.05, 4.62), (0.25, 4.82), (0.50, 4.66), (0.74, 4.58), (0.88, 4.72), (0.88, 4.92))]), 0.022, 8), tube(_scroll((0.30, 4.62), 0.16, 1.4, np.pi / 2, -1.0), 0.013, 6), tube(_scroll((0.60, 4.80), 0.10, 1.2, -np.pi / 2, 1.0), 0.010, 6), tube(_scroll((0.17, 4.95), 0.12, 1.3, -np.pi / 2, 1.0), 0.011, 6)]
        iron += [_spin(s, 90.0 * k + 45) for s in arm]
        a = np.radians(90.0 * k + 45)
        parts += lantern((0.88 * np.cos(a), 0.88 * np.sin(a), 4.92), 1.2)
    return [part("Fuste", "Fundicion", *iron), *parts, *lantern((0, 0, 5.20), 1.4)]


def _bell(center: Offset) -> tuple[Solid, Solid]:
    """Campana de chapa y su globo de vidrio."""
    hood = lathe([(0.02, 0.46), (0.05, 0.45), (0.06, 0.36), (0.13, 0.32), (0.14, 0.22), (0.20, 0.16), (0.21, 0.06), (0.30, 0.01), (0.305, 0.0), (0.18, 0.03), (0.10, 0.20)], center, UP, 28)
    globe = column([(0.0, -0.17), (0.08, -0.155), (0.14, -0.10), (0.165, -0.02), (0.165, 0.04), (0.0, 0.05)], center, 20)
    return hood, globe


def twin_lamp() -> list[Part]:
    """Fernandina del paseo de Colón: pedestal de piedra, columna y dos campanas colgadas de volutas."""
    stone = [block((-0.33, 0.33), (-0.33, 0.33), (-0.1, 0.10), 0.02), block((-0.27, 0.27), (-0.27, 0.27), (0.10, 0.92), 0.012), block((-0.33, 0.33), (-0.33, 0.33), (0.92, 1.02), 0.03)]
    iron = [column([(0.24, 1.02), (0.24, 1.08), (0.19, 1.14), (0.15, 1.72), (0.19, 1.78), (0.19, 1.84), (0.10, 1.92), (0.085, 2.05), (0.11, 2.10), (0.075, 2.18), (0.058, 4.25), (0.10, 4.30), (0.10, 4.36), (0.055, 4.42), (0.045, 5.05), (0.07, 5.10), (0.03, 5.16)], segments=18)]
    for k in range(4):
        iron.append(_spin(tube(curved([(0.24, 0, 1.06), (0.33, 0, 1.18), (0.24, 0, 1.40), (0.16, 0, 1.66)]), 0.016, 6), 90.0 * k + 45))
    glow = []
    for side in (-1.0, 1.0):
        iron += [tube(curved([(side * x, 0, z) for x, z in ((0.04, 4.42), (0.10, 4.72), (0.38, 4.86), (0.72, 4.88))]), 0.022, 8), tube(_scroll((side * 0.30, 5.02), 0.17, 1.5, -np.pi / 2, side), 0.014, 6), tube(_scroll((side * 0.17, 5.30), 0.13, 1.4, -np.pi / 2, side), 0.012, 6),
                 tube(_scroll((side * 0.09, 5.56), 0.08, 1.3, -np.pi / 2, side), 0.010, 6), column([(0.012, 4.80), (0.05, 4.86), (0.05, 4.90), (0.012, 4.97), (0.0, 5.02)], (side * 0.74, 0, 0), 10), tube([(side * 0.74, 0, 4.82), (side * 0.74, 0, 4.66)], 0.010, 6)]
        hood, globe = _bell((side * 0.74, 0, 4.22))
        iron.append(hood)
        glow.append(globe)
    iron.append(column([(0.02, 5.16), (0.04, 5.40), (0.02, 5.62), (0.045, 5.70), (0.0, 5.82)], segments=10))
    return [part("Pedestal", "Sillar", *stone), part("Fuste", "ChapaVerde", *iron), part("Luz", "LuzFarol", *glow)]


def mast_lamp() -> list[Part]:
    """Mástil granate de avenida, con el brazo en curva y la luminaria clara."""
    path = curved([(0, 0, 6.6), (0, 0, 8.4), (0, -0.55, 9.35), (0, -1.55, 9.72), (0, -2.15, 9.78)])
    pole = [column([(0.17, -0.1), (0.17, 0.02), (0.105, 0.03), (0.100, 1.05), (0.090, 1.10), (0.060, 6.62), (0.0, 6.63)], segments=20), tube(path, 0.052, 10)]
    head = sweep([np.array([(-w, y, z), (w, y, z), (w * 0.8, y, z + h), (-w * 0.8, y, z + h)]) for y, w, z, h in ((-2.00, 0.07, 9.73, 0.09), (-2.18, 0.15, 9.71, 0.13), (-2.70, 0.17, 9.73, 0.10), (-2.92, 0.09, 9.76, 0.04))])
    return [part("Columna", "HierroGranate", *pole), part("Luminaria", "Chapa", head), part("Luz", "LuzFarol", block((-0.12, 0.12), (-2.66, -2.20), (9.700, 9.716), 0.002))]


def _gantry(side: float) -> list[Part]:
    """Báculo verde de semáforo, con el brazo en curva sobre la calzada."""
    arm = curved([(0, 0, 1.0), (0, 0, 4.6), (side * 0.55, 0, 5.65), (side * 1.9, 0, 5.85), (side * 4.1, 0, 5.85)])
    pole = [column([(0.13, -0.1), (0.13, 0.03), (0.075, 0.04), (0.075, 1.02), (0.0, 1.03)], segments=18), tube(arm, 0.062, 10), block((side * 3.95 - 0.03, side * 3.95 + 0.03), (-0.08, 0.02), (5.55, 5.95), 0.006)]
    colors = ("LuzApagadaRoja", "LuzApagadaAmbar", "LuzVerde")
    high = [p._replace(name=f"Alto{p.name}", vertices=np.asarray(p.vertices) + (side * 3.95, 0.02, 0.0)) for p in _head(5.05, colors, 0.30, -0.26)]
    screen = sweep([np.array([(side * 3.95 - w, y, 4.93), (side * 3.95 + w, y, 4.93), (side * 3.95 + w, y, 6.30), (side * 3.95 - w, y, 6.30)]) for w, y in ((0.36, -0.085), (0.36, -0.075))])
    return [part("Baculo", "ChapaVerde", *pole), part("Pantalla", "Chasis", screen), *high, *_head(2.35, colors, 0.21, -0.27)]


def kiosk() -> list[Part]:
    """Quiosco verde del Altozano: cuerpo ochavado, alero y cúpula. Los carteles son inventados y sin texto."""
    turns = np.arange(8) * np.pi / 4 + np.pi / 8
    ring8 = lambda r, z: np.column_stack([r * np.cos(turns), r * np.sin(turns), np.full(8, z)])
    green = [sweep([ring8(r, z) for r, z in ((1.12, -0.05), (1.12, 0.14), (1.02, 0.16), (1.02, 0.82), (1.07, 0.86), (1.07, 0.92), (0.98, 0.94), (0.98, 2.48), (1.05, 2.52), (1.10, 2.62))]),
             sweep([ring8(r, z) for r, z in ((1.05, 2.60), (1.78, 2.66), (1.80, 2.74), (0.80, 3.10), (0.62, 3.14), (0.62, 3.20), (0.40, 3.20))]),
             column([(0.64, 3.18), (0.62, 3.30), (0.52, 3.52), (0.34, 3.68), (0.16, 3.76), (0.0, 3.78)], segments=28)]
    top = column([(0.10, 3.75), (0.16, 3.80), (0.14, 3.88), (0.05, 3.95), (0.0, 3.96)], segments=16)
    frames, posters, shapes = [], [], []
    reach = 0.98 * np.cos(np.pi / 8)
    for k in range(8):
        turn = 45.0 * k
        frames += [_spin(block((x0, x1), (-reach - 0.03, -reach), (z0, z1), 0.004), turn) for x0, x1, z0, z1 in ((-0.34, -0.29, 1.02, 2.40), (0.29, 0.34, 1.02, 2.40), (-0.29, 0.29, 1.02, 1.07), (-0.29, 0.29, 2.35, 2.40))]
        posters.append((k, _spin(block((-0.29, 0.29), (-reach - 0.012, -reach), (1.07, 2.35)), turn)))
        shapes += [_spin(s, turn) for s in ((_disc(0.17, (0.0, 1.86), (-reach - 0.016, -reach - 0.012), 24), block((-0.22, 0.22), (-reach - 0.016, -reach - 0.012), (1.20, 1.26)), block((-0.22, 0.10), (-reach - 0.016, -reach - 0.012), (1.32, 1.36))) if k % 2 else (bar((-0.22, -reach - 0.014, 1.45), (0.20, -reach - 0.014, 2.15), 0.10, 0.004), block((-0.20, 0.20), (-reach - 0.016, -reach - 0.012), (1.18, 1.28))))]
    split = lambda n: [s for k, s in posters if k % 4 == n]
    return [part("Cuerpo", "ChapaVerde", *green), part("Marcos", "Chasis", *frames), part("Remate", "Barro", top), part("CartelA", "SenalRoja", *split(0)), part("CartelB", "SenalAzul", *split(1)), part("CartelC", "ChapaAmarilla", *split(2)), part("CartelD", "RotuloVerde", *split(3)), part("Dibujos", "SenalBlanca", *shapes)]


def plaza_railing() -> list[Part]:
    """Barandilla del Altozano, módulo de 2 m: dos tubos y barrotes con rombos y discos."""
    iron = [tube([(-1, 0, z), (1, 0, z)], r, 8) for z, r in ((1.0, 0.024), (0.14, 0.016))] + [tube([(-1, 0, -0.05), (-1, 0, 1.0)], 0.024, 8)]
    for k, x in enumerate(np.arange(-0.75, 1.0, 0.25)):
        iron.append(tube([(x, 0, 0.14), (x, 0, 1.0)], 0.009, 6))
        if k % 4 == 1:
            iron.append(tube([(x + 0.12 * a, 0, 0.60 + 0.15 * b) for a, b in ((1, 0), (0, 1), (-1, 0), (0, -1))], 0.008, 5, True))
        elif k % 4 == 3:
            iron += [ring((x, 0, 0.60), 0.115, 0.016, 0.016, 24), _disc(0.10, (x, 0.60), (-0.004, 0.004), 24)]
    return [part("Barandilla", "GrisFarola", *iron)]


def slim_bollard() -> list[Part]:
    """Bolardo cilíndrico del paseo de Colón, con la banda clara."""
    return [part("Bolardo", "GrisFarola", column([(0.055, -0.1), (0.055, 0.86), (0.05, 0.89), (0.0, 0.90)], segments=16), column([(0.075, 0.0), (0.075, 0.02), (0.056, 0.03)], segments=16)), part("Banda", "SenalBlanca", column([(0.0565, 0.70), (0.0565, 0.80)], segments=16))]


def poster_board() -> list[Part]:
    """Soporte publicitario de dos caras con cartel inventado y sin texto."""
    body = [block((-0.66, 0.66), (-0.10, 0.10), (0.42, 2.62), 0.03), block((-0.42, 0.42), (-0.07, 0.07), (-0.05, 0.42), 0.02)]
    faces = [block((-0.58, 0.58), (s * 0.103 - 0.003, s * 0.103 + 0.003), (0.52, 2.52)) for s in (-1, 1)]
    drawing = [s for side in (-1, 1) for s in (_disc(0.30, (0.0, 1.75), (side * 0.108 - 0.002, side * 0.108 + 0.002), 32), *(block((-0.42, w), (side * 0.108 - 0.002, side * 0.108 + 0.002), (z, z + 0.07)) for w, z in ((0.42, 0.95), (0.20, 0.80), (0.30, 0.65))))]
    return [part("Cuerpo", "GrisFarola", *body), part("Cartel", "RotuloCrema", *faces), part("Dibujo", "RotuloAzul", *drawing)]


def bus_shelter() -> list[Part]:
    """Marquesina de 4 m, abierta hacia la calzada, con banco. El vidrio es opaco, como el resto de los del mapa."""
    steel = [block((x - 0.04, x + 0.04), (y - 0.04, y + 0.04), (-0.05, 2.45), 0.008) for x in (-1.95, 0.0, 1.95) for y in (0.60,)] + [block((-2.1, 2.1), (-0.75, 0.75), (2.45, 2.56), 0.02)]
    steel += [block((-1.91, 1.91), (0.585, 0.615), (z, z + 0.05), 0.004) for z in (0.20, 2.30)]
    glass = [block((x0 + 0.05, x1 - 0.05), (0.596, 0.604), (0.25, 2.30)) for x0, x1 in ((-1.95, 0.0), (0.0, 1.95))]
    seat = [block((-1.5, 1.5), (0.12, 0.46), (0.45, 0.49), 0.01), *(block((x - 0.03, x + 0.03), (0.20, 0.40), (0.0, 0.45), 0.005) for x in (-1.2, 0.0, 1.2))]
    panel = [block((1.90, 2.02), (-0.62, 0.56), (0.35, 2.30), 0.02)]
    poster = [block((1.895, 1.90), (-0.54, 0.48), (0.47, 2.18)), block((2.02, 2.025), (-0.54, 0.48), (0.47, 2.18))]
    return [part("Estructura", "GrisFarola", *steel, *panel), part("Vidrio", "Vidrio", *glass), part("Banco", "Madera", *seat), part("Cartel", "RotuloGranate", *poster)]


def bus_stop() -> list[Part]:
    """Poste de parada con placa y horario, sin rótulos."""
    return [part("Poste", "GrisFarola", column([(0.10, -0.05), (0.10, 0.02), (0.035, 0.03), (0.035, 2.75), (0.0, 2.77)], segments=14)), part("Placa", "SenalRoja", block((-0.26, 0.26), (-0.055, -0.035), (2.15, 2.70), 0.006)), part("Fondo", "SenalBlanca", block((-0.21, 0.21), (-0.058, -0.054), (2.20, 2.42)), block((-0.15, 0.15), (-0.05, -0.035), (1.10, 1.60), 0.004))]


def bike_rack() -> list[Part]:
    """Tres horquillas en U."""
    return [part("Horquillas", "Galvanizado", *(tube(curved([(x, -0.38, -0.05), (x, -0.38, 0.80), (x, 0.38, 0.80), (x, 0.38, -0.05)], 2), 0.024, 8) for x in (-0.8, 0.0, 0.8)))]


def _bicycle(x: float) -> dict[str, list[Solid]]:
    """Bicicleta de alquiler, con la rueda delantera hacia +Y."""
    wheel = lambda y: _spin(ring((0, 0, 0.33), 0.33, 0.035, 0.035, 28), 90)
    place = lambda s, y=0.0: moved(s, (x, y, 0))
    tyres = [place(wheel(0), y) for y in (-0.52, 0.52)]
    spokes = [place(tube([(0, 0.31 * np.cos(a), 0.33 + 0.31 * np.sin(a)), (0, -0.31 * np.cos(a), 0.33 - 0.31 * np.sin(a))], 0.0025, 4), y) for y in (-0.52, 0.52) for a in np.arange(6) * np.pi / 6]
    frame = [place(tube(path, 0.022, 7)) for path in ([(0, 0.52, 0.33), (0, 0.40, 0.92), (0, 0.38, 1.00)], [(0, 0.42, 0.78), (0, 0.12, 0.42), (0, -0.05, 0.30)], [(0, -0.05, 0.30), (0, -0.20, 0.82)], [(0, -0.52, 0.33), (0, -0.05, 0.30)], [(0, -0.52, 0.33), (0, -0.17, 0.70)])]
    dark = [place(tube(curved([(-0.28, 0.26, 1.04), (-0.12, 0.38, 1.03), (0.12, 0.38, 1.03), (0.28, 0.26, 1.04)], 2), 0.014, 6)), place(sweep([np.array([(-w, y, 0.86), (w, y, 0.86), (w * 0.7, y, 0.91), (-w * 0.7, y, 0.91)]) for y, w in ((-0.36, 0.09), (-0.24, 0.10), (-0.06, 0.03))])), place(tube([(-0.09, -0.05, 0.14), (0, -0.05, 0.30), (0.09, -0.05, 0.46)], 0.010, 5))]
    basket = [place(block((-0.16, 0.16), (0.44, 0.68), (0.80, 1.00), 0.01))]
    return {"Goma": tyres, "Galvanizado": spokes, "SenalBlanca": frame, "Chasis": dark + basket}


def bike_station() -> list[Part]:
    """Estación de bicicletas públicas: bornes, tótem y cuatro bicicletas. Sin marca del servicio."""
    docks = [s for k in range(8) for s in (block((0.75 * k - 2.69, 0.75 * k - 2.56), (0.62, 0.80), (-0.05, 0.78), 0.03),)]
    totem = [block((3.05, 3.55), (0.55, 0.80), (-0.05, 2.15), 0.04)]
    groups: dict[str, list[Solid]] = {}
    for k in (0, 1, 3, 6):
        for material, solids in _bicycle(0.75 * k - 2.62).items():
            groups.setdefault(material, []).extend(solids)
    return [part("Bornes", "GrisFarola", *docks, *totem), part("Pantalla", "RotuloAzul", block((3.12, 3.48), (0.545, 0.55), (1.35, 1.95))), *(part(f"Bici{name}", name, *solids) for name, solids in groups.items())]


def recycling() -> list[Part]:
    """Tres contenedores de reciclaje con la tapa curva: papel, envases y vidrio."""
    turns = np.linspace(0, np.pi, 11)
    result = []
    for x, name, color in ((-1.75, "Papel", "RotuloAzul"), (0.0, "Envases", "ChapaAmarilla"), (1.75, "Vidrio", "RotuloVerde")):
        shape = lambda k: np.vstack([[(0.62 * k, 0.12), (-0.62 * k, 0.12)], np.column_stack([-0.66 * k * np.cos(turns), 1.02 + 0.52 * k * np.sin(turns)])])
        hull = sweep([np.column_stack([x + shape(k)[:, 0] * 1.18, np.full(13, y), shape(k)[:, 1]]) for k, y in ((0.94, -0.66), (1.0, -0.60), (1.0, 0.60), (0.94, 0.66))])
        result += [part(name, color, hull), part(f"Boca{name}", "Sombra", _disc(0.15, (x, 1.12), (-0.672, -0.655), 20)), part(f"Patas{name}", "Chasis", *(block((x + a - 0.06, x + a + 0.06), (b - 0.06, b + 0.06), (0.0, 0.14)) for a in (-0.6, 0.6) for b in (-0.5, 0.5)))]
    return result


def waste_bin() -> list[Part]:
    """Contenedor de basura de carga lateral, beis con tapa oscura."""
    hull = sweep([np.array([(-w, -d, z), (w, -d, z), (w, d, z), (-w, d, z)]) for w, d, z in ((0.82, 0.50, 0.12), (0.92, 0.60, 0.40), (0.94, 0.64, 1.25))])
    lid = sweep([np.array([(x, -0.66, 1.25), (x, 0.66, 1.25), (x, 0.50, 1.46), (x, -0.40, 1.50)]) for x in (-0.96, 0.96)])
    ribs = [block((x - 0.03, x + 0.03), (-0.655, -0.60), (0.42, 1.22), 0.006) for x in np.linspace(-0.75, 0.75, 6)]
    return [part("Cuba", "RotuloCrema", hull, *ribs), part("Tapa", "Chasis", lid), part("Pedal", "Galvanizado", tube([(-0.5, -0.60, 0.16), (-0.5, -0.74, 0.12), (0.5, -0.74, 0.12), (0.5, -0.60, 0.16)], 0.016, 6)), part("Ruedas", "Goma", *(block((x - 0.05, x + 0.05), (y - 0.09, y + 0.09), (0.0, 0.16), 0.03) for x in (-0.7, 0.7) for y in (-0.4, 0.4)))]


def flagpole(colors: tuple[str, str, str]) -> list[Part]:
    """Mástil del muelle, de unos 9 m, con bandera de tres franjas."""
    pole = [column([(0.16, -0.05), (0.16, 0.03), (0.075, 0.05), (0.07, 1.2), (0.035, 8.9), (0.06, 8.95), (0.0, 9.05)], segments=12)]
    parts = [part("Mastil", "SenalBlanca", *pole)]
    for k, color in enumerate(colors):
        low, high = 8.66 - 0.27 * k - 0.27, 8.66 - 0.27 * k
        fold = [(x, 0.09 * np.sin(4.6 * x) * x, -0.16 * x) for x in np.linspace(0.04, 1.24, 13)]
        cloth = sweep([np.array([(x, y - 0.004, low + z), (x, y + 0.004, low + z), (x, y + 0.004, high + z), (x, y - 0.004, high + z)]) for x, y, z in fold])
        parts.append(part(f"Franja{k}", color, cloth))
    return parts


PIECES: dict[str, Callable[[], list[Part]]] = {
    "FarolaAltozano": plaza_lamp, "FarolaDoble": twin_lamp, "FarolaAlta": mast_lamp, "SemaforoBaculo": lambda: _gantry(-1.0), "SemaforoBaculoD": lambda: _gantry(1.0), "Quiosco": kiosk, "BarandillaAltozano": plaza_railing,
    "BolardoFino": slim_bollard, "Mupi": poster_board, "Marquesina": bus_shelter, "PosteParada": bus_stop, "Aparcabicis": bike_rack, "EstacionBici": bike_station, "Reciclaje": recycling, "Contenedor": waste_bin,
    "Mastil": lambda: flagpole(("ChapaVerde", "SenalBlanca", "ChapaVerde")), "MastilRojo": lambda: flagpole(("SenalRoja", "ChapaAmarilla", "SenalRoja")),
}
LIGHTS = {"FarolaAltozano": [(0.0, 0.0, 5.55)], "FarolaDoble": [(0.0, 0.0, 4.10)], "FarolaAlta": [(0.0, -2.45, 9.60)]}
