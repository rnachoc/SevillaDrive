"""Carrocería: una superficie cerrada definida por curvas a lo largo del coche.

Ejes en metros: X hacia delante, Y hacia la izquierda, Z hacia arriba, con el suelo en Z = 0.
"""

from collections.abc import Callable, Sequence

import numpy as np

Array = np.ndarray
Curve = Callable[[Array], Array]

FRONT_X = 2.27
REAR_X = -2.46
AXLE_X = 1.42
TRACK_HALF = 0.80
WHEEL_RADIUS = 0.345
ARCH_RADIUS = 0.378

STATIONS = 330
CAP_RINGS = 26
SEGMENT_POINTS = 9
EDGE_ROUNDING = 0.055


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

center_z = smooth_curve([(2.27, 0.735), (2.10, 0.805), (1.85, 0.875), (1.42, 0.945), (1.05, 0.995), (0.95, 1.012), (0.55, 1.215),
                         (0.18, 1.385), (-0.12, 1.428), (-0.45, 1.432), (-0.80, 1.405), (-1.10, 1.345), (-1.45, 1.222),
                         (-1.72, 1.118), (-1.88, 1.090), (-2.20, 1.078), (-2.46, 1.055)], 0.045)
rail_y = smooth_curve([(2.27, 0.52), (1.85, 0.635), (1.42, 0.690), (1.00, 0.705), (0.55, 0.655), (0.18, 0.605), (-0.25, 0.585),
                       (-0.80, 0.575), (-1.10, 0.578), (-1.45, 0.605), (-1.75, 0.650), (-2.10, 0.665), (-2.46, 0.640)], 0.07)
rail_z = smooth_curve([(2.27, 0.715), (2.10, 0.790), (1.85, 0.862), (1.42, 0.925), (1.02, 0.968), (0.93, 0.985), (0.55, 1.165),
                       (0.18, 1.318), (-0.12, 1.365), (-0.45, 1.370), (-0.80, 1.342), (-1.10, 1.280), (-1.45, 1.160),
                       (-1.72, 1.072), (-1.88, 1.056), (-2.20, 1.048), (-2.46, 1.030)], 0.045)
belt_y = smooth_curve([(2.27, 0.655), (1.85, 0.785), (1.42, 0.828), (1.00, 0.822), (0.50, 0.806), (0.00, 0.802), (-0.70, 0.800),
                       (-1.10, 0.802), (-1.45, 0.815), (-1.80, 0.810), (-2.10, 0.790), (-2.46, 0.745)], 0.09)
belt_z = smooth_curve([(2.27, 0.690), (1.85, 0.818), (1.42, 0.880), (1.00, 0.915), (0.50, 0.930), (0.00, 0.943), (-0.70, 0.960),
                       (-1.10, 0.972), (-1.45, 0.985), (-1.80, 0.996), (-2.10, 0.995), (-2.46, 0.985)], 0.09)
wide_y = smooth_curve([(2.27, 0.770), (1.85, 0.880), (1.42, 0.912), (1.00, 0.900), (0.00, 0.895), (-0.70, 0.898), (-1.42, 0.922),
                       (-1.90, 0.900), (-2.46, 0.820)], 0.10)
wide_z = smooth_curve([(2.27, 0.585), (1.85, 0.700), (1.42, 0.748), (1.00, 0.770), (0.00, 0.795), (-0.70, 0.812), (-1.42, 0.820),
                       (-1.90, 0.800), (-2.46, 0.770)], 0.10)
mid_y = smooth_curve([(2.27, 0.800), (1.85, 0.900), (1.42, 0.918), (1.00, 0.893), (0.00, 0.882), (-0.70, 0.886), (-1.42, 0.922),
                      (-1.90, 0.902), (-2.46, 0.830)], 0.10)
sill_y = smooth_curve([(2.27, 0.790), (1.85, 0.890), (1.42, 0.905), (1.00, 0.880), (0.00, 0.872), (-0.70, 0.876), (-1.42, 0.908),
                       (-1.90, 0.880), (-2.46, 0.790)], 0.10)
front_profile = smooth_curve([(0.10, 0.060), (0.20, 0.018), (0.34, 0.000), (0.50, 0.000), (0.62, 0.016), (0.72, 0.050), (0.82, 0.130)], 0.03)
rear_profile = smooth_curve([(0.10, 0.130), (0.24, 0.070), (0.40, 0.006), (0.56, 0.000), (0.68, 0.030), (0.80, 0.058), (0.95, 0.050),
                             (1.06, 0.022)], 0.03)

UNDERBODY_Z = 0.165
MID_Z = 0.50
SILL_TOP_Z = 0.29
SILL_BOTTOM_Z = 0.185


def front_x(y: Array, z: Array) -> Array:
    return FRONT_X - 0.43 * (np.abs(y) / 0.9) ** 2.7 - front_profile(z)


def rear_x(y: Array, z: Array) -> Array:
    return REAR_X + 0.31 * (np.abs(y) / 0.9) ** 3.0 + rear_profile(z)


def half_section(x: float) -> Array:
    """Puntos (y, z) de media sección, del centro del techo al centro de los bajos."""
    at = lambda curve: float(curve(np.array(x)))
    top, rail, belt = at(center_z), (at(rail_y), at(rail_z)), (at(belt_y), at(belt_z))
    wide, mid, sill = (at(wide_y), at(wide_z)), (at(mid_y), MID_Z), (at(sill_y), SILL_TOP_Z)
    crown = [(rail[0] * u, top - (top - rail[1]) * u**2.3) for u in (0.0, 0.3, 0.6, 0.85)]
    mix = lambda a, b, t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    controls = crown + [
        rail, mix(rail, belt, 0.14), mix(rail, belt, 0.5), mix(rail, belt, 0.93),
        mix(belt, wide, 0.16), mix(belt, wide, 0.55), wide, mid, sill,
        (sill[0] - 0.035, SILL_BOTTOM_Z), (sill[0] - 0.13, UNDERBODY_Z), (0.30, UNDERBODY_Z), (0.0, UNDERBODY_Z),
    ]
    return _through(np.array(controls))


def _through(points: Array) -> Array:
    """Curva Catmull-Rom centrípeta por los puntos de control."""
    first, last = 2 * points[0] - points[1], 2 * points[-1] - points[-2]
    padded = np.vstack([first, points, last])
    result = []
    for a, b, c, d in zip(padded, padded[1:], padded[2:], padded[3:]):
        knots = np.cumsum([0.0] + [max(np.linalg.norm(q - p), 1e-6) ** 0.5 for p, q in ((a, b), (b, c), (c, d))])
        t = np.linspace(knots[1], knots[2], SEGMENT_POINTS, endpoint=False)[:, None]
        lerp = lambda p, q, i, j: ((knots[j] - t) * p + (t - knots[i]) * q) / (knots[j] - knots[i])
        ab, bc, cd = lerp(a, b, 0, 1), lerp(b, c, 1, 2), lerp(c, d, 2, 3)
        result.append(lerp(lerp(ab, bc, 0, 2), lerp(bc, cd, 1, 3), 1, 2))
    return np.vstack(result + [points[-1:]])


def _ring(x: float) -> Array:
    half = half_section(x)
    return np.vstack([half, (half * [-1, 1])[-2:0:-1]])


def _warp(ring: Array, nominal: float, inset: float) -> Array:
    """Coloca una sección en el espacio y la adapta a la curva del morro o de la zaga."""
    y, z = ring[:, 0], ring[:, 1]
    middle = 0.5 * (z.max() + z.min())
    y = y * (1 - inset / np.abs(y).max())
    z = middle + (z - middle) * (1 - inset / (0.5 * np.ptp(z)))
    if nominal >= 0:
        weight = _smoothstep((nominal - 1.15) / (FRONT_X - 1.15))
        x = nominal - weight * (FRONT_X - front_x(y, z))
    else:
        weight = _smoothstep((-nominal - 1.35) / (-REAR_X - 1.35))
        x = nominal + weight * (rear_x(y, z) - REAR_X)
    return np.column_stack([np.broadcast_to(x, y.shape), y, z])


def _smoothstep(t: float) -> float:
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def _cap(ring: Array, surface: Callable[[Array, Array], Array], offset: float) -> list[Array]:
    """Cierra un extremo con anillos cada vez menores sobre la superficie del parachoques."""
    y, z = ring[:, 1], ring[:, 2]
    middle = 0.5 * (z.max() + z.min())
    rings = []
    for k in np.linspace(1, 0.02, CAP_RINGS)[1:]:
        ky, kz = y * k, middle + (z - middle) * k
        rings.append(np.column_stack([surface(ky, kz) + offset, ky, kz]))
    return rings


def _flare(points: Array) -> Array:
    """Abomba la chapa alrededor de los pasos de rueda."""
    result = points.copy()
    for axle in (AXLE_X, -AXLE_X):
        distance = np.hypot(points[:, 0] - axle, points[:, 2] - WHEEL_RADIUS)
        bump = 0.020 * np.exp(-(((distance - ARCH_RADIUS) / 0.055) ** 2))
        side = np.clip((np.abs(points[:, 1]) - 0.70) / 0.12, 0, 1)
        result[:, 1] += np.sign(points[:, 1]) * bump * side
    return result


def _relief(points: Array) -> Array:
    """Nervios del capó y hundido suave en la parte baja de las puertas."""
    x, y, z = points.T
    result = points.copy()
    hood = np.clip((x - 1.00) / 0.25, 0, 1) * np.clip((2.12 - x) / 0.35, 0, 1) * (z > 0.70)
    result[:, 2] += 0.013 * hood * np.exp(-(((np.abs(y) - 0.33 - 0.05 * (1.6 - x)) / 0.060) ** 2))
    doors = np.clip((0.98 - x) / 0.25, 0, 1) * np.clip((x + 0.98) / 0.25, 0, 1) * (np.abs(y) > 0.6)
    result[:, 1] -= np.sign(y) * 0.016 * doors * np.exp(-(((z - 0.40 - 0.03 * (0.5 - x)) / 0.085) ** 2))
    return result


def surface() -> tuple[Array, list[tuple[int, ...]]]:
    """Vértices y caras de la carrocería completa, sin huecos."""
    angles = np.linspace(0, np.pi / 2, 9)
    middle = np.linspace(REAR_X + EDGE_ROUNDING, FRONT_X - EDGE_ROUNDING, STATIONS)
    rear = [(REAR_X + EDGE_ROUNDING * (1 - np.sin(a)), EDGE_ROUNDING * (1 - np.cos(a))) for a in angles[:0:-1]]
    front = [(FRONT_X - EDGE_ROUNDING * (1 - np.sin(a)), EDGE_ROUNDING * (1 - np.cos(a))) for a in angles[1:]]
    stations = rear + [(x, 0.0) for x in middle] + front
    rings = [_warp(_ring(x), x, inset) for x, inset in stations]
    rings = _cap(rings[0], rear_x, 0.0)[::-1] + rings + _cap(rings[-1], front_x, 0.0)

    size = len(rings[0])
    vertices = _relief(_flare(np.vstack(rings)))
    faces: list[tuple[int, ...]] = []
    for row in range(len(rings) - 1):
        a, b = row * size, (row + 1) * size
        faces += [(a + i, a + (i + 1) % size, b + (i + 1) % size, b + i) for i in range(size)]
    faces.append(tuple(range(size))[::-1])
    faces.append(tuple((len(rings) - 1) * size + i for i in range(size)))
    return vertices, faces
