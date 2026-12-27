"""Palmeras de Sevilla: datilera, canaria, washingtonia y palmito elevado, con troncos de varias alturas."""

from collections.abc import Callable

import numpy as np

from car.parts import Array

from .leaves import Mesh, SHADES
from .skeleton import unit
from .trees import limb, merge

GOLDEN = 2.39996


def _quads(corners: Array, normals: Array, depth: Array, sway: Array, random: np.random.Generator, name: str, material: str, per: int) -> Mesh:
    """Cintas de cuatro esquinas; `per` cintas seguidas forman una hoja y comparten tono."""
    count = len(corners)
    shade = np.repeat(random.integers(0, SHADES, size=(count // per + 1, 2)), per, axis=0)[:count]
    uv = np.array([(0.1, 0.05), (0.9, 0.05), (0.7, 0.95), (0.3, 0.95)])[None] + shade[:, None]
    extra = np.repeat(np.column_stack([depth, sway])[:, None], 4, axis=1)
    faces = [(4 * k, 4 * k + 1, 4 * k + 2, 4 * k + 3) for k in range(count)]
    return Mesh(name, material, corners.reshape(-1, 3), faces, np.repeat(unit(normals), 4, axis=0), uv.reshape(-1, 2), extra.reshape(-1, 2))


def stem(height: float, radius: float, scars: float, bulge: float, material: str, random: np.random.Generator) -> Mesh:
    """Estípite con las cicatrices de las hojas en espiral. `bulge` ensancha la base."""
    sides = 24
    z = np.linspace(-0.15, height, max(int(height / 0.07), 20))
    way = random.uniform(0, 2 * np.pi)
    bend = 0.018 * height * (np.maximum(z, 0) / height) ** 2
    points = np.column_stack([np.cos(way) * bend, np.sin(way) * bend, z])
    radii = radius * (1 + bulge * np.exp(-np.maximum(z, 0) / (radius * 2.5)) + 0.25 * np.clip((z - height + 0.6) / 0.6, 0, 1))
    turns = np.linspace(0, 2 * np.pi, sides + 1)
    pattern = np.abs(np.sin(turns * 4 + z[:, None] * 13.0)) * np.abs(np.sin(turns * 4 - z[:, None] * 13.0))
    return merge("Tronco", material, [limb(points, radii, sides, ripple=1 + scars * pattern)], [np.zeros(len(points) * (sides + 1))])


def feather_crown(top: Array, fronds: int, length: float, leaflet: float, width: float, arch: float, low: float, random: np.random.Generator, material: str) -> list[Mesh]:
    """Hojas pinnadas arqueadas; `low` es el ángulo de las más viejas."""
    corners, normals, depth, sway, ribs = [], [], [], [], []
    for k in range(fronds):
        age = k / (fronds - 1)
        turn, lift = k * GOLDEN + random.normal(scale=0.08), np.radians(80 + (low - 80) * age**0.75) + random.normal(scale=0.06)
        out, reach = np.array([np.cos(turn), np.sin(turn), 0.0]), length * random.uniform(0.86, 1.08)
        s = np.linspace(0, 1, 40)
        slope = lift - arch * s**1.5
        spine = top + np.concatenate([[np.zeros(3)], np.cumsum((np.cos(slope)[:, None] * out + np.sin(slope)[:, None] * [0, 0, 1])[1:] * reach / 39, axis=0)])
        ribs.append(limb(spine[::3], np.linspace(0.024, 0.006, len(spine[::3])), 5))
        ahead = unit(np.gradient(spine, axis=0))
        side = np.array([-out[1], out[0], 0.0])
        above = np.cross(ahead, side) * -1
        t = np.linspace(0.14, 0.99, 46)
        base = np.column_stack([np.interp(t, s, spine[:, i]) for i in range(3)])
        way = np.column_stack([np.interp(t, s, ahead[:, i]) for i in range(3)])
        roof = np.column_stack([np.interp(t, s, above[:, i]) for i in range(3)])
        size = leaflet * np.sin(np.pi * np.clip(0.16 + 0.80 * t, 0, 1)) ** 0.6 * random.uniform(0.9, 1.1, len(t))
        for sign in (-1, 1):
            dir_ = unit(side * sign * 0.80 + way * 0.62 + roof * random.uniform(0.05, 0.40, (len(t), 1)))
            mid = base + dir_ * size[:, None] * 0.55
            tip = mid + unit(dir_ - [0, 0, 0.45]) * size[:, None] * 0.45
            w = way * width / 2
            for a, b, wa, wb in ((base, mid, 0.7, 1.0), (mid, tip, 1.0, 0.25)):
                corners.append(np.stack([a - w * wa, a + w * wa, b + w * wb, b - w * wb], axis=1))
                normals.append(roof * 0.8 + out * 0.25 + [0, 0, 0.35])
                depth.append(0.45 + 0.55 * t)
                sway.append(0.25 + 0.75 * t)
    green = _quads(np.concatenate(corners), np.concatenate(normals), np.concatenate(depth), np.concatenate(sway), random, "Palmas", material, 46)
    return [merge("Nervios", "HojaSeca", ribs, [np.linspace(0, 0.8, len(r[0])) for r in ribs]), green]


def fan(center: Array, out: Array, lift: float, radius: float, random: np.random.Generator, segments: int = 34) -> tuple[Array, Array]:
    """Hoja en abanico con las puntas caídas."""
    ahead = out * np.cos(lift) + np.array([0, 0, np.sin(lift)])
    side = np.array([-out[1], out[0], 0.0])
    roof = np.cross(side, ahead) * -1
    roof = roof if roof[2] >= 0 or abs(lift) > 1.2 else -roof
    turns = np.linspace(-2.2, 2.2, segments)
    ways = np.cos(turns)[:, None] * ahead + np.sin(turns)[:, None] * side + roof * 0.10
    reach = radius * (0.78 + 0.22 * np.cos(turns)) * random.uniform(0.92, 1.05, segments)
    cross = -np.sin(turns)[:, None] * ahead + np.cos(turns)[:, None] * side
    wide = (reach * 0.62 * 4.4 / segments * 0.52)[:, None]
    mid = center + ways * reach[:, None] * 0.62
    tip = mid + unit(ways - [0, 0, 0.65]) * reach[:, None] * 0.38
    fold = roof * 0.02
    inner = np.stack([np.broadcast_to(center - fold, mid.shape), np.broadcast_to(center + fold, mid.shape), mid + cross * wide, mid - cross * wide], axis=1)
    outer = np.stack([mid - cross * wide, mid + cross * wide, tip + cross * wide * 0.12, tip - cross * wide * 0.12], axis=1)
    return np.concatenate([inner, outer]), np.broadcast_to(roof + out * 0.35, (2 * segments, 3))


def fan_crown(top: Array, green: int, dry: int, stalk: float, radius: float, random: np.random.Generator) -> list[Mesh]:
    """Copa de abanicos y, debajo, la falda de hojas secas."""
    result, stalks = [], []
    for name, material, count, high, low in (("Palmas", "HojaAbanico", green, 82, -22), ("Falda", "HojaSeca", dry, -48, -84)):
        if not count:
            continue
        corners, normals = [], []
        for k in range(count):
            age = k / max(count - 1, 1)
            turn, lift = k * GOLDEN + (0 if name == "Palmas" else 1.0), np.radians(high + (low - high) * age**0.8) + random.normal(scale=0.08)
            out = np.array([np.cos(turn), np.sin(turn), 0.0])
            start = top + out * 0.10 - [0, 0, 0.05 if name == "Palmas" else 0.15 + 1.1 * age]
            reach = stalk * random.uniform(0.85, 1.1) * (1.0 if name == "Palmas" else 0.45)
            s = np.linspace(0, 1, 6)[:, None]
            path = start + (out * np.cos(lift) + np.array([0, 0, np.sin(lift)])) * s * reach - [0, 0, 1] * s**2 * 0.18 * reach
            stalks.append(limb(path, np.linspace(0.020, 0.011, 6), 5))
            c, n = fan(path[-1], out, lift - 0.35, radius * random.uniform(0.88, 1.08), random)
            corners.append(c)
            normals.append(n)
        corners = np.concatenate(corners)
        away = np.linalg.norm(corners.mean(axis=1) - top, axis=1)
        result.append(_quads(corners, np.concatenate(normals), np.clip(away / (stalk + radius), 0.3, 1), np.clip(away / (stalk + radius), 0, 1) * (1.0 if name == "Palmas" else 0.4), random, name, material, 68))
    return [merge("Peciolos", "HojaAbanico", stalks, [np.zeros(len(r[0])) for r in stalks]), *result]


def date_palm(height: float, seed: int) -> list[Mesh]:
    random = np.random.default_rng(seed)
    trunk = stem(height - 1.6, 0.17, 0.16, 0.35, "CortezaPalmera", random)
    top = np.array([*trunk.vertices[-24:].mean(axis=0)[:2], height - 1.65])
    return [trunk, *feather_crown(top, 62, 3.0, 0.42, 0.036, 1.05, -42, random, "HojaPalma")]


def canary_palm(height: float, seed: int) -> list[Mesh]:
    random = np.random.default_rng(seed)
    trunk = stem(height - 2.2, 0.33, 0.14, 0.18, "CortezaPalmera", random)
    top = np.array([*trunk.vertices[-24:].mean(axis=0)[:2], height - 2.3])
    return [trunk, *feather_crown(top, 105, 3.8, 0.46, 0.034, 1.35, -40, random, "HojaPalma")]


def washingtonia(height: float, radius: float, seed: int, dry: int = 34) -> list[Mesh]:
    random = np.random.default_rng(seed)
    trunk = stem(height - 1.3, radius, 0.03, 0.75, "CortezaWashingtonia", random)
    top = np.array([*trunk.vertices[-24:].mean(axis=0)[:2], height - 1.3])
    return [trunk, *fan_crown(top, 34, dry, 1.05, 0.95, random)]


def windmill_palm(seed: int) -> list[Mesh]:
    random = np.random.default_rng(seed)
    trunk = stem(2.4, 0.10, 0.12, 0.1, "CortezaPalmera", random)
    top = np.array([*trunk.vertices[-24:].mean(axis=0)[:2], 2.4])
    return [trunk, *fan_crown(top, 26, 6, 0.55, 0.50, random)]


PIECES: dict[str, Callable[[], list[Mesh]]] = {
    "Datilera0": lambda: date_palm(8.0, 901), "Datilera1": lambda: date_palm(12.5, 902), "Datilera2": lambda: date_palm(17.0, 903), "Canaria0": lambda: canary_palm(7.5, 911),
    "Washingtonia0": lambda: washingtonia(8.5, 0.34, 921), "Washingtonia1": lambda: washingtonia(13.0, 0.23, 922), "Washingtonia2": lambda: washingtonia(18.5, 0.21, 923), "Palmito0": lambda: windmill_palm(931),
}
