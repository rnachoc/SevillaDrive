# Fuentes de datos

Zona: E 233650–235300, N 4140890–4142390 (EPSG:25830). Descargado el 26-12-2026 con `python -m sevilla_geo.download`.
Los originales están en `data/raw/`, fuera de Git. `data/raw/manifest.json` guarda la URL exacta y el SHA-256 de cada archivo.

| Archivo | Producto | Fecha del dato | EPSG | Origen | Licencia |
|---|---|---|---|---|---|
| `osm.json` | OpenStreetMap: calles, agua y puentes | 26-12-2026 | 4326 | [Overpass API](https://overpass-api.de/api/interpreter) | ODbL |
| `catastro_bu_41900.zip` | Catastro INSPIRE, edificios de Sevilla | 21-08-2026 | 25830 | [Descarga ATOM](https://www.catastro.hacienda.gob.es/INSPIRE/Buildings/41/41900-SEVILLA/A.ES.SDGC.BU.41900.zip) | Uso permitido solo si se transforman; prohibido redistribuir los originales |
| `mdt05.asc` | MDT de 5 m, PNOA-LiDAR | No indicada por el servicio | 25830 | [WCS del IGN](https://servicios.idee.es/wcs-inspire/mdt) | CC BY 4.0 scne.es |
| `pnoa_*.jpg` | Ortofoto verdadera PNOA de máxima actualidad, a 25 cm | Junio de 2025 | 25830 | [WMS del IGN](https://www.ign.es/wms-inspire/pnoa-ma) | CC BY 4.0 scne.es |

## Uso

| Resultado | Fuentes |
|---|---|
| `data/out/ground.svq`, `data/out/circuit.json` | OSM y MDT |
| `data/out/buildings.svq` | Catastro y MDT |

OSM y Catastro no se combinan en ningún archivo. La ortofoto solo se usa para comprobar posiciones.
