"""Mobiliario de la vía pública: semáforos, señales, papeleras, tapas, alcorques y farolas altas. Medidas de catálogo, ±10 %, y sin marcas."""

from collections.abc import Callable

import numpy as np

from car.parts import Part, Solid, lathe, sweep

from .shapes import bar, block, column, curved, part, tube


def _disc(radius: float, center: tuple[float, float], depth: tuple[float, float], sides: int = 32, turn: float = 0.0) -> Solid:
    """Placa redonda o poligonal de cara a −Y."""
    turns = np.linspace(0, 2 * np.pi, sides, endpoint=False) + turn
    rim = lambda y: np.column_stack([center[0] + radius * np.cos(turns), np.full(sides, y), center[1] + radius * np.sin(turns)])
    return sweep([rim(depth[1]), rim(depth[0])])


def _pole(height: float, radius: float) -> list[Solid]:
    return [column([(radius, -0.1), (radius, height), (radius * 0.6, height + 0.02), (0.0, height + 0.025)], segments=16), column([(radius * 2.4, 0.0), (radius * 2.4, 0.015), (radius * 1.2, 0.03)], segments=16)]


def _head(z: float, colors: tuple[str, ...], size: float, y: float) -> list[Part]:
    """Cabeza de semáforo con viseras; solo luce la última lente."""
    step = size * 1.28
    tall = step * len(colors)
    parts = [part("Caja", "Chasis", block((-size * 0.68, size * 0.68), (y, y + 0.17), (z, z + tall), 0.02))]
    for k, color in enumerate(colors):
        middle = z + tall - (k + 0.5) * step
        parts.append(part(f"Lente{k}", color, _disc(size * 0.46, (0, middle), (y - 0.006, y + 0.01))))
        turns = np.linspace(-0.25, np.pi + 0.25, 15)
        hood = lambda r: np.column_stack([r * np.cos(turns), np.zeros(15), middle + r * np.sin(turns)])
        outer, inner = hood(size * 0.53), hood(size * 0.50)
        shape = np.concatenate([outer, inner[::-1]])
        parts.append(part(f"Visera{k}", "Chasis", sweep([shape + (0, y - 0.16, 0), shape + (0, y, 0)])))
    return parts


def traffic_light() -> list[Part]:
    """Semáforo de báculo bajo, con tres luces a 2,3 m y el de peatones al costado."""
    parts = [part("Poste", "Galvanizado", *_pole(3.35, 0.05), block((-0.03, 0.03), (-0.10, 0.0), (2.55, 2.60), 0.004), block((-0.03, 0.03), (-0.10, 0.0), (3.05, 3.10), 0.004))]
    parts += _head(2.35, ("LuzApagadaRoja", "LuzApagadaAmbar", "LuzVerde"), 0.21, -0.25)
    return parts


def bin_() -> list[Part]:
    """Papelera cilíndrica de chapa sobre poste, con tapa."""
    body = column([(0.0, 0.32), (0.17, 0.32), (0.18, 0.34), (0.19, 0.86), (0.20, 0.87), (0.20, 0.90), (0.185, 0.90), (0.175, 0.40), (0.0, 0.40)], segments=28)
    lid = column([(0.21, 1.02), (0.215, 1.04), (0.17, 1.10), (0.05, 1.13), (0.0, 1.135)], segments=28)
    legs = [bar((0.19 * np.cos(a), 0.19 * np.sin(a), 0.86), (0.19 * np.cos(a), 0.19 * np.sin(a), 1.04), 0.03, 0.006) for a in (np.pi / 4 + k * np.pi / 2 for k in range(4))]
    return [part("Cubo", "ChapaVerde", body, lid), part("Patas", "Galvanizado", *legs, column([(0.035, -0.1), (0.035, 0.33)], segments=12), column([(0.10, 0.0), (0.10, 0.012), (0.03, 0.02)], segments=16))]


def _sign(*faces: Part, height: float = 2.75) -> list[Part]:
    clamps = [block((-0.05, 0.05), (-0.045, 0.03), (z, z + 0.035), 0.004) for z in (height - 0.42, height - 0.18)]
    return [part("Poste", "Galvanizado", *_pole(height, 0.03), *clamps), *faces]


def crossing_sign() -> list[Part]:
    """Paso de peatones (S-13): cuadrado azul con triángulo blanco y figura."""
    z, y = 2.42, -0.05
    square = block((-0.30, 0.30), (y, y + 0.006), (z - 0.30, z + 0.30), 0.002)
    white = sweep([np.array([(-0.24, w, z - 0.20), (0.24, w, z - 0.20), (0.0, w, z + 0.235)]) for w in (y, y - 0.002)])
    figure = [_disc(0.028, (0.0, z + 0.10), (y - 0.004, y), 14)]
    for a, b in (((0.0, 0.07), (-0.005, -0.04)), ((-0.005, -0.04), (0.06, -0.15)), ((-0.005, -0.04), (-0.065, -0.15)), ((0.0, 0.05), (0.06, -0.01)), ((0.0, 0.05), (-0.055, -0.01))):
        figure.append(bar((a[0], y - 0.003, z + a[1]), (b[0], y - 0.003, z + b[1]), 0.026, 0.003))
    stripes = [block((x, x + 0.03), (y - 0.004, y - 0.001), (z - 0.185, z - 0.165), 0.0005) for x in (-0.15, -0.09, -0.03, 0.03, 0.09, 0.14)]
    return _sign(part("Placa", "SenalAzul", square), part("Triangulo", "SenalBlanca", white), part("Figura", "SenalNegra", *figure, *stripes))


def parking_sign() -> list[Part]:
    """Estacionamiento prohibido (R-308): disco azul con orla y diagonal rojas."""
    z, y = 2.42, -0.05
    slash = bar((-0.17, y - 0.003, z + 0.17), (0.17, y - 0.003, z - 0.17), 0.055, 0.003)
    return _sign(part("Orla", "SenalRoja", _disc(0.30, (0, z), (y, y + 0.006)), slash), part("Fondo", "SenalAzul", _disc(0.235, (0, z), (y - 0.002, y))))


def speed_sign() -> list[Part]:
    """Velocidad máxima 30 (R-301)."""
    z, y = 2.42, -0.05
    segments = {"3": "abcdg", "0": "abcdef"}
    boxes = {"a": (0, 0.09, 1), "b": (0.045, 0.045, 0), "c": (0.045, -0.045, 0), "d": (0, -0.09, 1), "e": (-0.045, -0.045, 0), "f": (-0.045, 0.045, 0), "g": (0, 0, 1)}
    digits = []
    for shift, digit in ((-0.075, "3"), (0.075, "0")):
        for key in segments[digit]:
            x, dz, flat = boxes[key]
            half = (0.057, 0.013) if flat else (0.013, 0.057)
            digits.append(block((shift + x - half[0], shift + x + half[0]), (y - 0.004, y - 0.001), (z + dz - half[1], z + dz + half[1]), 0.0005))
    return _sign(part("Orla", "SenalRoja", _disc(0.30, (0, z), (y, y + 0.006))), part("Fondo", "SenalBlanca", _disc(0.235, (0, z), (y - 0.002, y))), part("Cifras", "SenalNegra", *digits))


def _bumps(half: float, step: float, radius: float | None = None) -> list[Solid]:
    spots = np.arange(-half + step / 2, half, step)
    return [block((x - step * 0.32, x + step * 0.32), (y - step * 0.12, y + step * 0.12), (0.006, 0.011), 0.001) for i, x in enumerate(spots) for j, y in enumerate(spots) if radius is None or np.hypot(x, y) < radius]


def manhole() -> list[Part]:
    """Tapa redonda de fundición con relieve, a ras del suelo."""
    return [part("Tapa", "Fundicion", column([(0.36, -0.04), (0.36, 0.008), (0.312, 0.008), (0.310, 0.001), (0.302, 0.001), (0.300, 0.006), (0.0, 0.006)], segments=40), *_bumps(0.28, 0.07, 0.25))]


def hatch() -> list[Part]:
    """Arqueta cuadrada de 40 cm."""
    return [part("Tapa", "Fundicion", block((-0.24, 0.24), (-0.24, 0.24), (-0.04, 0.003), 0.001), block((-0.20, 0.20), (-0.20, 0.20), (0.0, 0.006), 0.002), *_bumps(0.19, 0.063))]


def drain() -> list[Part]:
    """Imbornal: rejilla de barras junto al bordillo, 60 × 32 cm."""
    frame = [block((-0.32, 0.32), (y, y + 0.03), (-0.05, 0.004), 0.002) for y in (-0.18, 0.15)] + [block((x, x + 0.03), (-0.18, 0.18), (-0.05, 0.004), 0.002) for x in (-0.32, 0.29)]
    bars = [block((x, x + 0.022), (-0.15, 0.15), (-0.04, 0.003), 0.002) for x in np.arange(-0.27, 0.27, 0.047)]
    return [part("Rejilla", "Fundicion", *frame, *bars), part("Fondo", "Sombra", block((-0.29, 0.29), (-0.15, 0.15), (-0.06, 0.0005), 0.0003))]


def tree_pit() -> list[Part]:
    """Alcorque de un metro: cerco de granito y tierra."""
    half, wide = 0.50, 0.10
    kerb = [block((-half - wide, half + wide), (s * half, s * half + s * wide)[:: int(s)], (-0.06, 0.012), 0.004) for s in (-1, 1)]
    kerb += [block((s * half, s * half + s * wide)[:: int(s)], (-half, half), (-0.06, 0.012), 0.004) for s in (-1, 1)]
    grid = np.linspace(-half, half, 9)
    rows = [np.column_stack([grid, np.full(9, y), 0.004 + 0.012 * np.sin(grid * 9 + y * 7) * np.cos(y * 8)]) for y in grid]
    points = np.concatenate(rows)
    faces = [(i * 9 + j, i * 9 + j + 1, (i + 1) * 9 + j + 1, (i + 1) * 9 + j) for i in range(8) for j in range(8)]
    return [part("Cerco", "Granito", *kerb), part("Tierra", "TierraAlcorque", (points, faces))]


def tall_lamp() -> list[Part]:
    """Farola de avenida: columna troncocónica de 9 m con brazo y luminaria plana. Modelo supuesto."""
    pole = [column([(0.16, -0.1), (0.16, 0.02), (0.095, 0.03), (0.090, 1.1), (0.085, 1.12), (0.050, 8.7), (0.0, 8.72)], segments=20), tube(curved([(0, 0, 8.55), (0, -0.35, 8.95), (0, -1.05, 9.08), (0, -1.75, 9.12)]), 0.032, 10)]
    head = sweep([np.array([(-w, y, z), (w, y, z), (w * 0.9, y, z + h), (-w * 0.9, y, z + h)]) for y, w, z, h in ((-1.62, 0.07, 9.085, 0.07), (-1.75, 0.13, 9.07, 0.09), (-2.25, 0.14, 9.08, 0.07), (-2.38, 0.09, 9.095, 0.035))])
    return [part("Columna", "GrisFarola", *pole, head), part("Luz", "LuzFarol", block((-0.10, 0.10), (-2.22, -1.80), (9.062, 9.078), 0.002))]


def mooring() -> list[Part]:
    """Noray de fundición."""
    return [part("Noray", "Fundicion", lathe([(0.0, 0.44), (0.12, 0.43), (0.17, 0.38), (0.165, 0.32), (0.10, 0.27), (0.085, 0.12), (0.13, 0.04), (0.20, 0.02), (0.20, -0.05)], (0, 0, 0), (1e-9, 0, 1), 28))]


def mail_box() -> list[Part]:
    """Buzón cilíndrico amarillo, sin rótulos."""
    body = column([(0.24, 0.0), (0.24, 0.10), (0.22, 0.12), (0.22, 1.12), (0.245, 1.14), (0.245, 1.18), (0.20, 1.27), (0.10, 1.33), (0.0, 1.345)], segments=32)
    return [part("Cuerpo", "ChapaAmarilla", body), part("Boca", "Sombra", block((-0.13, 0.13), (-0.245, -0.20), (0.98, 1.02), 0.004)), part("Visera", "ChapaAmarilla", block((-0.15, 0.15), (-0.27, -0.19), (1.03, 1.045), 0.004))]


def guard_rail() -> list[Part]:
    """Barandilla de paseo, módulo de 2 m."""
    iron = [tube([(-1, 0, 1.0), (1, 0, 1.0)], 0.024, 10), *(tube([(-1, 0, z), (1, 0, z)], 0.012, 8) for z in (0.15, 0.88))]
    iron += [block((-1.02, -0.98), (-0.02, 0.02), (-0.05, 1.0), 0.004)] + [tube([(x, 0, 0.15), (x, 0, 0.88)], 0.008, 6) for x in np.arange(-0.875, 1.0, 0.125)]
    return [part("Barandilla", "Hierro", *iron)]


PIECES: dict[str, Callable[[], list[Part]]] = {
    "Semaforo": traffic_light, "Papelera": bin_, "SenalPaso": crossing_sign, "SenalAparcar": parking_sign, "SenalVelocidad": speed_sign, "TapaRedonda": manhole, "Arqueta": hatch,
    "Imbornal": drain, "Alcorque": tree_pit, "FarolaAlta": tall_lamp, "Noray": mooring, "Buzon": mail_box, "BarandillaPaseo": guard_rail,
}
LIGHTS = {"FarolaAlta": [(0.0, -2.0, 8.9)]}
