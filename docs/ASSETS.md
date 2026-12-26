# Assets externos

Cada asset externo se anota aquí, con su origen y licencia, antes de importarlo.

| Asset | Origen | Licencia | Uso |
|---|---|---|---|
| `Content/Vehicles/SportsCar` | Plantilla Vehicle de Unreal Engine 5.9 (Epic Games) | EULA de Unreal Engine: solo dentro de productos hechos con el motor | Coche provisional de la fase 1, sin marca. Se sustituye por el modelo propio |
| `Content/Vehicles/PhysicsMaterials` | Igual | Igual | Superficies de prueba |
| `Content/VehicleTemplate/Input` | Igual | Igual | Acciones y teclas básicas |
| `Content/VehicleTemplate/Meshes/SM_Cone` y `Materials` | Igual | Igual | Conos de la pista |

El coche propio lo genera `Tools/blender/build_car.py`, sin mallas ni texturas externas. Las imágenes de referencia no se publican.

Los assets de la tabla no se publican en el repositorio: `Tools/unreal/copy_template_assets.ps1` los copia desde el motor instalado.

El resto de `Content/` lo generan `Tools/unreal/build_test_track.py` y `Tools/unreal/build_sevilla.py`. Las fuentes de los datos del mapa están en `Tools/geo/FUENTES.md`.
