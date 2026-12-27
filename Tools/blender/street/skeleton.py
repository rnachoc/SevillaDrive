"""Ramas de un árbol: crecen hacia los puntos libres de la copa (colonización del espacio)."""

from collections.abc import Sequence
from typing import NamedTuple

import numpy as np

from car.parts import Array

MAX_ROUNDS = 260


class Skeleton(NamedTuple):
    """Nudos en orden de crecimiento: el padre de cada uno siempre va antes. El primero es su propio padre."""

    points: Array
    parents: Array
    radii: Array


def unit(vectors: Array) -> Array:
    return vectors / np.maximum(np.linalg.norm(vectors, axis=-1, keepdims=True), 1e-9)


def crown_points(low: float, high: float, radius: float, profile: Sequence[tuple[float, float]], count: int, random: np.random.Generator) -> Array:
    """Puntos dentro de una copa irregular. `profile` da el radio relativo a cada altura, de 0 a 1."""
    heights, widths = np.array(profile).T
    lobes = unit(random.normal(size=(8, 3)) * [1, 1, 0.6])
    t = random.uniform(0, 1, count * 6)
    limit = np.interp(t, heights, widths)
    t = t[random.uniform(0, 1, len(t)) < limit**2][:count]
    limit = np.interp(t, heights, widths)
    turn = random.uniform(0, 2 * np.pi, len(t))
    ways = unit(np.column_stack([np.cos(turn), np.sin(turn), (t - 0.5) * 1.4]))
    lump = 0.62 + 0.46 * np.clip((np.max(ways @ lobes.T, axis=1) - 0.60) / 0.36, 0, 1)
    out = radius * limit * lump * random.uniform(0, 1, len(t)) ** 0.42
    return np.column_stack([np.cos(turn) * out, np.sin(turn) * out, low + (high - low) * t])


def trunk_points(height: float, step: float, lean: float, random: np.random.Generator) -> Array:
    count = max(int(height / step), 3)
    t = np.linspace(0, 1, count + 1)
    way = random.uniform(0, 2 * np.pi)
    bend = lean * (t**1.6) + 0.35 * lean * np.sin(t * np.pi * 1.7 + way)
    return np.column_stack([np.cos(way) * bend, np.sin(way) * bend, t * height])


def _crowded(points: Array, parents: Array, origins: Array, fresh: Array, step: float) -> Array:
    """Nudos nuevos que caerían encima de una rama que ya sale del mismo sitio."""
    return np.array([np.min(np.linalg.norm(points[parents == o] - p, axis=1), initial=np.inf) < step * 0.35 for o, p in zip(origins, fresh)], dtype=bool)


def grow(trunk: Array, targets: Array, step: float, reach: float, near: float, random: np.random.Generator, lift: float = 0.0) -> tuple[Array, Array]:
    """Alarga las ramas hacia los objetivos y retira los que ya tienen una rama cerca."""
    points, parents = trunk.copy(), np.maximum(np.arange(len(trunk)) - 1, 0)
    apart = np.linalg.norm(targets[:, None] - points[None], axis=2)
    closest, distance = apart.argmin(axis=1), apart.min(axis=1)
    for _ in range(MAX_ROUNDS):
        active = distance < max(reach, float(distance.min()) * 1.05)
        sources, wanted = closest[active], targets[active]
        pull = np.zeros((len(points), 3))
        np.add.at(pull, sources, unit(wanted - points[sources]))
        growing, first = np.unique(sources, return_index=True)
        ways = unit(pull[growing]) + random.normal(scale=0.16, size=(len(growing), 3)) + [0, 0, lift]
        # Si los objetivos tiran por igual a los dos lados, la rama repetiría su camino: sigue a uno solo.
        stuck = _crowded(points, parents, growing, points[growing] + unit(ways) * step, step)
        ways[stuck] = wanted[first[stuck]] - points[growing[stuck]]
        fresh = points[growing] + unit(ways) * step
        crowded = _crowded(points, parents, growing, fresh, step)
        reached = np.isin(closest, growing[crowded]) & active
        fresh, growing = fresh[~crowded], growing[~crowded]
        if not len(fresh):
            targets, closest, distance = targets[~reached], closest[~reached], distance[~reached]
            if not len(targets):
                break
            continue
        apart = np.linalg.norm(targets[:, None] - fresh[None], axis=2)
        better = apart.min(axis=1) < distance
        closest = np.where(better, len(points) + apart.argmin(axis=1), closest)
        distance = np.minimum(distance, apart.min(axis=1))
        points, parents = np.vstack([points, fresh]), np.concatenate([parents, growing])
        keep = distance > near
        targets, closest, distance = targets[keep], closest[keep], distance[keep]
        if not len(targets):
            break
    return points, parents


def sprout(points: Array, parents: Array, fixed: int, center: Array, crown: Array, each: int, length: float, random: np.random.Generator) -> tuple[Array, Array]:
    """Añade ramillas de tres tramos a las ramas de fuera de la copa. Devuelve también sus padres."""
    away = np.linalg.norm((points - center) / crown, axis=1)
    bearers = np.flatnonzero((np.arange(len(points)) >= fixed) & (away > 0.42))
    origins = np.repeat(bearers, each)
    out = unit((points[origins] - center) / crown)
    ahead = unit(points[origins] - points[parents[origins]])
    ways = unit(unit(random.normal(size=(len(origins), 3))) * 0.9 + out * 0.55 + ahead * 0.35)
    reach = length * random.uniform(0.45, 1.15, len(origins))[:, None] / 3
    result, links, last, tail = [points], [parents], points[origins], origins
    for _ in range(3):
        fresh = last + ways * reach
        links.append(tail)
        tail = np.arange(len(fresh)) + sum(map(len, result))
        result.append(fresh)
        last, ways = fresh, unit(ways + random.normal(scale=0.28, size=ways.shape) - [0, 0, 0.08])
    return np.vstack(result), np.concatenate(links)


def thicken(parents: Array, base: float, tip: float, power: float = 2.4) -> Array:
    """Cada rama es tan gruesa como las que salen de ella juntas; la escala se ajusta al tronco."""
    load = np.zeros(len(parents))
    children = np.bincount(parents[1:], minlength=len(parents))
    for k in range(len(parents) - 1, 0, -1):
        load[k] += 1.0 if children[k] == 0 else 0.0
        load[parents[k]] += load[k]
    load[0] = max(load[0], 1.0)
    return np.maximum(base * (load / load[0]) ** (1 / power), tip)


def relax(points: Array, parents: Array, fixed: int, rounds: int = 3) -> Array:
    """Suaviza los quiebros sin mover el pie del tronco."""
    counts = np.bincount(parents[1:], minlength=len(parents)).astype(float)
    for _ in range(rounds):
        total = np.zeros_like(points)
        np.add.at(total, parents[1:], points[1:])
        middle = (total + points[parents]) / (counts + 1)[:, None]
        ends = counts == 0
        moved = points * 0.5 + middle * 0.5
        moved[ends], moved[:fixed] = points[ends], points[:fixed]
        points = moved
    return points


def chains(skeleton: Skeleton) -> list[Array]:
    """Ramas completas, de la horquilla a la punta. La continuación es siempre la más gruesa."""
    points, parents, radii = skeleton
    children: list[list[int]] = [[] for _ in points]
    for k in range(1, len(points)):
        children[parents[k]].append(k)
    result, pending = [], [(0, 0)]
    while pending:
        origin, node = pending.pop()
        chain = [origin] if origin != node else []
        while True:
            chain.append(node)
            if not children[node]:
                break
            following = max(children[node], key=lambda c: radii[c])
            pending += [(node, c) for c in children[node] if c != following]
            node = following
        if len(chain) > 1:
            result.append(np.array(chain))
    return result
