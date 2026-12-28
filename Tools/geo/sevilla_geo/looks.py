"""Aspecto de las fachadas del circuito, anotado a la vista de fotografías con licencia libre (ver docs/REFERENCIAS.md).

Las que no están en `SEEN` no se ven bien en ninguna foto: su reparto es una estimación con las proporciones de la calle.
"""

import zlib
from typing import NamedTuple

import numpy as np

# Un carácter por vano, de izquierda a derecha según se mira desde la calle: en Betis, de sur a norte.
KINDS = {"P": "Portal", "G": "Garaje", "S": "PortonArco", "T": "Tienda", "R": "Reja", "V": "Ventana", "B": "Balcon", "C": "Balconera", "D": "Balconera", "A": "ArcoVentana", "O": "ArcoBalcon", "M": "Cierro",
         "L": "Balconera", "Z": "Corredera", "F": "Balcon", "N": "Cierro", "Q": "ArcoGaleria"}
# Vanos unidos por un balcón corrido, un mirador de hierro o una terraza.
LONG = {"C": "Corrido", "L": "Mirador", "Z": "Terraza"}
# Lo que corona el vano.
CROWNS = {"F": "Fronton", "N": "Tejadillo"}


class Look(NamedTuple):
    wall: str
    trim: str
    wood: str
    ground: str
    floors: tuple[str, ...]
    roof: str = "pretil"
    corners: str = ""
    base: str = ""
    frieze: str = ""
    # Plantas que se ven en la foto cuando no son las del Catastro, que cuenta las entreplantas.
    levels: int = 0
    # Plantas pintadas con el color de `base`, contando la baja.
    painted: int = 1


SEEN: dict[str, Look] = {
    # Betis sur, de Plaza de Cuba al nº 56: fotos aéreas de 2005. Plantas y anchos comprobados con el Catastro.
    "4616011": Look("Amarillo", "Blanco", "Blanca", "TTPT", ("VVVV", "VVVV"), "pretil", "Ladrillo"),
    "4616010": Look("Rosa", "Blanco", "Madera", "PT", ("BB", "VV"), "teja"),
    "4616009": Look("Blanco", "Ladrillo", "Madera", "TTPTT", ("VBBBV", "VAAAV"), "pretil", "Ladrillo"),
    "4616008": Look("Blanco", "Crema", "Verde", "TPT", ("BBB", "OOO"), "remates"),
    "4616007": Look("Amarillo", "Blanco", "Blanca", "TPT", ("BBB", "VVVVV"), "teja"),
    "4616006": Look("Crema", "Blanco", "Verde", "PR", ("VV",), "teja"),
    "4616005": Look("Crema", "Granate", "Granate", "RP", ("BB",), "teja"),
    "4616004": Look("Blanco", "Blanco", "Madera", "TPT", ("VBV", "BBB", "VBV", "AAAAA"), "teja"),
    "4616003": Look("Amarillo", "Blanco", "Blanca", "TPT", ("VVV", "VVV", "VVV")),
    "4616002": Look("Blanco", "Blanco", "Blanca", "TPT", ("VV", "AAAAA"), "baranda", "", "Celeste", painted=2),
    "4616001": Look("Blanco", "Crema", "Verde", "RPR", ("VBV", "VVVV"), "teja"),
    "4516204": Look("Blanco", "Albero", "Madera", "RRPR", ("CCCC",)),
    "4516203": Look("Albero", "Ocre", "Madera", "TPT", ("BBB", "BBB", "BBB", "V.V"), "teja"),
    # Betis 46 a 43: foto de 2018 con los números de portal a la vista.
    "4517107": Look("Blanco", "Blanco", "Verde", "RP", ("BB", "BB"), "perinolas", "", "", "Azulejo"),
    "4517106": Look("Celeste", "Blanco", "Blanca", "G", ("M",), "baranda"),
    "4517105": Look("Granate", "Amarillo", "Negra", "G", ("B",), "baranda"),
    "4517104": Look("Crema", "Granate", "Madera", "RPR", ("RBR", "AAAAA"), "baranda"),
    "4418308": Look("Blanco", "Albero", "Verde", "TPT", ("BBB", "BBB")),
    "4418307": Look("Blanco", "Albero", "Verde", "PT", ("CC", "OO"), "teja"),
    "4418306": Look("Celeste", "Blanco", "Azul", "G", ("CC", "OO"), "remates"),
    "4418305": Look("Blanco", "Albero", "Madera", "RPR", ("BBB", "B.."), "perinolas"),
    "4418304": Look("Blanco", "Ladrillo", "Blanca", "TTPT", ("CCCC", "CCCC"), "baranda", "Ladrillo"),
    "4418303": Look("Blanco", "Ladrillo", "Verde", "PT", ("BB", "OO"), "baranda", "Ladrillo", "Ladrillo"),
    "4418302": Look("Crema", "Ladrillo", "Madera", "TTPTT", ("BBBBB", "BBBBB"), "baranda", "Ladrillo"),
    "4418301": Look("Granate", "Blanco", "Negra", "RPRR", ("OOOO", "OOOO")),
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
    "4320001": Look("Ocre", "Blanco", "Verde", "TTPTTPT", ("BVBVBVB", "BVBVBVB", "BVBVBVB", "AAAAAAA"), "teja"),
    "4418309": Look("Crema", "Albero", "Blanca", "RPR", ("RBR", "AAAB"), "teja", "Albero"),
    "4418310": Look("Crema", "Crema", "Blanca", "TTPTG", ("BBBBB", "BBBBB")),
    # Altozano, frente este y frente sur.
    "4320033": Look("Blanco", "Albero", "Negra", "PP", ("BB", "BB", "BB"), "remates"),
    "4320026": Look("Blanco", "Albero", "Verde", "GP", ("BBB", "O.."), "baranda", "", "Granate"),
    "4320025": Look("Ladrillo", "Crema", "Madera", "PTTGP", ("AVVVA", "NOOON", "MAAAM"), "perinolas"),
    "4320024": Look("Crema", "Blanco", "Verde", "TPT", ("BBB", "BBB", "VVV")),
    "4219045": Look("Crema", "Albero", "Verde", "RPR", ("BBB", "BBB"), "teja", "Albero"),
    "4219003": Look("Tostado", "Blanco", "Madera", "TP", ("OO", "AA"), "remates", "", "", "Azulejo"),
    "4219002": Look("Crema", "Ladrillo", "Madera", "TT", ("AA", "VV"), "remates", "", "Gris"),
    "4219039": Look("Blanco", "Albero", "Negra", "TPT", ("BBB", "BBB"), "perinolas"),
    # Altozano, esquina con San Jacinto y San Jorge, y frente norte.
    "4120013": Look("Blanco", "Ladrillo", "Negra", "TTPTT", ("LLLLL", "FLLF", "BBB"), "perinolas", "Ladrillo", "", "Azulejo"),
    "4120012": Look("Amarillo", "Granate", "Verde", "TPTT", ("RAAR", "NBBN", "BBBB"), "baranda"),
    "4221016": Look("Ladrillo", "Ladrillo", "Negra", "TPTT", ("LLLL", "LLLL"), "perinolas", "", "Blanco", "Azulejo", 3),
    "4221015": Look("Crema", "Ladrillo", "Verde", "TPGT", ("BBBB", "BLLB", "BBBB")),
    "4221014": Look("Ladrillo", "Crema", "Verde", "T", ("A",), "teja"),
    # Paseo de Colón, de Reyes Católicos a la plaza de toros.
    "4423806": Look("Crema", "Albero", "Negra", "TTPTTTT", ("VVVVVVV", "BBBBBBB", "BBBBBBB"), "pretil", "Albero", "Gris"),
    # En la foto se ven los cuatro primeros vanos desde la esquina; los otros cuatro repiten ese reparto.
    "4423203": Look("Blanco", "Blanco", "Negra", "TTTTPTTT", ("VVVVVVVV", "BBBVBBBV", "BBBVBBBV", "BBBVBBBV", "VVVVVVVV", "VVVVVVVV"), "teja"),
    "4422703": Look("Crema", "Albero", "Verde", "TTPTT", ("BBBBB", "BBBBB", "BBBBB"), "pretil", "Albero"),
    "4422704": Look("Crema", "Blanco", "Blanca", "TTPTT", ("FFFFF", "FFFFF", "FFFFF"), "baranda"),
    "4422705": Look("Crema", "Ocre", "Madera", "TTPT", ("FFFF", "FFFF"), "perinolas", "", "Ladrillo", "Azulejo"),
    "4422706": Look("Crema", "Ocre", "Madera", "TT", ("FF", "FF", "FF"), "perinolas", "", "Ladrillo", "Azulejo"),
    "4621021": Look("Blanco", "Albero", "Madera", "RTTRSPSRTRRR", ("VVVBCCCCBVVV", "VVVVVVVVVVVV"), "teja"),
    # Casa de la Maestranza y lados de la plaza de toros; su cuerpo central lo modela Blender.
    "4621015": Look("Blanco", "Gris", "Madera", "RRRRRPRRRRR", ("FFFFFFFFFFF",), "balaustrada"),
    "4621014": Look("Blanco", "Albero", "Granate", "R.......GGR", ("V.......VQQ", "V.......V..", "..........."), "teja"),
    "4620801": Look("Crema", "Blanco", "Blanca", "TTTTTPTTTTTT", ("BVVVVVVVVVVB",), "remates"),
    # Paseo de Colón, de Santander a San Telmo.
    "4818808": Look("Crema", "Blanco", "Negra", "TTPT", ("OCCO", "VBBV"), "baranda", "Albero", "Gris"),
    "4818807": Look("Crema", "Blanco", "Negra", "TPTTT", ("OOOOO", "VBVBV"), "baranda", "Albero", "Gris"),
    "4918014": Look("Blanco", "Blanco", "Blanca", ".R..R..G..R..R..P..R..R..", ("QQQQQQQQQQQQQQQQQQQQQQQQQQQQQQ", "VVVVVVVVVVVVVVVVVVVVVVVVV", "VVVVVVVVVVVVVVVVVVVVVVVVV", "QQQQQQQQQQQQQQQQQQQQQQQQQQQQQQ"), "teja", "", "Ladrillo"),
    "4916201": Look("Blanco", "Albero", "Madera", "TTPTTT", ("BBBBBBB", "BBBBBBB", "BBBBBBB", "AAAAAAA")),
    "4916205": Look("Blanco", "Albero", "Madera", "TTTPTTT", ("BBBBBBBB", "BBBBBBBB", "BBBBBBBB", "AAAAAAAA")),
    "4916204": Look("Blanco", "Albero", "Madera", "TTTPTTT", ("BBBBBBBB", "BBBBBBBB", "BBBBBBBB", "AAAAAAAA")),
    # Torres de la plaza de Cuba: terrazas corridas y paños de ventanas.
    "4615401": Look("Blanco", "Blanco", "Blanca", "TTTPTTT", ("ZZZVVZZZZ",)),
    "4615402": Look("Blanco", "Blanco", "Blanca", "TTTTPTTTT", ("ZZZZVVZZZZ",)),
    "4615403": Look("Blanco", "Blanco", "Blanca", "TTTTPTTTT", ("ZZZZVVZZZZ",)),
    "4614101": Look("Blanco", "Blanco", "Blanca", "TTTTPTTTT", ("ZZZZVVZZZZ",)),
    "4613201": Look("Crema", "Blanco", "Blanca", "TTTTPTTTT", ("VZZZZZZZV",)),
    "4714001": Look("Gris", "Blanco", "Negra", "TTTTPTTTT", ("ZZZZZVZZZZ",)),
}
# Fincas vistas desde el aire: los árboles o los tejados tapan su planta baja, que es estimada.
HIDDEN_GROUND = frozenset({*(f"46160{k:02}" for k in range(2, 12)), "4516203"})
GROUND_PIECES = {"Portal", "Reja", "Garaje"}
# Pinturas habituales en las fotos generales de la calle, con su frecuencia aproximada.
PAINTS = (("Blanco", "Albero"), ("Blanco", "Albero"), ("Blanco", "Albero"), ("Blanco", "Granate"), ("Blanco", "Gris"), ("Albero", "Blanco"), ("Crema", "Blanco"), ("Celeste", "Blanco"), ("Amarillo", "Blanco"), ("Rosa", "Blanco"))
# Bloques de pisos de los años sesenta y setenta: ladrillo visto o pintura clara y ventanas seguidas.
BLOCK_PAINTS = (("Ladrillo", "Blanco"), ("Ladrillo", "Crema"), ("Blanco", "Gris"), ("Crema", "Blanco"), ("Blanco", "Crema"))
BLOCK_ROWS = (("V", "Z", "Z"), ("B", "V"), ("Z", "Z", "V"), ("V", "V", "B"))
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
