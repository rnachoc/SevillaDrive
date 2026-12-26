"""Rueda completa: neumático, llanta, disco y pinza. Eje en Y y cara exterior hacia +Y, con el centro en el origen."""

from collections.abc import Sequence

import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

from .parts import capsule, join, sweep

Array = np.ndarray
Mesh = tuple[Array, list[tuple[int, ...]]]

SPOKES = 10
BOLTS = 5
PITCHES = 68
TREAD_HALF = 0.100
RIBS = ((-0.078, -0.052), (-0.045, -0.019), (-0.012, 0.012), (0.019, 0.045), (0.052, 0.078))
GROOVE_DEPTH = 0.0070
# Costado exterior del neumático, del talón al hombro: (avance por el eje, radio).
SIDEWALL = [(0.098, 0.2500), (0.106, 0.2515), (0.1105, 0.2560), (0.1165, 0.2590), (0.1180, 0.2620), (0.1160, 0.2650), (0.1180, 0.2700), (0.1210, 0.2780), (0.1214, 0.2784), (0.1222, 0.2788), (0.1226, 0.2796),
            (0.1238, 0.2860), (0.1244, 0.2930), (0.1238, 0.3000), (0.1240, 0.3004), (0.1232, 0.3012), (0.1222, 0.3050), (0.1200, 0.3100), (0.1206, 0.3106), (0.1186, 0.3124), (0.1150, 0.3170), (0.1100, 0.3225), (0.1050, 0.3262)]
BARREL = [(0.1075, 0.2430), (0.1120, 0.2475), (0.1125, 0.2520), (0.1100, 0.2545), (0.1050, 0.2540), (0.1020, 0.2500), (0.0800, 0.2470), (-0.0950, 0.2470), (-0.1050, 0.2540), (-0.1100, 0.2530), (-0.1090, 0.2440),
          (-0.0900, 0.2400), (-0.0500, 0.2270), (0.0300, 0.2270), (0.0700, 0.2330), (0.0920, 0.2385), (0.1000, 0.2405)]
LIP = [(0.1062, 0.2432), (0.1126, 0.2474), (0.1132, 0.2520), (0.1106, 0.2551), (0.1040, 0.2546), (0.1040, 0.2432)]
HUB = [(0.0100, 0.0005), (0.0100, 0.0900), (0.0560, 0.0900), (0.0610, 0.0870), (0.0625, 0.0820), (0.0625, 0.0400), (0.0600, 0.0380), (0.0600, 0.0005)]
CAP = [(0.0560, 0.0372), (0.0665, 0.0372), (0.0690, 0.0350), (0.0692, 0.0325), (0.0672, 0.0300), (0.0668, 0.0150), (0.0675, 0.0005), (0.0560, 0.0005)]
DISC_INNER, DISC_OUTER, DISC_FACE = 0.112, 0.192, 0.0


def lathe(profile: Sequence[tuple[float, float]], segments: int = 96, closed: bool = False) -> Mesh:
    angles = np.linspace(0, 2 * np.pi, segments, endpoint=False)
    vertices = np.array([(r * np.sin(a), y, r * np.cos(a)) for y, r in profile for a in angles])
    size = len(profile)
    faces = [(row * segments + i, row * segments + (i + 1) % segments, (row + 1) % size * segments + (i + 1) % segments, (row + 1) % size * segments + i)
             for row in range(size if closed else size - 1) for i in range(segments)]
    return vertices, faces


def _turn(points: Array, angle: float) -> Array:
    c, s = np.cos(angle), np.sin(angle)
    return points @ np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])


def _around(mesh: Mesh, count: int, start: float = 0.0) -> list[Mesh]:
    return [(_turn(mesh[0], 2 * np.pi * (k + start) / count), mesh[1]) for k in range(count)]


def _polar(across: Array, y: Array, radius: Array) -> Array:
    """Puntos cerca de +Z dados por su ancho, su avance y su distancia al eje."""
    return np.column_stack([across, y, np.sqrt(np.maximum(radius**2 - across**2, 1e-6))])


def _tine(side: int) -> Mesh:
    """Uno de los dos brazos de cada radio: salen juntos del buje, se abren y llegan paralelos a la llanta."""
    at = np.linspace(0.078, 0.243, 34)
    offset = np.interp(at, [0.078, 0.100, 0.150, 0.200, 0.243], [0.0090, 0.0100, 0.0215, 0.0275, 0.0300])
    offset = np.convolve(np.pad(offset, 5, mode="edge"), np.ones(11) / 11, mode="valid")
    half = np.interp(at, [0.078, 0.110, 0.160, 0.230, 0.243], [0.0135, 0.0125, 0.0092, 0.0084, 0.0110])
    face = 0.0600 + 0.0400 * ((at - 0.078) / 0.165) ** 1.7
    shape = np.array([(-1.0, -0.036), (-0.98, -0.0085), (-0.80, -0.0040), (-0.46, -0.0010), (0.0, 0.0), (0.46, -0.0010), (0.80, -0.0040), (0.98, -0.0085), (1.0, -0.036)])
    return sweep([_polar(side * o + shape[:, 0] * h, f + shape[:, 1], np.full(9, r)) for r, o, h, f in zip(at, offset, half, face)])


def rim() -> Mesh:
    """Aro, buje y diez radios dobles."""
    tines = [m for side in (1, -1) for m in _around(_tine(side), SPOKES)]
    return join([lathe(BARREL, 160, True), lathe(HUB, 80), *tines])


def lip() -> Mesh:
    """Filo mecanizado del borde de la llanta."""
    return lathe(LIP, 160, True)


def bolts() -> Mesh:
    """Tornillos de rueda, cada uno en su avellanado."""
    head = join([lathe([(0.0600, 0.0130), (0.0632, 0.0130), (0.0636, 0.0118), (0.0636, 0.0108), (0.0600, 0.0105)], 24), lathe([(0.058, 0.0088), (0.0690, 0.0088), (0.0705, 0.0074), (0.0705, 0.0046), (0.0670, 0.0044), (0.0670, 0.0004)], 6)])
    return join(_around((head[0] + [0, 0, 0.058], head[1]), BOLTS, 0.5))


def cap() -> Mesh:
    return lathe(CAP, 64)


def _tread_depth(y: Array, phase: Array) -> Array:
    """Profundidad del dibujo: canales a lo largo y cortes en diagonal, más hondos en los hombros."""
    inside = np.zeros_like(y, dtype=bool)
    for low, high in RIBS:
        inside |= (y >= low - 1e-6) & (y <= high + 1e-6)
    channel = ~inside & (np.abs(y) < RIBS[-1][1])
    shoulder = (np.abs(y) >= RIBS[-1][1] - 1e-6) & (phase < 0.16)
    slot = (np.abs(y) > 0.026) & (np.abs(y) < 0.0785) & (phase > 0.44) & (phase < 0.56)
    return np.where(channel, GROOVE_DEPTH, np.where(shoulder, GROOVE_DEPTH * 0.75, np.where(slot, GROOVE_DEPTH * 0.55, 0.0)))


def tyre() -> Mesh:
    """Neumático con canales, bloques, hombros y costados con relieve."""
    edges = [v for low, high in RIBS for v in (low - 0.0006, low, (low + high) / 2, high, high + 0.0006)]
    flat = np.array(sorted({-TREAD_HALF, *edges, *[s * v for s in (1, -1) for v in (0.0270, 0.0300, 0.0880, TREAD_HALF)]}))
    crown = 0.3320 - 0.0010 * (flat / 0.05) ** 2
    side = np.array(SIDEWALL)
    profile = np.vstack([side * [-1, 1], np.column_stack([flat, crown]), side[::-1]])
    steps = np.array([0.0, 0.02, 0.14, 0.16, 0.30, 0.42, 0.45, 0.55, 0.58, 0.80])
    phase = np.tile(steps, PITCHES)
    angle = (np.repeat(np.arange(PITCHES), len(steps)) + phase) * 2 * np.pi / PITCHES
    first, last = len(side), len(side) + len(flat)
    rows = []
    for k, (y, r) in enumerate(profile):
        lean = 0.0 if not first <= k < last else 0.55 * (np.abs(y) / TREAD_HALF) ** 1.3
        lean = 0.55 if not first <= k < last else lean
        turn = angle + lean * 2 * np.pi / PITCHES
        cut = _tread_depth(np.full(len(phase), y), phase) if first <= k < last else np.zeros(len(phase))
        if 0.3055 > r > 0.3035 or 0.3130 < r < 0.3230:
            cut = np.where((phase > 0.13) & (phase < 0.57), 0.0009, 0.0)
        rows.append(np.column_stack([(r - cut) * np.sin(turn), np.full(len(phase), y), (r - cut) * np.cos(turn)]))
    size = len(phase)
    faces = [(row * size + i, row * size + (i + 1) % size, (row + 1) * size + (i + 1) % size, (row + 1) * size + i) for row in range(len(rows) - 1) for i in range(size)]
    return np.vstack(rows), faces


def _plate(front: float, back: float, holes: Sequence[tuple[float, float]], radius: float) -> Mesh:
    """Corona perforada: dos caras con agujeros de verdad y las paredes que las unen."""
    ring = lambda r, count, x=0.0, z=0.0: [(x + r * np.sin(a), z + r * np.cos(a)) for a in np.linspace(0, 2 * np.pi, count, endpoint=False)]
    loops = [ring(DISC_INNER, 120), ring(DISC_OUTER, 160)] + [ring(radius, 12, r * np.sin(a), r * np.cos(a)) for r, a in holes]
    starts = np.cumsum([0] + [len(loop) for loop in loops])
    border = [(int(s + i), int(s + (i + 1) % len(loop))) for s, loop in zip(starts, loops) for i in range(len(loop))]
    points = np.vstack(loops)
    corners, _, faces, *_ = delaunay_2d_cdt([Vector(p) for p in points.tolist()], border, [], 0, 1e-7, False)
    corners, faces = np.array([tuple(c) for c in corners]), np.array(faces)
    middle = corners[faces].mean(axis=1)
    centers = np.array([(r * np.sin(a), r * np.cos(a)) for r, a in holes])
    keep = (np.linalg.norm(middle, axis=1) > DISC_INNER * np.cos(np.pi / 120)) & (np.linalg.norm(middle[:, None] - centers, axis=2).min(axis=1) > radius * 0.98)
    faces, size = faces[keep], len(points)
    level = lambda y: np.column_stack([points[:, 0], np.full(size, y), points[:, 1]])
    walls = [(a, b, b + size, a + size) for a, b in border]
    return np.vstack([level(front), level(back)]), [tuple(f) for f in faces.tolist()] + [tuple(i + size for i in f[::-1]) for f in faces.tolist()] + walls


def disc() -> Mesh:
    """Disco ventilado: dos coronas perforadas unidas por aletas curvas."""
    holes = [(r, 2 * np.pi * (k + shift) / 24) for r, shift in ((0.124, 0.0), (0.138, 0.22), (0.152, 0.44), (0.166, 0.66), (0.180, 0.88)) for k in range(24)]
    vane = sweep([_turn(np.array([(-0.002, -0.0125, r), (0.002, -0.0125, r), (0.002, -0.0235, r), (-0.002, -0.0235, r)]), -0.35 * (r - DISC_INNER) / 0.08) for r in np.linspace(0.114, 0.189, 8)])
    return join([_plate(DISC_FACE, -0.012, holes, 0.0038), _plate(-0.024, -0.036, holes, 0.0038), *_around(vane, 40)])


def bell() -> Mesh:
    """Campana que une el disco con el buje."""
    return lathe([(-0.036, 0.115), (-0.004, 0.115), (0.0, 0.113), (0.0065, 0.100), (0.0150, 0.094), (0.0180, 0.088), (0.0180, 0.030), (-0.036, 0.030)], 96, True)


def caliper(center: float) -> Mesh:
    """Pinza fija que abraza el disco; `center` es su ángulo alrededor del eje."""
    outline = capsule(0.092, 0.094, 0.013, 6)
    rings = []
    for a in np.linspace(-0.50, 0.50, 40):
        fade = np.clip((0.50 - abs(a)) / 0.10, 0, 1)
        size = 0.80 + 0.20 * fade * (2 - fade)
        swell = 0.0035 * np.cos(a / 0.50 * 3 * np.pi) * fade
        y, r = -0.018 + outline[:, 0] * size, 0.171 + (outline[:, 1] + np.where(outline[:, 1] > 0.02, swell, 0)) * size
        rings.append(_turn(np.column_stack([np.zeros(len(y)), y, np.minimum(r, 0.2205)]), center + a))
    body = sweep(rings)
    bosses = []
    for a, r, width in ((-0.27, 0.168, 0.018), (0.0, 0.168, 0.020), (0.27, 0.168, 0.018), (-0.43, 0.190, 0.0065), (0.43, 0.190, 0.0065), (-0.43, 0.148, 0.0065), (0.43, 0.148, 0.0065)):
        points, faces = lathe([(0.020, width), (0.0300, width), (0.0318, width * 0.90), (0.0318, width * 0.62), (0.0302, width * 0.55), (0.0302, 0.0004)], 28)
        bosses.append((_turn(points + [0, 0, r], center + a), faces))
    return join([body, *bosses])
