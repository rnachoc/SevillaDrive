"""Lo que se añade a una fachada con el uso: bajantes, cables, persianas de cadenilla, jardineras, aparatos de aire y antenas.

El reparto es inventado, pero fijo para cada edificio: no hay ningún dato que lo dé.
"""

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import numpy as np
import shapely

if TYPE_CHECKING:
    from .facades import Bay, Edge, Facade, Look, Storeys

PIPE_CLEARANCE_M = 0.30
GUARD_M = 1.8
CABLE_M = 2.0
CABLE_DROP_M = 0.42
SHUTTER_REACH_M = 1.25
NUMBER_REACH_M = 1.10


def free(holes: Sequence[Any], u: float, low: float, high: float, reach: float) -> bool:
    """Si queda libre de huecos una banda vertical de la fachada."""
    band = shapely.box(u - reach, low, u + reach, high)
    return not any(band.intersects(hole) for hole in holes)


def downpipe(facade: "Facade", edge: "Edge", plan: "Storeys", holes: Sequence[Any], style: "Look") -> None:
    """Bajante junto a un extremo de la fachada, si no pisa ningún hueco."""
    margin = 0.58 if style.corners else 0.16
    base = plan.levels[0]
    for u in (margin, edge.length - margin):
        if margin < edge.length / 2 and free(holes, u, base, plan.top, PIPE_CLEARANCE_M):
            facade.place("Guardacanos", edge, u, base)
            for k in range(int(plan.top - 0.3 - base - GUARD_M)):
                facade.place("Bajante", edge, u, base + GUARD_M + k)
            facade.place("Bajante", edge, u, plan.top - 1.25)
            return


def cables(facade: "Facade", edge: "Edge", plan: "Storeys", holes: Sequence[Any]) -> None:
    """Cables grapados bajo la imposta de la primera planta."""
    if len(plan.levels) < 2 or edge.length < CABLE_M:
        return
    z = plan.levels[1] - CABLE_DROP_M
    count = round(edge.length / CABLE_M)
    step = edge.length / count
    for k in range(count):
        u = (k + 0.5) * step
        if free(holes, u, z - 0.1, z + 0.12, step / 2):
            facade.place("Cables", edge, u, z, 0.0, step / CABLE_M)


def openings(facade: "Facade", edge: "Edge", bays: Sequence["Bay"], holes: Sequence[Any], style: "Look", main: bool, sill: float, random: np.random.Generator) -> None:
    """Persianas, jardineras, contraventanas, números y aparatos de aire, según el hueco."""
    paint = f"{style.trim}|{style.wood}"
    shuttered = main and random.random() < 0.16
    for bay in bays:
        others = [h for h, b in zip(holes, bays) if b is not bay]
        chance = random.random()
        if bay.kind == "Balcon" and not bay.long:
            if chance < 0.24:
                facade.place(f"Alicantina|{paint}", edge, bay.u, bay.base)
            elif chance < 0.48:
                facade.place("Jardinera", edge, bay.u + float(random.uniform(-0.35, 0.35)), bay.base)
        elif bay.kind == "Ventana" and shuttered:
            if free(others, bay.u, bay.base + sill, bay.base + sill + 1.45, SHUTTER_REACH_M) and SHUTTER_REACH_M < bay.u < edge.length - SHUTTER_REACH_M:
                facade.place(f"Contraventana|{paint}", edge, bay.u, bay.base + sill)
        elif bay.kind == "Ventana" and not main and chance < 0.30:
            facade.place("Aire", edge, bay.u, bay.base + sill - 0.80)
        elif bay.kind == "Portal":
            side = next((s for s in (1, -1) if 0.2 < bay.u + s * NUMBER_REACH_M < edge.length - 0.2 and free(others, bay.u + s * NUMBER_REACH_M, bay.base + 1.2, bay.base + 2.2, 0.15)), 0)
            if side:
                facade.place("Numero", edge, bay.u + side * NUMBER_REACH_M, bay.base)


def roof(facade: "Facade", edge: "Edge", footprint: Any, top: float, random: np.random.Generator) -> None:
    """Antena y chimenea en la azotea, separadas del borde."""
    inside = footprint.buffer(-1.2)
    if inside.is_empty:
        return
    low_x, low_y, high_x, high_y = inside.bounds
    spots = random.uniform((low_x, low_y), (high_x, high_y), size=(12, 2))
    kept = [p for p in spots if inside.contains(shapely.Point(p))]
    for piece, chance, spot in zip(("Antena", "Chimenea"), (0.75, 0.45), kept):
        if random.random() < chance:
            way = spot - edge.start
            facade.place(piece, edge, float(way @ edge.along), top, float(way @ edge.outward))
