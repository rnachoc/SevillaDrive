"""Aspecto de cada fachada de Betis, anotado a la vista de fotografías con licencia libre (ver docs/BETIS.md).

Las que no están en `SEEN` no se ven bien en ninguna foto: su reparto es una estimación con las proporciones de la calle.
"""

import zlib
from typing import NamedTuple

import numpy as np

# Un carácter por vano, de sur a norte.
KINDS = {"P": "Portal", "G": "Garaje", "T": "Tienda", "R": "Reja", "V": "Ventana", "B": "Balcon", "C": "Balconera", "D": "Balconera", "A": "ArcoVentana", "O": "ArcoBalcon", "M": "Cierro"}
# Vanos unidos por un balcón corrido.
LONG_BALCONY = "C"


class Look(NamedTuple):
    wall: str
    trim: str
    wood: str
    ground: str
    floors: tuple[str, ...]
    roof: str = "pretil"
    corners: str = ""
    base: str = ""


SEEN: dict[str, Look] = {
    # Plaza de toros: cal y molduras de albero; el reparto de huecos es una estimación.
    "4621015": Look("Blanco", "Albero", "Granate", "RRRRRPRRRRRR", ("BVVBVVBVVBVV", "VVVVVVVVVVVV"), "teja"),
    "4621014": Look("Blanco", "Albero", "Granate", "RRRPRRRRRRR", ("VBVVBVVBVVB", "VVVVVVVVVVV", "VVVVVVVVVVV"), "teja"),
    "4418308": Look("Blanco", "Albero", "Verde", "TPT", ("BBB", "BBB")),
    "4418307": Look("Blanco", "Albero", "Verde", "PT", ("CC", "OO"), "teja"),
    "4418306": Look("Celeste", "Blanco", "Azul", "GP", ("CC", "OO"), "remates"),
    "4418305": Look("Blanco", "Albero", "Madera", "TPT", ("BBB", "VVV"), "baranda"),
    "4418304": Look("Blanco", "Ladrillo", "Blanca", "TTPT", ("CCCC", "CCCC"), "baranda", "Ladrillo"),
    "4418303": Look("Blanco", "Ladrillo", "Verde", "PT", ("BB", "OO"), "baranda", "Ladrillo", "Ladrillo"),
    "4418302": Look("Crema", "Ladrillo", "Madera", "TTPTT", ("BBBBB", "BBBBB"), "baranda", "Ladrillo"),
    "4418301": Look("Granate", "Blanco", "Blanca", "TPTT", ("OOOO", "AAAA"), "pretil", "Blanco"),
    "4419014": Look("Albero", "Granate", "Blanca", "TTPT", ("CVVC", "CVVC")),
    "4419012": Look("Blanco", "Granate", "Granate", "TPTT", ("BVVB", "BVVB", "BVVB"), "baranda"),
    "4419011": Look("Crema", "Blanco", "Verde", "TPT", ("BBB", "BBB"), "pretil", "", "Verde"),
    "4419010": Look("Albero", "Blanco", "Madera", "PT", ("OO", "OO"), "remates"),
    "4419009": Look("Blanco", "Blanco", "Negra", "PT", ("BB", "BB", "BB")),
    "4419008": Look("Granate", "Blanco", "Blanca", "TPT", ("BBB",), "pretil", "Blanco"),
    "4419007": Look("Gris", "Blanco", "Negra", "PT", ("BB", "VV"), "remates"),
    "4419006": Look("Blanco", "Albero", "Madera", "TTPTT", ("CC.CC", "CC.CC", "AAAAAA"), "teja"),
    "4419005": Look("Celeste", "Blanco", "Blanca", "TTPTT", ("BBBBB", "BBBBB")),
    "4419004": Look("Blanco", "Blanco", "Negra", "TPT", ("OVO", "AVA"), "baranda"),
    "4419003": Look("Blanco", "Blanco", "Blanca", "TP", ("CCC",), "baranda"),
    "4419002": Look("Amarillo", "Ladrillo", "Madera", "RTPTR", ("BMBMB", "BVBVB", "AAAAAAA"), "teja", "Ladrillo"),
    "4419001": Look("Crema", "Granate", "Madera", "TPT", ("BMB", "BBB"), "pretil", "Granate"),
    "4320009": Look("Amarillo", "Albero", "Verde", "TPT", ("BBB", "BBB", "VVV")),
    "4320010": Look("Amarillo", "Albero", "Verde", "TPT", ("BBB", "BBB", "VVV"), "teja"),
    "4320008": Look("Blanco", "Albero", "Verde", "TP", ("AM",)),
    "4320007": Look("Blanco", "Albero", "Negra", "PT", ("BB", "BB"), "baranda"),
    "4320006": Look("Rosa", "Blanco", "Verde", "TPT", ("BBB", "BBB"), "teja"),
    "4320005": Look("Blanco", "Albero", "Madera", "TPT", ("BBB", "AAA"), "teja"),
    "4320004": Look("Gris", "Blanco", "Blanca", "PR", ("BB", "VV")),
    "4320003": Look("Blanco", "Albero", "Verde", "RTPTR", ("CCCCC", "BBBBB"), "teja"),
    "4320002": Look("Crema", "Blanco", "Madera", "TPT", ("CCC", "VVV")),
    "4320001": Look("Ocre", "Blanco", "Verde", "TTPTTTPTT", ("BVBVBVBVB", "BVBVBVBVB", "BVBVBVBVB", "AAAAAAAAA"), "teja"),
}
# Pinturas habituales en las fotos generales de la calle, con su frecuencia aproximada.
PAINTS = (("Blanco", "Albero"), ("Blanco", "Albero"), ("Blanco", "Albero"), ("Blanco", "Granate"), ("Blanco", "Gris"), ("Albero", "Blanco"), ("Crema", "Blanco"), ("Celeste", "Blanco"), ("Amarillo", "Blanco"), ("Rosa", "Blanco"))
# Bloques de pisos de los años sesenta y setenta: ladrillo visto o pintura clara y ventanas seguidas.
BLOCK_PAINTS = (("Ladrillo", "Blanco"), ("Ladrillo", "Crema"), ("Blanco", "Gris"), ("Crema", "Blanco"), ("Blanco", "Crema"))
BLOCK_ROWS = (("V", "V", "C", "C"), ("B", "V"), ("C", "C", "V"), ("V", "V", "B"))
BLOCK_FLOORS = 6
WOODS = ("Verde", "Verde", "Madera", "Madera", "Blanca", "Negra")
ROOFS = ("pretil", "pretil", "teja", "baranda", "remates")
UPPER = ("B", "B", "V", "O", "C")
BAY_M = 3.0
SHOP_BAY_M = 2.75


def estimated(parcel: str, width: float, floors: int, commercial: bool) -> Look:
    """Fachada verosímil, siempre la misma para cada parcela."""
    random = np.random.default_rng(zlib.crc32(parcel.encode()))
    count = max(1, int(width // BAY_M))
    wall, trim = PAINTS[random.integers(len(PAINTS))]
    shops = commercial and width / count >= SHOP_BAY_M
    ground = ["T" if shops and random.random() < 0.6 else "R" for _ in range(count)]
    ground[int(random.integers(count))] = "P"
    first = UPPER[random.integers(len(UPPER))]
    others = "V" if first == "V" else UPPER[random.integers(3)]
    rows = [first * count] + [others * count] * max(floors - 2, 0)
    if count % 2 and random.random() < 0.25:
        rows[0] = rows[0][: count // 2] + "M" + rows[0][count // 2 + 1 :]
    return Look(wall, trim, WOODS[random.integers(len(WOODS))], "".join(ground), tuple(rows[: max(floors - 1, 0)]), ROOFS[random.integers(len(ROOFS))])


def block(parcel: str, width: float, floors: int, commercial: bool) -> Look:
    """Bloque de pisos verosímil: el mismo reparto en todas las plantas."""
    random = np.random.default_rng(zlib.crc32(parcel.encode()))
    count = max(1, int(width // BAY_M))
    wall, trim = BLOCK_PAINTS[random.integers(len(BLOCK_PAINTS))]
    ground = ["T" if commercial and random.random() < 0.75 else "R" for _ in range(count)]
    ground[count // 2] = "P"
    rows = BLOCK_ROWS[random.integers(len(BLOCK_ROWS))]
    return Look(wall, trim, ("Blanca", "Negra")[random.integers(2)], "".join(ground), ("".join(rows[k % len(rows)] for k in range(count)),) * (floors - 1), "pretil")


def look(parcel: str, width: float, floors: int, commercial: bool) -> Look:
    return SEEN.get(parcel[:7]) or (block if floors >= BLOCK_FLOORS else estimated)(parcel, width, floors, commercial)
