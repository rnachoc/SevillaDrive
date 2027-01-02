# Fuentes de datos

Zona: E 233650–235300, N 4140890–4142390 (EPSG:25830). Descargado el 26-12-2026 con `python -m sevilla_geo.download`.
Los originales están en `data/raw/`, fuera de Git. `data/raw/manifest.json` guarda la URL exacta y el SHA-256 de cada archivo.

| Archivo | Producto | Fecha del dato | EPSG | Origen | Licencia |
|---|---|---|---|---|---|
| `osm.json` | OpenStreetMap: calles, agua y puentes | 26-12-2026 | 4326 | [Overpass API](https://overpass-api.de/api/interpreter) | ODbL |
| `osm_verde.json` | OpenStreetMap: parques, jardines, césped y riberas | 27-12-2026 | 4326 | [Overpass API](https://overpass-api.de/api/interpreter) | ODbL |
| `osm_mobiliario.json` | OpenStreetMap: contenedores, paradas de autobús, bicicletas públicas y quioscos | 27-12-2026 | 4326 | [Overpass API](https://overpass-api.de/api/interpreter) | ODbL |
| `osm_estatuas.json` | OpenStreetMap: posición de las estatuas | 28-12-2026 | 4326 | [Overpass API](https://overpass-api.de/api/interpreter) | ODbL |
| `catastro_bu_41900.zip` | Catastro INSPIRE, edificios de Sevilla | 21-08-2026 | 25830 | [Descarga ATOM](https://www.catastro.hacienda.gob.es/INSPIRE/Buildings/41/41900-SEVILLA/A.ES.SDGC.BU.41900.zip) | Uso permitido solo si se transforman; prohibido redistribuir los originales |
| `mdt05.asc` | MDT de 5 m, PNOA-LiDAR | No indicada por el servicio | 25830 | [WCS del IGN](https://servicios.idee.es/wcs-inspire/mdt) | CC BY 4.0 scne.es |
| `pnoa_*.jpg` | Ortofoto verdadera PNOA de máxima actualidad, a 25 cm | Junio de 2025 | 25830 | [WMS del IGN](https://www.ign.es/wms-inspire/pnoa-ma) | CC BY 4.0 scne.es |
| `mdsn_e025.tif`, `mdsn_v025.tif` | MDS normalizado de edificios y de vegetación, 2,5 m, metros enteros (LiDAR PNOA, 1.ª cobertura) | No indicada por el servicio | 25830 | [WCS del IGN](https://wcs-mds.idee.es/mds) | CC BY 4.0 scne.es |
| `municipal_*.zip` | Cartografía municipal 1:1.000, hojas T01-07, T01-08, T06-01 y T11-01 (Gerencia de Urbanismo de Sevilla) | Ficheros del 25-08-2026 | 25830 | [Visor de descargas del GeoPortal](https://www.urbanismosevilla.org/areas/sostenibilidad-innovacion/ide/geoportal-2) | **El visor no publica condiciones de uso.** Los originales no se redistribuyen |
| `arboles_*.json`, `palmeras.json` | Inventario municipal de árboles y de palmeras: posición, especie, altura y perímetro (Servicio de Parques y Jardines, IDE.Sevilla, Ayuntamiento de Sevilla) | Actualizado en 2025; servicio modificado el 07-10-2025 | 25830 | [Datos abiertos IDE.Sevilla](https://cda-idesevilla.opendata.arcgis.com/) | [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/deed.es): **no permite uso comercial** |

La 3.ª cobertura LiDAR del CNIG, más densa, está detrás de un CAPTCHA y no se ha descargado.

## Personajes (28-12-2026)

| Archivo | URL | SHA-256 |
|---|---|---|
| `add-on-mpfb-v2.0.18.zip` | https://extensions.blender.org/add-ons/mpfb/ | `c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad`, igual que la publicada |
| `makehuman_system_assets_cc0.zip` | https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip | `b542127a8e25547c7c29c19f2d1d2adb9a664c80396ecd694095dbc8028a0107` |
| `shirts01_cc0.zip` | https://files.makehumancommunity.org/asset_packs/shirts01/shirts01_cc0.zip | `a5a723b0e84a109bb190fcfeac7f1de4138d875da3e30fe5b3340eac9f38bcd3` |
| `pants01_cc0.zip` | https://files.makehumancommunity.org/asset_packs/pants01/pants01_cc0.zip | `e4e0ec60db34f279be291a83cfd7b342a7c5cf09bb7676682a5f39f4f6ac4ad9` |

Se instalan en `Art/mpfb/`, fuera de Git, con `Tools/blender/setup_people.ps1`.

## Uso

| Resultado | Fuentes |
|---|---|
| `data/out/ground.svq`, `data/out/circuit.json` | OSM, MDT y cartografía municipal (bordillos, marcas viales, Betis y Puente de Triana) |
| `data/out/urban.json` | Cartografía municipal, OSM, inventario de árboles y MDT |
| `data/out/street.json`, `data/out/bridge.json` | Cartografía municipal |
| `data/out/trees.json` | Inventario municipal de árboles, cartografía municipal, MDT y MDS normalizado de vegetación |
| `data/out/buildings.svq`, `data/out/facades.json` | Catastro, MDT, MDS normalizado y cotas municipales de la calle |

OSM y Catastro no se combinan en ningún archivo. La ortofoto solo se usa para comprobar posiciones.

## Documentos y fotografías consultados

Solo se han mirado para describir formas y colores: ninguna imagen se copia en texturas ni en el repositorio. Las medidas y su confianza están en `docs/BETIS.md`.

- J. Guichot, [«Reseña histórico-descriptiva del puente de hierro de Sevilla»](https://archive.org/details/HHAZ64310), 1852, dominio público: medidas del Puente de Triana.
- Fotografías de fachadas, puente, plazas, mobiliario y Torre del Oro, de Wikimedia Commons y Flickr: título, autor, licencia y qué documenta cada una, en [`docs/REFERENCIAS.md`](../../docs/REFERENCIAS.md).
- Mapillary: no se ha usado, porque pide una cuenta.
- Flickr: consultado el 28-12-2026 con su buscador y con Openverse, solo licencias CC BY y CC BY-SA. Cuatro fotos documentan Betis nº 30, 34, 35, 43 a 46, 56 y 58 a 68. Las series de Paseo de Colón, Altozano y Reyes Católicos no enseñan ninguna fachada pendiente.
- Panoramax y KartaView: consultados el 28-12-2026. Entre los dos hay siete fotos en la zona, y las seis de Panoramax no enseñan fachadas del circuito.
- Google Maps y Google Earth: no se han usado.
