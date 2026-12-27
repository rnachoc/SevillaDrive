# Fuentes de datos

Zona: E 233650–235300, N 4140890–4142390 (EPSG:25830). Descargado el 26-12-2026 con `python -m sevilla_geo.download`.
Los originales están en `data/raw/`, fuera de Git. `data/raw/manifest.json` guarda la URL exacta y el SHA-256 de cada archivo.

| Archivo | Producto | Fecha del dato | EPSG | Origen | Licencia |
|---|---|---|---|---|---|
| `osm.json` | OpenStreetMap: calles, agua y puentes | 26-12-2026 | 4326 | [Overpass API](https://overpass-api.de/api/interpreter) | ODbL |
| `osm_verde.json` | OpenStreetMap: parques, jardines, césped y riberas | 27-12-2026 | 4326 | [Overpass API](https://overpass-api.de/api/interpreter) | ODbL |
| `catastro_bu_41900.zip` | Catastro INSPIRE, edificios de Sevilla | 21-08-2026 | 25830 | [Descarga ATOM](https://www.catastro.hacienda.gob.es/INSPIRE/Buildings/41/41900-SEVILLA/A.ES.SDGC.BU.41900.zip) | Uso permitido solo si se transforman; prohibido redistribuir los originales |
| `mdt05.asc` | MDT de 5 m, PNOA-LiDAR | No indicada por el servicio | 25830 | [WCS del IGN](https://servicios.idee.es/wcs-inspire/mdt) | CC BY 4.0 scne.es |
| `pnoa_*.jpg` | Ortofoto verdadera PNOA de máxima actualidad, a 25 cm | Junio de 2025 | 25830 | [WMS del IGN](https://www.ign.es/wms-inspire/pnoa-ma) | CC BY 4.0 scne.es |
| `mdsn_e025.tif`, `mdsn_v025.tif` | MDS normalizado de edificios y de vegetación, 2,5 m, metros enteros (LiDAR PNOA, 1.ª cobertura) | No indicada por el servicio | 25830 | [WCS del IGN](https://wcs-mds.idee.es/mds) | CC BY 4.0 scne.es |
| `municipal_*.zip` | Cartografía municipal 1:1.000, hojas T01-07, T01-08, T06-01 y T11-01 (Gerencia de Urbanismo de Sevilla) | Ficheros del 25-08-2026 | 25830 | [Visor de descargas del GeoPortal](https://www.urbanismosevilla.org/areas/sostenibilidad-innovacion/ide/geoportal-2) | **El visor no publica condiciones de uso.** Los originales no se redistribuyen |
| `arboles_*.json`, `palmeras.json` | Inventario municipal de árboles y de palmeras: posición, especie, altura y perímetro (Servicio de Parques y Jardines, IDE.Sevilla, Ayuntamiento de Sevilla) | Actualizado en 2025; servicio modificado el 07-10-2025 | 25830 | [Datos abiertos IDE.Sevilla](https://cda-idesevilla.opendata.arcgis.com/) | [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/deed.es): **no permite uso comercial** |

La 3.ª cobertura LiDAR del CNIG, más densa, está detrás de un CAPTCHA y no se ha descargado.

## Uso

| Resultado | Fuentes |
|---|---|
| `data/out/ground.svq`, `data/out/circuit.json` | OSM, MDT y cartografía municipal (bordillos, marcas viales, Betis y Puente de Triana) |
| `data/out/urban.json` | Cartografía municipal, OSM, inventario de árboles y MDT |
| `data/out/street.json`, `data/out/bridge.json` | Cartografía municipal |
| `data/out/trees.json` | Inventario municipal de árboles, cartografía municipal y MDT |
| `data/out/buildings.svq`, `data/out/facades.json` | Catastro, MDT, MDS normalizado y cotas municipales de la calle |

OSM y Catastro no se combinan en ningún archivo. La ortofoto solo se usa para comprobar posiciones.

## Documentos y fotografías consultados

Solo se han mirado para describir formas y colores: ninguna imagen se copia en texturas ni en el repositorio. Las medidas y su confianza están en `docs/BETIS.md`.

- J. Guichot, [«Reseña histórico-descriptiva del puente de hierro de Sevilla»](https://archive.org/details/HHAZ64310), 1852, dominio público: medidas del Puente de Triana.
- Fachadas, en Wikimedia Commons: «Triana embankment Seville Spain» (Jebulon, CC0), «2022 in Seville (bbb)» (Thomas Dahlstrøm Nielsen, CC BY-SA 4.0), «Vista del barrio de Triana de Sevilla» (Frobles, CC BY-SA 3.0) y «Triana 41 F» (José Sáez, CC BY-SA 3.0).
- Puente, capilla y Faro: «2022 in Seville (ddd)» y «(sss)» (Thomas Dahlstrøm Nielsen, CC BY-SA 4.0), «Puente de Triana anochecer» y «Castillo de San Jorge y Puente de Triana» (Gzzz, CC BY-SA 3.0), «Puente de Triana de Sevilla» (MartaBernadets, CC BY-SA 3.0 es), «Puente de Triana (Sevilla)» (ivan m v, CC BY-SA 2.0), «Sevilla triana bridge underside night» (Kmtextor, CC BY-SA 4.0) y «Seville, Sevilla, Spain - panoramio» 44, 45, 47, 48 y 53 (alfonsocg1983, CC BY 3.0).
- Altozano: «Altozano Triana Sevilla 1» (Gzzz, CC BY-SA 4.0), «Altozano Triana Sevilla 2» (Gzzz, CC BY-SA 3.0) e «Immeuble 1 Calle San Jorge» (Chabe01, CC BY-SA 4.0).
- Torre del Oro: «Sevilla (Spanien); Torre del Oro a» (Colling-architektur, CC BY-SA 3.0), «La Torre del Oro. Sevilla» (Roberto Chamoso G, CC BY-SA 3.0 ES) y «Cumbre Torre del Oro» (Gzzz, CC BY-SA 4.0).
- Google Maps y Google Earth: no se han usado.
