# SevillaDrive

Juego de conducción en Unreal Engine 5.9 (C++) ambientado en Sevilla.
Arquitectura, fases y criterios de aceptación: `docs/ARQUITECTURA.md`.

## Estado

- Fase 1 (coche en pista vacía) aceptada por Nacho el 26-12-2026. Mediciones en `docs/mediciones/fase-1.md`. La pista y el coche se generan con `Tools/unreal/build_test_track.py`.
- Fase 2 (circuito sin texturas) aceptada por Nacho el 26-12-2026. Mediciones en `docs/mediciones/fase-2.md`. El mapa se regenera con `Tools/unreal/build_sevilla.ps1`, con el editor cerrado.
- Fase 3 (coche propio y tramo bonito) aceptada por Nacho el 28-12-2026, junto con la 3.1. El coche propio ya sustituye al de Epic: se genera y se importa con `Tools/unreal/import_car.ps1`, con el editor cerrado. Nacho pidió llevarlo a calidad fotorrealista en seis fases; aceptadas por Nacho el 27-12-2026. El tramo de calle Betis y Puente de Triana y la mejora visual de todo el circuito están montados, medidos y empaquetados; medidas, fuentes y confianza en `docs/BETIS.md`, y defectos conocidos en `docs/AUDITORIA-VISUAL.md`. Mediciones en `docs/mediciones/fase-3.md`.
- Fase 4 (circuito completo al atardecer) aceptada por Nacho el 28-12-2026, con el rendimiento sin cerrar. Corregidas las diferencias de `docs/COMPARATIVAS.md` que dependían de los datos y documentadas con foto 17 fachadas de Betis sur. Mediciones en `docs/mediciones/fase-4.md`.
- Las estatuas son figuras genéricas en la posición de OSM (`Tools/blender/street/statues.py`): no copiar las esculturas reales, que tienen autor.
- El suelo va sin Nanite: su simplificación se come los bordillos. Edificios, piezas y árboles sí lo usan.
- Fase 3.1 (fidelidad, comercios y mobiliario) aceptada por Nacho el 28-12-2026. Las diez comparativas de `docs/COMPARATIVAS.md` las aprueba él una a una; siguen sin marcar.
- `docs/FIDELIDAD.md` y `docs/REFERENCIAS.md` se regeneran con `python -m sevilla_geo.fidelity` tras tocar fachadas, mobiliario o `Tools/geo/referencias.json`. Toda fachada de `looks.SEEN` necesita una foto con licencia libre registrada ahí.
- Las fotos de referencia y las láminas que las llevan (`Art/referencias/`) no se suben: salen marcas y personas.
- El rendimiento no está cerrado: solo una de las seis vueltas de la fase 4 cumple todos los límites. Hay que recuperar margen antes de añadir nada. Los interiores de los comercios llevan la luz calculada en los vértices y no entran en sombras ni en trazado de rayos.
- En Blender, una lámina abierta puede exportarse con las caras al revés: las piezas opacas se cierran como sólidos.
- Todo material que use una malla Nanite necesita la marca de uso Nanite; sin ella, el juego empaquetado dibuja la copia simplificada. Los materiales del mapa la llevan desde `Tools/unreal/street_materials.py`.
- Antes de regenerar el mapa, exportar las piezas con `Tools/blender/build_street.py` y los datos con `python -m sevilla_geo.build`. Tras tocar las cotas del suelo, repetir `-DrivingTest=lap`: las cuatro ruedas no deben despegarse.
- Queda abierto de la fase 2: fuera del tramo de Betis y Triana, muelles y algunos bordillos se desvían más de 1 m de la ortofoto.
- Queda abierto de la fase 1: probar el mando y aclarar los tirones aislados (hasta 882 ms, límite 50 ms), que podrían venir de otros programas.
- Chaos simula con el objeto por defecto de la clase de rueda, no con las instancias. La restricción de suspensión está desactivada en `DefaultEngine.ini` porque cargaba con parte del peso.
- El reparto de agarre es delicado: con más rigidez delantera que trasera el coche serpentea por encima de 150 km/h. Tras tocar neumáticos, repetir todas las pruebas de `-DrivingTest`.
- No pasar de fase sin el visto bueno de Nacho.

## Decisiones

- Proyecto `SevillaDrive`, plantilla Games → Vehicle en C++, dentro de `SevillaDrive/`.
- Física con Chaos Vehicles. Parámetros en Data Assets.
- C++ para la lógica; Blueprint solo para enlazar assets y ajustar valores.
- Comprobar cada API en las cabeceras de 5.9 instaladas. No escribir de memoria.
- Lo generado desde datos no se edita a mano: se corrige el pipeline y se regenera.
- Coche modelado por nosotros a partir de las fotos de Nacho, propulsión trasera. Nada de lo publicado lleva nombres ni logos de marcas.
- Los emblemas son piezas aparte que solo existen en el PC de Nacho: `Tools/blender/car/local.py` y `Content/Cars/Local`, fuera de Git. Las capturas públicas se hacen sin ellos: `-NoLocalParts` en el juego y `--public` en `Tools/blender/review.py`.
- El cristal del coche va en una malla aparte sin Nanite, porque Nanite no dibuja transparencias.
- Comercios y carteles inventados.
- Todo el juego transcurre al atardecer, a hora fija. Sin ciclo de día y noche.
- Commit antes de cada cambio grande hecho por MCP.

## Entorno

- Windows 11, Ryzen 5 5500, RTX 4060 8 GB, 32 GB RAM.
- Visual Studio 2022 17.14, MSVC 14.44.35230, Windows SDK 10.0.26100.
- UE 5.9 pide MSVC 14.44.35211 o posterior. El 14.51 no está soportado.
- Unreal MCP: plugins «Unreal MCP» y «All Toolsets»; servidor en `http://127.0.0.1:8000/mcp` por defecto. Necesita el editor abierto.
- Blender 5.3.1 en `C:\Program Files\Blender Foundation\Blender 5.3`. Se maneja con scripts de Python, sin el complemento MCP.

## Presupuesto de rendimiento

Salida 1920×1080 con TSR, resolución interna al 67 % (1286×724). Objetivo 60 fps; mínimo 45 fps desde la fase 3.
Son objetivos de diseño: se corrigen con mediciones reales.

| Recurso | Límite |
|---|---|
| Fotograma | 16,6 ms |
| GPU | 14 ms |
| Hilo de juego | 8 ms |
| Física del coche | 1,5 ms |
| VRAM del juego | 6,5 GB |
| RAM del juego | 12 GB |
| Tirón máximo | 50 ms |

Reparto de GPU: Lumen 4 ms, sombras y MegaLights 3 ms, geometría 2,5 ms, materiales 1,5 ms, TSR 1,5 ms, resto 1,5 ms.

Medir en build Development independiente, nunca en el editor. Si algo se pasa, se recorta antes de añadir nada nuevo.

## Datos y licencias

| Fuente | Uso | Condiciones |
|---|---|---|
| OpenStreetMap | Calles, carriles, sentidos | ODbL. Atribución visible e indicar la licencia. Una base de datos derivada solo se distribuye con la misma licencia |
| Catastro INSPIRE | Huellas y plantas de edificios | Uso comercial permitido solo si los datos se transforman. Prohibido redistribuir los originales. No llamar al resultado «cartografía catastral» ni «información catastral» |
| PNOA (CNIG/IGN) | Terreno, alturas, ortofoto | CC BY 4.0. Fórmula: «Obra derivada de <producto> <fecha> CC-BY 4.0 <productores>» |
| Fotos propias | Fachadas y texturas | Sin matrículas, caras ni marcas |

- Google Maps, Street View y Google Earth: solo consulta visual a mano. Prohibido capturar de forma automática, descargar tiles, usarlos como textura o calcar geometría. Hasta ahora no se han usado.
- `Tools/geo/data/raw/` nunca entra en Git.
- OSM y Catastro se procesan por separado, sin mezclarlos en una sola base de datos, para que la ODbL no alcance a los datos del Catastro.
- Cada descarga se anota en `Tools/geo/FUENTES.md` con producto, fecha, URL y EPSG.
- Cada asset externo se anota en `docs/ASSETS.md` con origen y licencia antes de importarlo.
- Los créditos del juego incluyen todas las atribuciones.
- Antes de publicar, revisar las licencias vigentes en su fuente.

Textos de licencia: [OSM](https://www.openstreetmap.org/copyright), [Catastro](https://www.catastro.hacienda.gob.es/webinspire/documentos/Licencia.pdf), [IGN](https://www.ign.es/resources/licencia/Condiciones_licenciaUso_IGN.pdf).

## Git

- Binarios de Unreal, Blender, imagen, audio y modelos van por LFS (`.gitattributes`).
- No se versionan `Binaries/`, `Intermediate/`, `Saved/` ni `DerivedDataCache/`.
- Repositorio público: `github.com/rnachoc/SevillaDrive`. Commit y push a `main` al cerrar cada bloque que funcione.
- Los assets de Epic (`Content/Vehicles`, `Content/VehicleTemplate`) no se suben; se copian con `Tools/unreal/copy_template_assets.ps1`.
- Commits: `<tipo>: <descripción>`, con tipos feat, fix, refactor, docs, test, chore, perf, ci.
