# Fidelidad del circuito

Generado con `python -m sevilla_geo.fidelity` a partir de lo que está colocado en el mapa, a menos de 48 m de la ruta. No se edita a mano.

- **A, documentado:** una foto con licencia libre o un documento enseña el elemento; las referencias están en `docs/REFERENCIAS.md`.
- **B, medido:** sitio o dimensiones de datos geográficos (cartografía municipal, Catastro, LiDAR, inventario de árboles, OpenStreetMap); el aspecto es parecido, no comprobado.
- **C, estimado:** reparto, aspecto o especie supuestos. Los comercios, rótulos y toldos son inventados a propósito y siempre cuentan como C.

A no significa medido al centímetro: color, vanos y adornos se han anotado a ojo sobre las fotos.

## Resumen por tramo

«Media por grupos» da el mismo peso a edificios, ventanas, farolas y demás; «Por elemento» cuenta cada pieza una vez.

| Tramo | Metros | A media | B media | C media | A elemento | B elemento | C elemento | Elementos |
|---|---|---|---|---|---|---|---|---|
| Plaza de Cuba | 0–100 | 23 % | 45 % | 32 % | 78 % | 8 % | 14 % | 2255 |
| Calle Betis | 100–765 | 25 % | 40 % | 36 % | 31 % | 16 % | 54 % | 5016 |
| Altozano | 765–930 | 43 % | 32 % | 25 % | 60 % | 6 % | 34 % | 1258 |
| Puente de Triana | 930–1130 | 15 % | 55 % | 30 % | 34 % | 48 % | 17 % | 201 |
| Reyes Católicos | 1130–1280 | 17 % | 53 % | 30 % | 23 % | 37 % | 39 % | 704 |
| Paseo de Colón | 1280–2045 | 25 % | 49 % | 26 % | 46 % | 20 % | 34 % | 3841 |
| Puente de San Telmo | 2045–2285 | 0 % | 96 % | 4 % | 0 % | 92 % | 8 % | 108 |
| **Todo** | 0–2285 | 29 % | 45 % | 26 % | 45 % | 17 % | 38 % | 13383 |

## Resumen por grupo

| Grupo | A | B | C | Elementos |
|---|---|---|---|---|
| Edificios | 38 % | 53 % | 8 % | 167 |
| Ventanas | 50 % | 0 % | 50 % | 3223 |
| Puertas | 55 % | 0 % | 45 % | 130 |
| Balcones | 73 % | 0 % | 27 % | 2686 |
| Ornamento | 55 % | 0 % | 45 % | 3071 |
| Comercios | 0 % | 0 % | 100 % | 353 |
| Rótulos | 0 % | 0 % | 100 % | 365 |
| Toldos | 0 % | 0 % | 100 % | 370 |
| Árboles | 0 % | 77 % | 23 % | 854 |
| Farolas | 76 % | 24 % | 0 % | 292 |
| Semáforos | 76 % | 24 % | 0 % | 49 |
| Señales | 0 % | 100 % | 0 % | 93 |
| Bolardos | 63 % | 37 % | 0 % | 512 |
| Barandillas | 4 % | 96 % | 0 % | 1091 |
| Bancos y papeleras | 0 % | 100 % | 0 % | 72 |
| Quioscos, paradas y publicidad | 8 % | 92 % | 0 % | 25 |
| Mástiles | – | – | – | 0 |
| Estatuas | 0 % | 100 % | 0 % | 9 |
| Contenedores | 0 % | 100 % | 0 % | 2 |
| Bicicletas | 0 % | 100 % | 0 % | 9 |
| Puente | 80 % | 0 % | 20 % | 10 |

## Inventario por segmento

Cada casilla lleva A/B/C.

| Segmento | Edificios | Ventanas | Puertas | Balcones | Ornamento | Comercios | Rótulos | Toldos | Árboles | Farolas | Semáforos | Señales | Bolardos | Barandillas | Bancos y papeleras | Quioscos, paradas y publicidad | Mástiles | Estatuas | Contenedores | Bicicletas | Puente |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Plaza de Cuba 0–100 | 3/2/1 | 569/0/18 | 5/0/2 | 1166/0/24 | 0/0/26 | 0/0/20 | 0/0/21 | 0/0/179 | 0/56/25 | 5/14/0 | 0/4/0 | 0/2/0 | 0/37/0 | 0/75/0 | 0/1/0 | – | – | – | – | – | – |
| Calle Betis 100–195 | 0/11/0 | 32/0/232 | 0/0/11 | 0/0/140 | 0/0/285 | 0/0/43 | 0/0/45 | 0/0/29 | 0/23/15 | 8/0/0 | – | – | 2/0/0 | 0/47/0 | – | – | – | – | – | – | – |
| Calle Betis 195–290 | 0/11/1 | 0/0/185 | 0/0/8 | 0/0/72 | 0/0/220 | 0/0/26 | 0/0/27 | 0/0/14 | 0/40/14 | 8/0/0 | – | – | – | 0/122/0 | 0/1/0 | – | – | – | – | – | – |
| Calle Betis 290–385 | 0/6/1 | 0/0/190 | 0/0/7 | 0/0/167 | 0/0/277 | 0/0/27 | 0/0/28 | 0/0/17 | 0/32/25 | 17/0/0 | – | – | 21/3/0 | 0/139/0 | – | – | – | – | 0/1/0 | – | – |
| Calle Betis 385–480 | 6/4/0 | 45/0/21 | 8/0/3 | 62/0/35 | 95/0/0 | 0/0/13 | 0/0/13 | 0/0/4 | 0/18/10 | 7/0/0 | – | – | 17/0/0 | 0/79/0 | – | – | – | – | – | 0/1/0 | – |
| Calle Betis 480–575 | 8/4/1 | 69/0/64 | 9/0/0 | 115/0/3 | 77/0/42 | 0/0/23 | 0/0/24 | 0/0/9 | 0/15/0 | 6/0/0 | – | 0/1/0 | 81/1/0 | 0/58/0 | – | – | – | – | – | – | – |
| Calle Betis 575–670 | 11/9/0 | 60/0/62 | 9/0/0 | 102/0/4 | 100/0/37 | 0/0/20 | 0/0/20 | 0/0/14 | – | 7/0/0 | – | 0/1/0 | 103/4/0 | 0/77/0 | – | – | – | – | – | – | – |
| Calle Betis 670–765 | 7/9/0 | 91/0/66 | 8/0/0 | 85/0/5 | 217/0/46 | 0/0/17 | 0/0/17 | 0/0/10 | 0/24/1 | 5/0/0 | – | – | 40/0/0 | 0/47/0 | – | – | – | – | – | – | – |
| Altozano 765–848 | 8/3/1 | 88/0/68 | 10/0/2 | 41/0/4 | 176/0/53 | 0/0/11 | 0/0/11 | 0/0/3 | 0/8/1 | 8/0/0 | – | 0/6/0 | 22/1/0 | 14/5/0 | 0/1/0 | – | – | 0/1/0 | – | – | – |
| Altozano 848–930 | 6/5/1 | 29/0/97 | 4/0/6 | 118/0/57 | 189/0/39 | 0/0/29 | 0/0/30 | 0/0/19 | 0/23/1 | 3/0/0 | 7/0/0 | 0/9/0 | 4/0/0 | 26/0/0 | 0/5/0 | 2/1/0 | – | 0/1/0 | – | 0/1/0 | – |
| Puente de Triana 930–1030 | 0/1/0 | 10/0/0 | – | – | 51/0/0 | 0/0/3 | 0/0/3 | 0/0/2 | 0/7/0 | 0/3/0 | – | 0/1/0 | 0/3/0 | 0/13/0 | 0/5/0 | – | – | – | – | 0/1/0 | 8/0/2 |
| Puente de Triana 1030–1130 | 0/1/0 | 0/0/3 | 0/0/1 | – | 0/0/12 | – | – | – | 0/28/9 | 0/5/0 | – | 0/1/0 | 0/1/0 | 0/22/0 | 0/4/0 | 0/1/0 | – | – | – | – | – |
| Reyes Católicos 1130–1205 | 1/1/2 | 12/0/10 | 1/0/2 | 24/0/13 | 0/0/16 | 0/0/22 | 0/0/23 | 0/0/10 | 0/25/7 | 2/12/0 | 2/5/0 | 0/14/0 | 0/5/0 | 0/35/0 | 0/3/0 | 0/5/0 | – | – | – | – | – |
| Reyes Católicos 1205–1280 | 2/1/0 | 27/0/74 | 2/0/2 | 37/0/0 | 52/0/18 | 0/0/18 | 0/0/19 | 0/0/7 | 0/46/34 | 2/12/0 | – | 0/2/0 | 0/35/0 | 0/50/0 | 0/9/0 | 0/1/0 | – | 0/1/0 | – | 0/1/0 | – |
| Paseo de Colón 1280–1376 | 2/4/0 | 11/0/141 | 1/0/4 | 40/0/43 | 149/0/97 | 0/0/20 | 0/0/21 | 0/0/17 | 0/31/12 | 14/2/0 | 6/0/0 | 0/3/0 | 0/40/0 | – | 0/1/0 | 0/1/0 | – | – | – | – | – |
| Paseo de Colón 1376–1471 | 2/1/2 | 98/0/4 | 4/0/0 | 32/0/0 | 266/0/17 | 0/0/2 | 0/0/2 | – | 0/35/0 | 16/0/0 | 1/0/0 | 0/2/0 | – | 0/18/0 | 0/2/0 | – | – | 0/3/0 | – | – | – |
| Paseo de Colón 1471–1567 | 1/0/0 | 129/0/0 | 3/0/0 | 24/0/0 | 108/0/0 | 0/0/10 | 0/0/10 | 0/0/7 | 0/22/5 | 23/1/0 | 4/0/0 | 0/11/0 | 0/16/0 | 0/31/0 | 0/8/0 | 0/2/0 | – | 0/2/0 | – | 0/2/0 | – |
| Paseo de Colón 1567–1662 | 1/8/2 | 28/0/168 | 0/0/5 | 5/0/103 | 12/0/107 | 0/0/16 | 0/0/17 | 0/0/10 | 0/27/1 | 22/0/0 | 1/0/0 | 0/3/0 | 0/7/0 | 0/50/0 | 0/11/0 | 0/1/0 | – | – | – | – | – |
| Paseo de Colón 1662–1758 | 0/2/1 | 0/0/61 | 0/0/4 | 0/0/34 | 0/0/40 | 0/0/2 | 0/0/2 | 0/0/1 | 0/38/1 | 18/0/0 | – | 0/1/0 | 6/0/0 | 0/51/0 | 0/3/0 | 0/1/0 | – | 0/1/0 | – | 0/1/0 | – |
| Paseo de Colón 1758–1854 | 3/4/0 | 70/0/29 | 2/0/2 | 25/0/10 | 77/0/49 | 0/0/10 | 0/0/10 | 0/0/6 | 0/37/6 | 31/4/0 | 7/0/0 | 0/12/0 | 5/0/0 | 0/7/0 | 0/3/0 | – | – | – | 0/1/0 | – | – |
| Paseo de Colón 1854–1949 | 0/0/1 | 153/0/2 | 2/0/0 | 7/0/0 | 109/0/12 | 0/0/2 | 0/0/2 | 0/0/2 | 0/57/14 | 15/2/0 | 6/0/0 | 0/13/0 | 13/0/0 | 0/25/0 | 0/12/0 | 0/2/0 | – | – | – | – | – |
| Paseo de Colón 1949–2045 | 3/2/0 | 84/0/123 | 3/0/0 | 89/0/0 | – | 0/0/19 | 0/0/20 | 0/0/10 | 0/46/4 | 5/6/0 | 3/0/0 | 0/8/0 | 9/27/0 | 0/49/0 | 0/2/0 | 0/8/0 | – | – | – | 0/1/0 | – |
| Puente de San Telmo 2045–2165 | – | – | – | – | – | – | – | – | 0/14/0 | 0/4/0 | 0/1/0 | 0/2/0 | 0/9/0 | 0/31/0 | – | – | – | – | – | – | – |
| Puente de San Telmo 2165–2285 | – | – | – | – | – | – | – | – | 0/8/9 | 0/5/0 | 0/2/0 | 0/1/0 | – | 0/20/0 | 0/1/0 | – | – | – | – | 0/1/0 | – |

## Fachadas sin foto

Fincas a la vista desde la ruta con huella, plantas y altura reales, pero con reparto y color estimados. Se dan por su punto kilométrico en metros.

- **Plaza de Cuba** (2): m 29, m 80.
- **Calle Betis** (29): m 100, m 115, m 127, m 136, m 149, m 157, m 169, m 169, m 173, m 177, m 179, m 191, m 202, m 212, m 229, m 241, m 248, m 255, m 273, m 294, m 335, m 348, m 353, m 359, m 363, m 374, m 380, m 392, m 401.
- **Altozano** (7): m 827, m 827, m 835, m 860, m 863, m 866, m 923.
- **Puente de Triana** (2): m 940, m 1125.
- **Reyes Católicos** (5): m 1163, m 1170, m 1195, m 1231, m 1262.
- **Paseo de Colón** (17): m 1331, m 1344, m 1346, m 1364, m 1383, m 1577, m 1607, m 1618, m 1634, m 1644, m 1661, m 1666, m 1677, m 1700, m 1831, m 1833, m 1892.
- **Puente de San Telmo**: ninguna.
