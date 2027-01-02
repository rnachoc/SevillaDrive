# Assets externos

Cada asset externo se anota aquí, con su origen y licencia, antes de importarlo.

| Asset | Origen | Licencia | Uso |
|---|---|---|---|
| `Content/Vehicles/PhysicsMaterials` | Plantilla Vehicle de Unreal Engine 5.9 (Epic Games) | EULA de Unreal Engine: solo dentro de productos hechos con el motor | Superficies de prueba |
| `Content/VehicleTemplate/Input` | Igual | Igual | Acciones y teclas básicas |
| `Content/VehicleTemplate/Meshes/SM_Cone` y `Materials` | Igual | Igual | Conos de la pista |

El coche propio lo genera `Tools/blender/build_car.py` y lo importa `Tools/unreal/import_car.py`, sin mallas ni texturas externas. Las imágenes de referencia no se publican.

Los assets de la tabla no se publican en el repositorio: `Tools/unreal/copy_template_assets.ps1` los copia desde el motor instalado.

El resto de `Content/` lo generan `Tools/unreal/build_test_track.py` y `Tools/unreal/build_sevilla.py`. Las fuentes de los datos del mapa están en `Tools/geo/FUENTES.md`.

## Texturas del tramo de Betis

Descargadas el 27-12-2026 con `Tools/unreal/download_textures.py`, que comprueba la huella de cada fichero. Todas son de [Poly Haven](https://polyhaven.com/license), licencia CC0, a 2K (color, normales y ARM), en `Art/texturas/`.

| Textura | Uso |
|---|---|
| [clean_asphalt](https://polyhaven.com/a/clean_asphalt) | Calzada, carril bici y pintura vial |
| [granite_tile](https://polyhaven.com/a/granite_tile) | Aceras, bordillos y azoteas |
| [cobblestone_floor_08](https://polyhaven.com/a/cobblestone_floor_08) | Muelles |
| [painted_plaster_wall](https://polyhaven.com/a/painted_plaster_wall) | Fachadas pintadas |
| [white_plaster_02](https://polyhaven.com/a/white_plaster_02) | Muros encalados y tierra |
| [red_brick_03](https://polyhaven.com/a/red_brick_03) | Pilastras, cornisas y Capilla del Carmen |
| [clay_roof_tiles_02](https://polyhaven.com/a/clay_roof_tiles_02) | Cubiertas del resto de edificios |
| [sandstone_blocks_05](https://polyhaven.com/a/sandstone_blocks_05) | Pilas y estribos del puente, muros de piedra |

## Texturas de la mejora visual

Descargadas el 27-12-2026 con el mismo script y también de [Poly Haven](https://polyhaven.com/license), licencia CC0. Las marcadas con 1K cubren un metro o menos y no ganan nada con más resolución.

| Textura | Tamaño | Uso |
|---|---|---|
| [beige_wall_001](https://polyhaven.com/a/beige_wall_001) | 2K | Fachadas de pintura lisa |
| [blue_plaster_wall](https://polyhaven.com/a/blue_plaster_wall) | 2K | Paredes encaladas |
| [plastered_wall](https://polyhaven.com/a/plastered_wall) | 2K | Mortero y enfoscados |
| [concrete_wall_008](https://polyhaven.com/a/concrete_wall_008) | 2K | Hormigón |
| [concrete_pavement_02](https://polyhaven.com/a/concrete_pavement_02) | 2K | Aceras de baldosa |
| [granite_tile_04](https://polyhaven.com/a/granite_tile_04) | 2K | Aceras de losa de la calle Betis |
| [asphalt_pit_lane](https://polyhaven.com/a/asphalt_pit_lane) | 2K | Árido del asfalto |
| [oak_veneer_01](https://polyhaven.com/a/oak_veneer_01) | 2K | Puertas y carpinterías |
| [leafy_grass](https://polyhaven.com/a/leafy_grass) | 2K | Césped de jardines y medianas |
| [gravelly_sand](https://polyhaven.com/a/gravelly_sand) | 2K | Albero de los parques |
| [rough_linen](https://polyhaven.com/a/rough_linen) | 1K | Toldos y cortinas |
| [green_metal_rust](https://polyhaven.com/a/green_metal_rust) | 1K | Hierro y metal pintados |
| [chinese_hackberry_bark](https://polyhaven.com/a/chinese_hackberry_bark) | 1K | Corteza de naranjos y árboles pequeños |
| [bark_willow_02](https://polyhaven.com/a/bark_willow_02) | 1K | Corteza de tipuanas, cipreses y pinos |
| [japanese_camphor_bark](https://polyhaven.com/a/japanese_camphor_bark) | 1K | Corteza de jacarandas y frondosos |
| [japanese_sycamore](https://polyhaven.com/a/japanese_sycamore) | 1K | Corteza de plátanos de sombra |
| [palm_bark](https://polyhaven.com/a/palm_bark) | 1K | Tronco de datileras, canarias y palmitos |
| [palm_tree_bark](https://polyhaven.com/a/palm_tree_bark) | 1K | Tronco de washingtonias |

Los árboles y las palmeras los genera `Tools/blender/street/` desde cero: no hay modelos de vegetación externos.

## Personajes

Descargados el 28-12-2026 de [MakeHuman Community](https://static.makehumancommunity.org/about/license.html). Los paquetes son CC0: cuerpos, pieles, ropa, pelo y ojos. [MPFB](https://extensions.blender.org/add-ons/mpfb/) 2.0.18 (GPL-3.0 o posterior) es solo la herramienta de Blender que los monta: no se distribuye ni entra en el juego. Las animaciones son propias (`Tools/blender/people/gait.py`).

| Paquete | Uso |
|---|---|
| `makehuman_system_assets_cc0` | Pieles, ojos, cejas, pelo, zapatos y ropa |
| `shirts01_cc0`, `pants01_cc0` | Más ropa |

Los ocho peatones son personajes genéricos generados con parámetros: no retratan a nadie.

## Sonidos

Todos propios: `Tools/audio/synth.py` los calcula desde cero (armónicos y ruido filtrado), sin grabaciones ni bibliotecas de sonidos. Motor en cinco regímenes, rodadura, derrape, viento, coches del tráfico, claxon y fondo de ciudad con vencejos.

## Tipografías de los rótulos

Descargadas el 27-12-2026 de [Google Fonts](https://github.com/google/fonts/tree/main/ofl), licencia [SIL Open Font License 1.1](https://openfontlicense.org). Están en `Art/fuentes/` con su licencia al lado. Blender las convierte en geometría: el juego no lleva las fuentes.

| Fuente | Autor | Uso |
|---|---|---|
| [Yeseva One](https://fonts.google.com/specimen/Yeseva+One) | The Yeseva One Project Authors | Rótulos |
| [Abril Fatface](https://fonts.google.com/specimen/Abril+Fatface) | TypeTogether | Rótulos |
| [Bebas Neue](https://fonts.google.com/specimen/Bebas+Neue) | Dharma Type | Rótulos |
| [Pacifico](https://fonts.google.com/specimen/Pacifico) | The Pacifico Project Authors | Rótulos |
| [Limelight](https://fonts.google.com/specimen/Limelight) | Sorkin Type Co | Rótulos |
