# Auditoría visual

Hecha el 27-12-2026 sobre el mapa de Sevilla antes de la fase de realismo. Inventario sacado del propio proyecto con un commandlet de solo lectura, y defectos vistos en veinte capturas del editor y del juego. Copia previa de los archivos sin commit en `SevillaDrive/Saved/Copias/`, fuera de Git.

## Inventario

| Grupo | Cantidad | Triángulos | Nota |
|---|---|---|---|
| Suelo, calles y muelles | 316 mallas | 275.000 | Generadas con `Tools/geo` |
| Edificios sin fachada propia | 342 mallas | 525.000 | Ventanas pintadas por el material |
| Fachadas de Betis y Altozano | 75 mallas | 95.000 | Huecos reales, piezas aparte |
| Kit de calle, puente y fachada | 45 piezas, 5.771 copias | 78.000 en la malla de reserva | FBX de `Tools/blender/build_street.py` |
| Coche | 13 mallas | 231.000 | No se toca |
| Materiales del mapa | 8 maestros y unas 70 instancias | | 8 texturas de Poly Haven a 2K |
| Luces | 285 puntuales y el sol | | MegaLights |

Todas las mallas llevan Nanite salvo la palmera y el cristal del coche. Las piezas dependen de `Art/calle/*.fbx` y `kit.json`; los materiales, de los nombres de `LOOKS` en Blender y de `SURFACE_LOOKS` en Unreal.

## Problemas

| # | Problema | Afecta a | Solución | Archivos | Prioridad | Calidad | Coste |
|---|---|---|---|---|---|---|---|
| 1 | Especies equivocadas: en Betis solo hay naranjos y había 39 plátanos. Paseo de Colón y el muelle de la Sal, sin árboles | Vegetación | Inventario municipal de árboles y palmeras: posición, especie, altura y tronco de cada ejemplar | `trees.py` (geo), `street_scene.py` | 1 | Muy alta | Medio |
| 2 | Hojas en rombo de hasta 34 cm, copa esférica, tronco sin corteza, una sola silueta por especie | Árboles | Ramificación por especie, hojas con silueta y textura, corteza, varias siluetas | `street/trees.py` (Blender), `street_materials.py` | 1 | Muy alta | Medio |
| 3 | Aceras sin juntas: el granito se lee como una mancha | Suelo | Losa con despiece reconocible | `street_materials.py` | 1 | Muy alta | Bajo |
| 4 | Revoco con grano de varios centímetros, igual en todas las fachadas | Fachadas | Revocos distintos, relieve fino y variación por edificio | `street_materials.py` | 1 | Muy alta | Bajo |
| 5 | Vidrios negros opacos o blancos planos | Ventanas y comercios | Reflejo de vidrio con interior simulado en profundidad, cortinas y persianas | `street_materials.py` | 1 | Muy alta | Medio |
| 6 | Escaparate con una cuadrícula borrosa repetida | 116 comercios | Interior distinto por tipo de comercio | `street_materials.py`, `facade.py` | 1 | Alta | Medio |
| 7 | Puertas y carpintería sin veta; hierro, lonas y barro de color plano | Kit de piezas | Texturas de madera, metal pintado, lona y cerámica | `street_materials.py` | 2 | Alta | Bajo |
| 8 | Asfalto uniforme, sin parches, grietas, alcantarillas ni sumideros | Calzada | Variación a gran escala y registros | `street_materials.py`, `lamps.py` | 2 | Alta | Bajo |
| 9 | Muelle, muro y revoco con el mismo tono en cientos de metros | Todo | Ruido grande y manchas de agua donde toca | `street_materials.py` | 2 | Media | Bajo |
| 10 | Edificios de la otra orilla como cajas con ventanas iguales | Edificios | Material con marcos, persianas, balcones y bajos distintos | `street_materials.py` | 2 | Alta | Bajo |
| 11 | Faltan bajantes, cables, aires acondicionados, papeleras, señales y semáforos | Fachadas y calle | Piezas nuevas del kit | `facade.py`, `lamps.py`, `facades.py`, `betis.py` | 2 | Media | Bajo |
| 12 | Río con olas demasiado regulares de cerca | Agua | Más escalas, rachas de viento y orilla | `street_materials.py` | 3 | Media | Bajo |
| 13 | Farolas y faroles queman la pared cercana | Luz | Menos intensidad, focos dirigidos hacia abajo y temperatura | `street_scene.py` | 3 | Media | Bajo |
| 14 | UV planas proyectadas: valen para muros y suelos, no para troncos ni hojas | Piezas curvas | UV propias en las piezas que las necesiten | `SevillaStreetBuilder.cpp`, `shapes.py` | 1 | Alta | Ninguno |

## Rendimiento de partida

- En el juego sin empaquetar, a 1600×900, 83–87 fps en Betis y el puente. No es la medición oficial.
- Último dato empaquetado, con el mapa anterior: 105 fps de media y percentil 99 de 12,8 ms a 1080p.
- La vegetación nueva es lo que más puede costar. Límites: 14 ms de GPU y 6,5 GB de VRAM.

## Limpieza pendiente

- `Content/Cars/Materials`: 17 materiales sin uso, restos de una importación. No se versionan.
- `Content/Materials/M_Blockout*`: materiales de la fase 2 que ya no usa el mapa.

## Resultado

Los catorce problemas de la tabla están tratados y revisados en Unreal. Mediciones en `docs/mediciones/fase-3.md`.

Lo que sigue por debajo del objetivo:

- Las casas a más de 25–48 m del circuito, según la calle, siguen siendo volúmenes con ventanas en el material.
- Parte de las fachadas sigue siendo estimada: en Betis, sobre todo los nº 40, 41, 47 a 55 y las casas del lado del río. El reparto por tramos está en `docs/FIDELIDAD.md`.
- El borde de la calzada queda ondulado en algunos cruces, donde faltan líneas de bordillo en la cartografía.

### Fase 3.1

- Los escaparates dibujados con formas de color han desaparecido. Cada comercio tiene interior modelado con su género: botellas, loza, libros, fruta, calzado y demás. Donde no cabe una habitación, lleva la persiana echada.
- Corregido al revisar en Unreal: paredes que cruzaban el interior de un local, un edificio de Reyes Católicos con un paño sin cerrar, comercios montados unos sobre otros y persianas que solo se veían desde dentro.
- Diferencias que quedan frente a fotos reales, vista por vista, en `docs/COMPARATIVAS.md`.
