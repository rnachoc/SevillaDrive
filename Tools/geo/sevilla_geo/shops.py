"""Comercios: rótulo, interior y fachada de cada local. Los nombres son inventados."""

import zlib
from collections.abc import Sequence
from typing import Any, NamedTuple

import numpy as np
import shapely

from .betis import Place

# Interior modelado en Blender de cada rótulo.
INTERIORS = ("Bar1", "Bar2", "Bar3", "Heladeria", "Ceramica", "Bar2", "Bar1", "Cafe", "Bar3", "Bar1", "Bar2", "Ceramica", "Ceramica", "Papeleria", "Libreria", "Zapateria",
             "Ultramarinos", "Fruteria", "Merceria", "Farmacia", "Confiteria", "Floristeria", "Merceria", "Regalos", "Bar3", "Cafe", "Joyeria", "Optica", "Peluqueria", "Panaderia", "Ferreteria", "Jugueteria")
# Medio ancho y fondos de la habitación tras el hueco, en metros. Deben cubrir la de Blender.
ROOM_HALF_M, ROOM_NEAR_M = 1.38, 0.16
# De la más honda a la que solo tiene escaparate y estantería.
ROOM_FAR_M = {"Interior": 2.47, "Vitrina": 1.12}
CLOSED_SHARE = 0.08
CROSS_OFFSET_M = 1.42


class Shop(NamedTuple):
    """Local sin asignar: colores de la fachada, sitio del hueco y del rótulo, y la habitación que cabe detrás."""

    variant: str
    place: Place
    board: Place
    modern: bool = False
    space: str = ""


def room(edge: Any, u: float, far: float) -> shapely.Polygon:
    """Planta de la habitación que hay tras un hueco."""
    left, right = edge.at([u - ROOM_HALF_M, u + ROOM_HALF_M], -ROOM_NEAR_M), edge.at([u + ROOM_HALF_M, u - ROOM_HALF_M], -far)
    return shapely.Polygon([*left, *right])


def fits(plan: shapely.Polygon, footprint: Any, taken: Sequence[shapely.Polygon]) -> bool:
    """La habitación no puede salirse del edificio ni pisar la de otro comercio."""
    return bool(footprint.contains(plan)) and not any(plan.overlaps(other) or plan.equals(other) for other in taken)


def widest(edge: Any, u: float, footprint: Any, taken: Sequence[shapely.Polygon]) -> tuple[str, shapely.Polygon | None]:
    """La habitación más honda que cabe tras un hueco."""
    for space, far in ROOM_FAR_M.items():
        plan = room(edge, u, far)
        if fits(plan, footprint, taken):
            return space, plan
    return "", None


def chance(shop: Shop, salt: int) -> float:
    """Número entre 0 y 1 propio de cada local, siempre el mismo."""
    return zlib.crc32(f"{shop.place.x:.2f} {shop.place.y:.2f} {salt}".encode()) / 2**32


def front(shop: Shop, kind: str) -> str:
    """Tipo de fachada comercial."""
    if chance(shop, 1) < CLOSED_SHARE:
        return "TiendaCerrada"
    if kind.startswith("Bar") and not shop.modern:
        return "TiendaTaberna" if chance(shop, 2) < 0.6 else "TiendaMadera"
    return "TiendaMetal" if chance(shop, 2) < (0.85 if shop.modern else 0.35) else "TiendaMadera"


def beside(place: Place, offset: float) -> Place:
    """Sitio desplazado a lo largo de la fachada, a la derecha de quien la mira."""
    turn = np.radians(place.yaw + 90)
    return place._replace(x=round(place.x + offset * float(np.cos(turn)), 3), y=round(place.y + offset * float(np.sin(turn)), 3))


def furnish(shop: Shop, sign: int) -> list[tuple[str, Place]]:
    """Piezas de un local con su rótulo."""
    kind = INTERIORS[sign]
    pieces = [(f"Rotulo{sign}", shop.board)]
    if kind == "Farmacia":
        pieces.append(("CruzFarmacia", beside(shop.board, CROSS_OFFSET_M)))
    # Sin sitio para el interior, el local queda con la persiana echada.
    style = front(shop, kind) if shop.space else "TiendaCerrada"
    pieces.append((f"{style}|{shop.variant}", shop.place))
    return pieces if style == "TiendaCerrada" else [*pieces, (f"{shop.space}{kind}", shop.place), ("Luna", shop.place)]


def assign(shops: Sequence[Shop]) -> list[tuple[str, Place]]:
    """Da a cada tienda el rótulo que queda más lejos de otro igual, y lo que le corresponde."""
    used: list[list[tuple[float, float]]] = [[] for _ in INTERIORS]
    result = []
    for shop in shops:
        gaps = [min((np.hypot(shop.place.x - x, shop.place.y - y) for x, y in spots), default=np.inf) for spots in used]
        sign = int(np.argmax(gaps))
        used[sign].append((shop.place.x, shop.place.y))
        result += furnish(shop, sign)
    return result
