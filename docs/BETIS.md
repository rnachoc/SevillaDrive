# Calle Betis y Puente de Triana: medidas y confianza

Coordenadas en EPSG:25830; el origen local es E 234500, N 4141600. Las fuentes y licencias están en `Tools/geo/FUENTES.md`.
Los márgenes marcados con ± son estimaciones a partir de la escala o la resolución de cada fuente.

## Medidas

| Elemento | Valor | Fuente | Margen |
|---|---|---|---|
| Eje, calzada, aceras y bordillos de Betis | Tablas de `Tools/geo/sevilla_geo/betis.py` | Cartografía municipal 1:1.000 | ±0,2 m |
| Cota de la calle | 7,16 a 7,95 m | Cotas municipales de bordillo | ±0,1 m |
| Cota del muelle | 2,54 m | Cartografía municipal | ±0,1 m |
| Lámina de agua | 1,03 m | MDT del IGN | ±0,3 m |
| Alturas de edificios | Mediana LiDAR de cada volumen | MDS normalizado, 2,5 m | ±1 m |
| Alturas sin LiDAR fiable | 3,24 + 2,66 × plantas | Recta ajustada con 651 volúmenes | ±1,8 m |
| Plantas y huellas | Las del Catastro | Catastro INSPIRE | Huella ±0,3 m |
| Luz de los vanos del puente | 43,33 m, flecha de 5 m | Guichot, 1852 | Documentada |
| Ejes de las pilas | A 46,6 m uno de otro | Cartografía municipal: coincide con 43,33 m de luz | ±0,2 m |
| Pilas | 6 m en la base, 4 m en el arranque, 3 m arriba y 15 m de ancho | Guichot, 1852 | Documentada |
| Ancho del tablero | 17,0 m, con 6,8 m de calzada | Cartografía municipal | ±0,2 m |
| Altura del tablero | 12,45 a 12,55 m sobre el nivel del mar | Cotas municipales | ±0,1 m |
| Arco del estribo de Sevilla | 11 m de luz | Guichot, 1852 | Documentada |
| Capilla del Carmen y Faro de Triana | Planta municipal; alturas proporcionadas sobre fotos | Cartografía municipal y fotos | Planta ±0,2 m, altura ±0,5 m |
| Torre del Oro: diámetro y altura | 15,20 m y 36,75 m | Fichas publicadas; la planta del Catastro coincide con el diámetro | Documentada |
| Torre del Oro: cuerpos, huecos y almenas | Tabla de `Tools/blender/street/tower.py` | Proporciones sobre fotos | ±0,5 m |
| Bordillos del resto del circuito | Líneas de la capa 160101 a menos de 4 m del borde calculado con OSM | Cartografía municipal 1:1.000 | ±0,2 m; donde no hay línea, el ancho estimado de OSM |
| Bandas de aparcamiento de Betis | 2,0 m a cada lado, con el pavimento de la acera y sin pintura | Ortofoto PNOA de 2025: no se ven líneas | Ancho estimado |
| Resalto del bordillo | 0,12 m | Estimación | ±0,05 m |

## Confianza de las fachadas

| Tramo | Confianza | Motivo |
|---|---|---|
| Las 85 parcelas de `SEEN` en `looks.py`: Betis, Altozano, Plaza de Cuba, Paseo de Colón y la esquina de Reyes Católicos | Media: color, número de vanos, plantas, remate y balcones se han anotado de las fotos | Las fotos son de años distintos y alguna fachada se ha repintado; el dibujo de cada pieza es de un juego común |
| De ellas, Betis sur: del nº 56 a Plaza de Cuba | Baja a media: color, vanos altos, plantas y remate salen de una foto aérea de 2005 a 1024 px. En once de las trece la planta baja no se ve y es estimada | Han podido repintarse o reformarse desde 2005 |
| Resto de fachadas a los lados del circuito | Baja: huella, plantas y altura reales; reparto y color estimados | No hay foto libre que las enseñe |
| Resto de la ciudad | Ventanas y colores inventados sobre volúmenes reales | Fuera del tramo |

Los comercios, rótulos y toldos son inventados en todos los casos. El reparto por tramos, contado pieza a pieza, está en [FIDELIDAD.md](FIDELIDAD.md) y las fotos en [REFERENCIAS.md](REFERENCIAS.md).

## Elementos

- **Colocados según la cartografía municipal:** árboles, palmeras, farolas de la calle, bolardos y las ocho farolas del puente.
- **Colocados según la cartografía municipal en todo el circuito:** farolas, semáforos, señales, papeleras, bancos, buzones, norays, barandillas, tapas y sumideros.
- **Con modelo sacado de fotos:** farolas de Betis, Altozano, Paseo de Colón y avenida, semáforos de báculo, quioscos, bolardos, barandilla del Altozano y mástiles del muelle, solo en los tramos donde las fotos los enseñan.
- **Estimados:** el modelo de farola en el resto, el soporte publicitario, el tipo de cada señal, veladores y sombrillas, macetas, faroles de pared, y la especie de los árboles que no están en el inventario municipal.

## Discrepancias encontradas

- El MDT hunde la calle hasta 0,9 m junto al muro del río y el tablero del puente 0,6–0,7 m. Se usan las cotas municipales.
- Guichot cuenta 11 aros por cuchillo; en las fotos se ven 12. Se modelan 12.
- El aro mayor figura con 5,80 m, imposible con esa flecha; se lee como 3,80 m.
- El Catastro da al Faro de Triana tres volúmenes simples (parcela 4220103). Se quitan y los sustituye el modelo, con la planta de la cartografía municipal.

## Errores corregidos

- El ajuste de cota de Betis no tenía límite hacia el río y rebajaba la orilla de Sevilla: un escalón de 3 m a la salida del puente y otro de 0,5 m en Paseo de Colón. Ahora termina en medio del agua.
- El faldón de la acera tapaba los arcos del puente.
- Nanite borraba las hojas de lejos. Los árboles usan ahora vóxeles de Nanite (`r.Nanite.Foliage`).
- Nanite simplificaba las tiras finas de los bordillos y dejaba huecos. El suelo ya no usa Nanite.
- El ajuste al bordillo municipal dejaba picos en algunas esquinas. Ahora se limpian y se redondean con 1,6 m de radio; ese radio es una estimación.
- Un pretil cruzaba la calzada a la entrada del puente de San Telmo cuando los vértices de calle y puente no coincidían.

## Pendiente

- La subida de Betis al Altozano alcanza un 10 % de pendiente en unos 8 m: es el empalme entre el MDT y las cotas municipales, no una medida.

- Dibujo real de las fachadas sin foto libre: la lista, tramo a tramo, está en [FIDELIDAD.md](FIDELIDAD.md).
- Fachadas del sur de Betis, si aparece documentación libre con más detalle.
- Condiciones de uso de la cartografía municipal: preguntarlas a la Gerencia de Urbanismo antes de publicar datos derivados.
