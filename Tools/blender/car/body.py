"""Carrocería: una superficie cerrada definida por curvas a lo largo del coche.

Ejes en metros: X hacia delante, Y hacia la izquierda, Z hacia arriba, con el suelo en Z = 0.
"""

from collections.abc import Callable, Sequence

import numpy as np

Array = np.ndarray
Curve = Callable[[Array], Array]

FRONT_X = 2.265
REAR_X = -2.490
AXLE_X = 1.42
TRACK_HALF = 0.782
WHEEL_RADIUS = 0.332
ARCH_RADIUS = 0.362

STATION_STEP = 0.005
CAP_RINGS = 60
SEGMENT_POINTS = 24
EDGE_ROUNDING = 0.055
HANDLES = {"Delantero": -0.085, "Trasero": -0.890}
HANDLE_Z = 0.862
FRONT_POLE_Z = 0.56
REAR_POLE_Z = 0.80


def smooth_curve(points: Sequence[tuple[float, float]], sigma: float = 0.05) -> Curve:
    """Curva sin sobresaltos por los puntos dados; sigma es el suavizado en metros."""
    xs, ys = (np.array(v, dtype=float) for v in zip(*sorted(points)))
    step = 0.005
    grid = np.arange(xs[0] - 0.5, xs[-1] + 0.5, step)
    values = _monotone(xs, ys, np.clip(grid, xs[0], xs[-1]))
    reach = int(4 * sigma / step)
    kernel = np.exp(-0.5 * (np.arange(-reach, reach + 1) * step / sigma) ** 2)
    padded = np.pad(values, reach, mode="edge")
    smooth = np.convolve(padded, kernel / kernel.sum(), mode="valid")
    return lambda x: np.interp(x, grid, smooth)


def _monotone(xs: Array, ys: Array, at: Array) -> Array:
    """Interpolación cúbica monótona (Fritsch-Carlson)."""
    h, d = np.diff(xs), np.diff(ys) / np.diff(xs)
    m = np.concatenate([[d[0]], np.where(d[:-1] * d[1:] > 0, 2 * d[:-1] * d[1:] / (d[:-1] + d[1:] + 1e-12), 0), [d[-1]]])
    i = np.clip(np.searchsorted(xs, at) - 1, 0, len(h) - 1)
    t = (at - xs[i]) / h[i]
    return ((1 + 2 * t) * (1 - t) ** 2 * ys[i] + t * (1 - t) ** 2 * h[i] * m[i]
            + t**2 * (3 - 2 * t) * ys[i + 1] + t**2 * (t - 1) * h[i] * m[i + 1])


# --- Curvas del diseño -----------------------------------------------------------

center_z = smooth_curve([(2.265, 0.735), (2.15, 0.782), (2.00, 0.822), (1.70, 0.882), (1.42, 0.925), (1.10, 0.968), (0.95, 0.992), (0.55, 1.195),
                         (0.18, 1.372), (-0.10, 1.424), (-0.42, 1.436), (-0.75, 1.420), (-1.05, 1.366), (-1.42, 1.226),
                         (-1.75, 1.098), (-1.92, 1.066), (-2.20, 1.052), (-2.49, 1.030)], 0.040)
rail_y = smooth_curve([(2.265, 0.50), (1.85, 0.600), (1.42, 0.655), (1.00, 0.690), (0.55, 0.632), (0.18, 0.582), (-0.25, 0.562),
                       (-0.80, 0.552), (-1.10, 0.556), (-1.45, 0.590), (-1.75, 0.640), (-2.10, 0.655), (-2.49, 0.630)], 0.07)
rail_z = smooth_curve([(2.265, 0.715), (2.15, 0.758), (2.00, 0.798), (1.70, 0.862), (1.42, 0.906), (1.05, 0.948), (0.93, 0.965), (0.55, 1.148),
                       (0.18, 1.308), (-0.10, 1.362), (-0.42, 1.374), (-0.75, 1.358), (-1.05, 1.302), (-1.42, 1.164),
                       (-1.75, 1.058), (-1.92, 1.034), (-2.20, 1.022), (-2.49, 1.004)], 0.040)
belt_y = smooth_curve([(2.265, 0.640), (1.85, 0.760), (1.42, 0.800), (1.00, 0.798), (0.50, 0.782), (0.00, 0.776), (-0.70, 0.772),
                       (-1.10, 0.772), (-1.45, 0.782), (-1.80, 0.784), (-2.10, 0.770), (-2.49, 0.725)], 0.09)
belt_z = smooth_curve([(2.265, 0.690), (1.85, 0.812), (1.42, 0.868), (1.00, 0.900), (0.50, 0.918), (0.00, 0.930), (-0.70, 0.945),
                       (-1.10, 0.954), (-1.45, 0.962), (-1.80, 0.966), (-2.10, 0.960), (-2.49, 0.950)], 0.09)
wide_y = smooth_curve([(2.265, 0.760), (1.85, 0.868), (1.42, 0.892), (1.00, 0.886), (0.00, 0.882), (-0.70, 0.884), (-1.42, 0.900),
                       (-1.90, 0.884), (-2.49, 0.810)], 0.10)
wide_z = smooth_curve([(2.265, 0.585), (1.85, 0.690), (1.42, 0.735), (1.00, 0.755), (0.00, 0.770), (-0.70, 0.780), (-1.42, 0.790),
                       (-1.90, 0.775), (-2.49, 0.750)], 0.10)
mid_y = smooth_curve([(2.265, 0.810), (1.85, 0.902), (1.42, 0.900), (1.00, 0.884), (0.00, 0.876), (-0.70, 0.879), (-1.42, 0.898),
                      (-1.90, 0.888), (-2.49, 0.820)], 0.10)
sill_y = smooth_curve([(2.265, 0.800), (1.85, 0.896), (1.42, 0.890), (1.00, 0.872), (0.00, 0.862), (-0.70, 0.866), (-1.42, 0.890),
                       (-1.90, 0.866), (-2.49, 0.780)], 0.10)
front_profile = smooth_curve([(0.10, 0.060), (0.20, 0.020), (0.34, 0.000), (0.44, 0.004), (0.56, 0.022), (0.68, 0.052), (0.76, 0.095), (0.82, 0.150)], 0.03)
rear_profile = smooth_curve([(0.10, 0.130), (0.24, 0.065), (0.40, 0.008), (0.54, 0.000), (0.64, 0.016), (0.72, 0.046), (0.84, 0.078), (0.95, 0.090),
                             (1.06, 0.086)], 0.025)
shoulder_line = smooth_curve([(2.00, 0.770), (1.42, 0.838), (0.80, 0.842), (0.00, 0.826), (-0.70, 0.800), (-1.20, 0.770)], 0.12)
haunch_line = smooth_curve([(-0.60, 0.850), (-1.00, 0.882), (-1.42, 0.902), (-1.90, 0.900), (-2.40, 0.880)], 0.12)
lower_line = smooth_curve([(1.05, 0.285), (0.60, 0.315), (0.00, 0.360), (-0.60, 0.410), (-1.00, 0.450)], 0.12)

UNDERBODY_Z = 0.165
MID_Z = 0.50
SILL_TOP_Z = 0.29
SILL_BOTTOM_Z = 0.185
SILL_ROW = 13 * SEGMENT_POINTS


def front_x(y: Array, z: Array) -> Array:
    return FRONT_X - 0.40 * (np.abs(y) / 0.9) ** 2.5 - front_profile(z)


def rear_x(y: Array, z: Array) -> Array:
    return REAR_X + 0.30 * (np.abs(y) / 0.9) ** 2.7 + rear_profile(z)


def _sections(x: Array) -> Array:
    """Medias secciones (y, z), una por estación, del centro del techo al centro de los bajos."""
    fixed = lambda z: np.full_like(x, z)
    top, rail, belt = center_z(x), np.stack([rail_y(x), rail_z(x)], -1), np.stack([belt_y(x), belt_z(x)], -1)
    wide, mid, sill = np.stack([wide_y(x), wide_z(x)], -1), np.stack([mid_y(x), fixed(MID_Z)], -1), np.stack([sill_y(x), fixed(SILL_TOP_Z)], -1)
    crown = [np.stack([rail[:, 0] * u, top - (top - rail[:, 1]) * u**2.3], -1) for u in (0.0, 0.3, 0.6, 0.85)]
    mix = lambda a, b, t: a + (b - a) * t
    low = [np.stack([sill[:, 0] - 0.035, fixed(SILL_BOTTOM_Z)], -1), np.stack([sill[:, 0] - 0.13, fixed(UNDERBODY_Z)], -1),
           np.stack([fixed(0.30), fixed(UNDERBODY_Z)], -1), np.stack([fixed(0.0), fixed(UNDERBODY_Z)], -1)]
    controls = crown + [rail, mix(rail, belt, 0.14), mix(rail, belt, 0.5), mix(rail, belt, 0.93), mix(belt, wide, 0.16), mix(belt, wide, 0.55), wide, mid, sill]
    return _through(np.stack(controls + low, axis=1))


def _through(points: Array) -> Array:
    """Curvas Catmull-Rom centrípetas por los puntos de control de cada sección."""
    padded = np.concatenate([2 * points[:, :1] - points[:, 1:2], points, 2 * points[:, -1:] - points[:, -2:-1]], axis=1)
    result = []
    for k in range(points.shape[1] - 1):
        a, b, c, d = (padded[:, k + n, None, :] for n in range(4))
        gaps = [np.maximum(np.linalg.norm(q - p, axis=-1, keepdims=True), 1e-6) ** 0.5 for p, q in ((a, b), (b, c), (c, d))]
        knots = [np.zeros_like(gaps[0]), gaps[0], gaps[0] + gaps[1], gaps[0] + gaps[1] + gaps[2]]
        t = knots[1] + gaps[1] * np.linspace(0, 1, SEGMENT_POINTS, endpoint=False)[None, :, None]
        lerp = lambda p, q, i, j: ((knots[j] - t) * p + (t - knots[i]) * q) / (knots[j] - knots[i])
        ab, bc, cd = lerp(a, b, 0, 1), lerp(b, c, 1, 2), lerp(c, d, 2, 3)
        result.append(lerp(lerp(ab, bc, 0, 2), lerp(bc, cd, 1, 3), 1, 2))
    return np.concatenate(result + [points[:, -1:]], axis=1)


def _smoothstep(t: Array) -> Array:
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def _warp(sections: Array, nominal: Array, inset: Array) -> Array:
    """Coloca las secciones en el espacio y las adapta a la curva del morro y de la zaga."""
    y, z, x = sections[..., 0], sections[..., 1], nominal[:, None]
    high, low = z.max(axis=1, keepdims=True), z.min(axis=1, keepdims=True)
    y = y * (1 - inset[:, None] / y.max(axis=1, keepdims=True))
    z = 0.5 * (high + low) + (z - 0.5 * (high + low)) * (1 - inset[:, None] / (0.5 * (high - low)))
    front = _smoothstep((x - 1.15) / (FRONT_X - 1.15)) * (FRONT_X - front_x(y, z))
    rear = _smoothstep((-x - 1.35) / (-REAR_X - 1.35)) * (rear_x(y, z) - REAR_X)
    return np.stack([x - front + rear, y, z], axis=-1)


def _cap(ring: Array, surface: Callable[[Array, Array], Array], pole: float) -> Array:
    """Cierra un extremo con anillos cada vez menores, hacia un punto que queda dentro de una abertura."""
    k = np.linspace(1, 0.0005, CAP_RINGS)[1:, None]
    y, z = ring[None, :, 1] * k, pole + (ring[None, :, 2] - pole) * k
    return np.stack([surface(y, z), y, z], axis=-1)


def _window(x: Array, start: float, end: float, fade: float) -> Array:
    """1 entre `start` y `end`, con entrada y salida suaves."""
    return _smoothstep((x - start) / fade) * _smoothstep((end - x) / fade)


def _crease(distance: Array, above: float, below: float, radius: float) -> Array:
    """Arista de carrocería: máximo en la línea y caída distinta a cada lado, con el canto redondeado."""
    width = np.where(distance > 0, above, below)
    return np.exp(-(np.sqrt(distance**2 + radius**2) - radius) / width)


def _side_relief(x: Array, y: Array, z: Array) -> Array:
    """Lo que sobresale el lateral: aletas, líneas de carácter y hundidos de las puertas."""
    relief = np.zeros_like(x)
    for axle, height in ((AXLE_X, 0.017), (-AXLE_X, 0.015)):
        distance = np.hypot(x - axle, z - WHEEL_RADIUS) - ARCH_RADIUS
        relief += height * np.exp(-((np.maximum(distance, 0) / 0.085) ** 2)) * np.clip((z - 0.12) / 0.10, 0, 1)
    relief += 0.0110 * _window(x, -1.18, 1.75, 0.45) * _crease(z - shoulder_line(x), 0.030, 0.070, 0.004)
    relief += 0.0080 * _window(x, -2.38, -0.62, 0.40) * _crease(z - haunch_line(x), 0.035, 0.075, 0.009)
    doors = _window(x, -1.02, 1.02, 0.28)
    relief += 0.0130 * doors * _crease(z - lower_line(x), 0.030, 0.060, 0.005)
    relief -= 0.0130 * doors * np.exp(-(((z - lower_line(x) - 0.115) / 0.085) ** 2))
    for center in HANDLES.values():
        relief -= 0.017 * np.exp(-(((x - center) / 0.082) ** 4 + ((z - HANDLE_Z + 0.004) / 0.030) ** 4))
    side = _smoothstep((np.abs(y) - 0.66) / 0.10)
    return relief * side


def hood_line(x: Array) -> Array:
    """Distancia al eje de los nervios del capó."""
    return 0.150 + 0.125 * (np.asarray(x) - 1.10)


def _hood_relief(x: Array, y: Array, z: Array) -> Array:
    """Los dos nervios del capó, que se cierran hacia el parabrisas."""
    offset = np.abs(y) - hood_line(x)
    mask = _window(x, 0.98, 2.10, 0.38) * _smoothstep((z - 0.70) / 0.09)
    return mask * (0.0130 * _crease(-offset, 0.11, 0.045, 0.006) - 0.0045 * np.exp(-((y / 0.10) ** 2)))


def sheet() -> Array:
    """Media carrocería (Y >= 0) como rejilla: filas de atrás hacia delante, columnas del techo a los bajos."""
    angles = np.linspace(0, np.pi / 2, 14)
    middle = np.arange(REAR_X + EDGE_ROUNDING, FRONT_X - EDGE_ROUNDING, STATION_STEP)
    curve_x, curve_inset = EDGE_ROUNDING * (1 - np.sin(angles[1:])), EDGE_ROUNDING * (1 - np.cos(angles[1:]))
    nominal = np.concatenate([REAR_X + curve_x[::-1], middle, FRONT_X - curve_x])
    inset = np.concatenate([curve_inset[::-1], np.zeros(len(middle)), curve_inset])
    rings = _warp(_sections(nominal), nominal, inset)
    points = np.concatenate([_cap(rings[0], rear_x, REAR_POLE_Z)[::-1], rings, _cap(rings[-1], front_x, FRONT_POLE_Z)])
    x, y, z = np.moveaxis(points, -1, 0)
    points = np.stack([x, y + _side_relief(x, y, z), z + _hood_relief(x, y, z)], axis=-1)
    points[:, [0, -1], 1] = 0.0
    return points


def surface() -> tuple[Array, list[tuple[int, ...]]]:
    """Vértices y caras de la carrocería completa, sin huecos y sin cortar."""
    half = sheet()
    rings = np.concatenate([half, (half * [1, -1, 1])[:, -2:0:-1]], axis=1)
    count, size = rings.shape[:2]
    row, column = np.meshgrid(np.arange(count - 1), np.arange(size), indexing="ij")
    after = (column + 1) % size
    faces = np.stack([row * size + column, row * size + after, (row + 1) * size + after, (row + 1) * size + column], axis=-1).reshape(-1, 4)
    ends = [tuple(range(size))[::-1], tuple((count - 1) * size + i for i in range(size))]
    return rings.reshape(-1, 3), [tuple(f) for f in faces.tolist()] + ends
