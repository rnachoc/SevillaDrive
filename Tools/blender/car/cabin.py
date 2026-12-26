"""Habitáculo sencillo, para lo que se ve a través de los cristales."""

import numpy as np

from .parts import Array, Part, capsule, join, lathe, pebble, solid, sweep

DRIVER_Y = 0.37


def cabin() -> list[Part]:
    parts = [solid("SueloHabitaculo", "Interior", _box((0.98, -1.25), (-0.74, 0.74), (0.24, 0.27))), solid("Mamparo", "Interior", _box((0.98, 0.94), (-0.72, 0.72), (0.24, 0.93))),
             solid("Bandeja", "Interior", _box((-1.22, -1.80), (-0.60, 0.60), (0.965, 0.980)))]
    for side, name in ((1, "L"), (-1, "R")):
        parts.append(solid(f"Asiento_{name}", "Cuero", _seat(-0.02, side * DRIVER_Y, 0.52)))
    parts.append(solid("AsientoTrasero", "Cuero", join([_seat(-0.86, y, 0.46, 0.05) for y in (0.40, 0.0, -0.40)])))
    return [*parts, *_dashboard(), *_steering_wheel(), *_console()]


def _box(x: tuple[float, float], y: tuple[float, float], z: tuple[float, float]) -> tuple:
    return sweep([np.array([(a, y[0], z[0]), (a, y[1], z[0]), (a, y[1], z[1]), (a, y[0], z[1])]) for a in x])


def _seat(x: float, y: float, width: float, bolster: float = 0.075) -> tuple:
    """Banqueta, respaldo con orejas y reposacabezas."""
    across = np.linspace(-1, 1, 21)
    ear = np.exp(-(((np.abs(across) - 0.80) / 0.20) ** 2))

    def rib(half: float, thick: float, lift: float) -> tuple[Array, Array]:
        edge = np.clip(1 - np.abs(across) ** 6, 0, 1) ** 0.5
        return np.concatenate([across * half, across[::-1] * half]), np.concatenate([thick * edge + ear * lift * edge, -0.05 * edge[::-1]])

    cushion, back = [], []
    for t in np.linspace(0, 1, 16):
        side, high = rib(width / 2 * (1 - 0.05 * t), 0.075 * np.clip(6 * min(t, 1 - t) + 0.25, 0, 1), bolster * 0.7)
        cushion.append(np.column_stack([np.full(len(side), x - 0.04 + 0.50 * t), y + side, 0.445 + 0.035 * t + high]))
    for t in np.linspace(0, 1, 22):
        half = width / 2 * (1 - 0.30 * np.clip((t - 0.55) / 0.45, 0, 1) ** 2)
        side, high = rib(half, 0.070 * np.clip(7 * min(t, 1 - t) + 0.25, 0, 1), bolster * (1 - 0.7 * t))
        lean = np.array([np.cos(0.40), np.sin(0.40)])
        height = 0.46 + 0.60 * t
        back.append(np.column_stack([x - 0.05 - (height - 0.46) * 0.42 + high * lean[0], y + side, height + high * lean[1] * 0.4]))
    head = pebble((x - 0.345, y, 1.150), (0.050, 0.125, 0.085), 3.2)
    posts = [lathe([(0.007, 0.0), (0.007, 0.14), (0.0004, 0.14), (0.0004, 0.0)], (x - 0.315, y + d, 1.02), (-0.12, 0.0, 1.0), 10) for d in (-0.05, 0.05)]
    return join([sweep(cushion), sweep(back), head, *posts])


def _dashboard() -> list[Part]:
    rows = []
    for y in np.linspace(-0.715, 0.715, 61):
        hood = 0.030 * np.exp(-(((y - DRIVER_Y) / 0.20) ** 4))
        shape = [(0.96, 0.90), (0.86, 0.945), (0.74, 0.952 + hood), (0.62, 0.940 + hood), (0.585, 0.915 + hood), (0.590, 0.880), (0.560, 0.840), (0.545, 0.780), (0.590, 0.700), (0.660, 0.600), (0.96, 0.560)]
        rows.append(np.array([(x, y, z) for x, z in shape]))
    screen = [np.column_stack([x + 0.10 * shape[:, 1], shape[:, 0], 0.985 + shape[:, 1]]) for x, shape in ((0.640, capsule(0.235, 0.135, 0.012)), (0.628, capsule(0.235, 0.135, 0.012)))]
    vents = [lathe([(0.040, 0.0), (0.040, 0.012), (0.033, 0.012), (0.030, 0.002), (0.0005, 0.002), (0.0005, 0.0)], (0.572, y, 0.865), (-1, 0, 0), 32) for y in (-0.095, 0.0, 0.095)]
    return [solid("Salpicadero", "Interior", sweep(rows)), solid("Pantalla", "NegroBrillo", sweep(screen)), solid("Aireadores", "Cromo", join(vents))]


def _steering_wheel() -> list[Part]:
    center, axis = np.array([0.420, DRIVER_Y, 0.865]), np.array([-0.90, 0.0, 0.42])
    ring = [(0.178 + 0.0155 * np.cos(a), 0.0155 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 14, endpoint=False)]
    hub = lathe([(0.0005, 0.018), (0.050, 0.014), (0.066, 0.0), (0.060, -0.030), (0.0005, -0.050)], center, axis, 40)
    column = lathe([(0.032, -0.03), (0.036, -0.26), (0.0005, -0.26), (0.0005, -0.03)], center, axis, 20)
    axis = axis / np.linalg.norm(axis)
    side = np.array([0.0, 1.0, 0.0])
    up = np.cross(side, axis) * -1
    spokes = []
    for angle in (0.10, np.pi - 0.10, -np.pi / 2):
        out = side * np.cos(angle) + up * np.sin(angle)
        flat = np.cross(axis, out)
        spokes.append(sweep([center + out * r + np.outer(shape[:, 0], flat) + np.outer(shape[:, 1], axis) for r, shape in ((0.05, capsule(0.050, 0.014, 0.005)), (0.11, capsule(0.030, 0.011, 0.004)), (0.172, capsule(0.036, 0.012, 0.005)))]))
    return [solid("Volante", "Cuero", join([lathe(ring, center, axis, 72), hub, column])), solid("RadiosVolante", "Cromo", join(spokes))]


def _console() -> list[Part]:
    rows = [np.array([(x, w, 0.27), (x, w, z - 0.02), (x, w - 0.02, z), (x, -w + 0.02, z), (x, -w, z - 0.02), (x, -w, 0.27)]) for x, w, z in ((0.60, 0.115, 0.72), (0.44, 0.115, 0.62), (0.10, 0.110, 0.585), (0.05, 0.105, 0.640), (-0.34, 0.105, 0.640))]
    return [solid("Consola", "NegroBrillo", sweep(rows))]
