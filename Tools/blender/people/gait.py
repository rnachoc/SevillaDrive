"""Ciclos de marcha, carrera y espera: giro de cada articulación en grados según la fase del ciclo."""

from collections.abc import Sequence

import numpy as np

# Fase y ángulo de cada pierna desde que apoya el talón. Valores medios de la marcha humana sana.
WALK = {
    "thigh": ((0.0, 28), (0.12, 24), (0.30, 6), (0.50, -11), (0.60, -5), (0.75, 20), (0.87, 30)),
    "calf": ((0.0, 4), (0.13, 17), (0.38, 5), (0.50, 10), (0.62, 38), (0.73, 60), (0.87, 24), (0.96, 3)),
    "foot": ((0.0, 0), (0.07, -6), (0.30, 6), (0.48, 11), (0.62, -17), (0.75, -4), (0.88, 1)),
    "ball": ((0.0, 0), (0.42, 0), (0.58, 24), (0.70, 0)),
}
RUN = {
    "thigh": ((0.0, 38), (0.16, 18), (0.34, -14), (0.48, -10), (0.70, 45), (0.86, 52)),
    "calf": ((0.0, 14), (0.14, 38), (0.34, 16), (0.55, 88), (0.68, 100), (0.88, 32)),
    "foot": ((0.0, 4), (0.15, 20), (0.35, -22), (0.60, -8), (0.85, 4)),
    "ball": ((0.0, 0), (0.22, 0), (0.33, 22), (0.45, 0)),
}
SECONDS = {"Andar": 1.08, "Correr": 0.70, "Esperar": 4.0}
FPS = 30


def cycle(keys: Sequence[tuple[float, float]], phase: float) -> float:
    """Curva periódica suave por los puntos dados."""
    times, values = (np.array(v, dtype=float) for v in zip(*keys))
    t, v = np.concatenate([times - 1, times, times + 1]), np.tile(values, 3)
    slope = np.gradient(v, t)
    at = phase % 1.0
    i = int(np.clip(np.searchsorted(t, at, side="right") - 1, 0, len(t) - 2))
    h = t[i + 1] - t[i]
    u = (at - t[i]) / h
    return float((1 + 2 * u) * (1 - u) ** 2 * v[i] + u * (1 - u) ** 2 * h * slope[i] + u**2 * (3 - 2 * u) * v[i + 1] + u**2 * (u - 1) * h * slope[i + 1])


def pose(clip: str, phase: float) -> dict[str, tuple[float, float, float]]:
    """Giros (flexión, inclinación lateral, torsión) de cada hueso. La flexión positiva lleva el hueso hacia delante."""
    if clip == "Esperar":
        return _idle(phase)
    legs, swing, bend, lean = (WALK, 21.0, 16.0, 2.0) if clip == "Andar" else (RUN, 38.0, 82.0, 9.0)
    turn = 2 * np.pi * phase
    result: dict[str, tuple[float, float, float]] = {}
    for side, shift in (("l", 0.0), ("r", 0.5)):
        at = phase + shift
        result[f"thigh_{side}"] = (cycle(legs["thigh"], at), 0.0, 0.0)
        result[f"calf_{side}"] = (-cycle(legs["calf"], at), 0.0, 0.0)
        result[f"foot_{side}"] = (cycle(legs["foot"], at), 0.0, 0.0)
        result[f"ball_{side}"] = (cycle(legs["ball"], at), 0.0, 0.0)
        # Cada brazo acompaña a la pierna contraria.
        ahead = -np.cos(2 * np.pi * at)
        result[f"upperarm_{side}"] = (swing * ahead + 2.0, 0.0, 0.0)
        result[f"lowerarm_{side}"] = (bend + swing * 0.45 * (1 + ahead), 0.0, 0.0)
    twist = 5.0 if clip == "Andar" else 9.0
    result["pelvis"] = (-lean * 0.4, 2.5 * np.sin(turn), twist * np.cos(turn))
    result["spine_01"] = (-lean * 0.6, -2.0 * np.sin(turn), -twist * 0.7 * np.cos(turn))
    result["spine_02"] = (0.0, -0.8 * np.sin(turn), -twist * 0.8 * np.cos(turn))
    result["neck_01"] = (lean * 0.5, 0.3 * np.sin(turn), twist * 0.3 * np.cos(turn))
    result["head"] = (lean * 0.5, 0.0, twist * 0.2 * np.cos(turn))
    return result


def _idle(phase: float) -> dict[str, tuple[float, float, float]]:
    """Peso sobre una pierna, respiración y una mirada a los lados."""
    slow, breath = np.sin(2 * np.pi * phase), np.sin(4 * np.pi * phase)
    return {"pelvis": (0.0, 2.0 + 0.8 * slow, 0.0), "spine_01": (0.4 * breath, -1.6 - 0.6 * slow, 0.0), "spine_02": (0.7 * breath, -0.6, 1.5 * slow),
            "neck_01": (-1.0, 0.0, 9.0 * slow), "head": (-1.5, 0.5 * slow, 10.0 * slow), "thigh_l": (3.0, -2.0 - 0.8 * slow, 4.0), "calf_l": (-5.0, 0.0, 0.0), "foot_l": (2.0, 0.0, 0.0),
            "thigh_r": (0.0, -2.0 - 0.8 * slow, -3.0), "upperarm_l": (2.0 + breath, 0.0, 0.0), "lowerarm_l": (12.0, 0.0, 0.0), "upperarm_r": (-1.0 + breath, 0.0, 0.0), "lowerarm_r": (9.0, 0.0, 0.0)}
