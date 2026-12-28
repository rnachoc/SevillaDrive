# SevillaDrive

Juego de conducción ambientado en Sevilla, hecho con Unreal Engine 5.9 y C++. Un deportivo de propulsión trasera recorre un circuito real de 2,3 km a los dos lados del Guadalquivir, generado con datos geográficos abiertos.

![El coche en la calle Betis, con el río a la derecha](docs/capturas/betis.jpg)

**Estado: fase 4 de 7, terminada, con el rendimiento por mejorar.** El circuito se puede conducir entero al atardecer, con fachadas, comercios inventados, arbolado, mobiliario urbano, río y farolas encendidas. Todavía no hay tráfico, peatones ni sonido.

## El circuito

Plaza de Cuba → calle Betis → Altozano → Puente de Triana → Paseo de Colón → Torre del Oro → Puente de San Telmo → Plaza de Cuba.

![Plano del circuito](docs/capturas/circuito.png)

La calle Betis se recorre al revés que en la realidad.

| Puente de Triana | Paseo de Colón |
|---|---|
| ![Puente de Triana](docs/capturas/puente-triana.jpg) | ![Paseo de Colón](docs/capturas/paseo-colon.jpg) |

| Altozano | Cámara de capó |
|---|---|
| ![Plaza del Altozano](docs/capturas/altozano.jpg) | ![Cámara de capó](docs/capturas/camara-capo.jpg) |

Estas capturas y la del coche de lado son del juego empaquetado. Las dos siguientes son del editor.

| Comercios con interior y género | Torre del Oro |
|---|---|
| ![Comercios inventados en la esquina con Adriano](docs/capturas/comercios.jpg) | ![Torre del Oro y mástiles del muelle](docs/capturas/torre-del-oro.jpg) |

### Qué es fiel y qué no

Cada elemento a menos de 48 m de la ruta está clasificado, 13.606 en total:

| Clase | Por elemento | Media por grupos |
|---|---|---|
| A. Documentado con una foto libre o un documento | 51 % | 31 % |
| B. Situado o medido con datos geográficos | 17 % | 45 % |
| C. Estimado o inventado, como todos los comercios | 32 % | 24 % |

- [Fidelidad por tramo y por tipo de elemento](docs/FIDELIDAD.md), con lo que falta por documentar.
- [Diez comparativas con fotos reales](docs/COMPARATIVAS.md) y sus diferencias, pendientes de revisión.
- [Fotografías de referencia](docs/REFERENCIAS.md), con autor y licencia. Se usan solo para mirar; no hay ninguna dentro del juego.

### Antes y después

Mismas cámaras, sacadas del editor de Unreal, antes y después de la mejora visual de diciembre de 2026.

![Fachadas, puertas y escaparates antes y después](docs/capturas/antes-despues-fachadas.jpg)

Hay dos láminas más: [vegetación y aceras](docs/capturas/antes-despues-vegetacion.jpg) y [río y puente](docs/capturas/antes-despues-rio.jpg).

La posición y la especie de los árboles salen de datos abiertos. Las medidas de Betis y del puente están en [docs/BETIS.md](docs/BETIS.md).

### El coche

![El coche visto de lado](docs/capturas/coche.jpg)

Es una berlina negra de propulsión trasera con alerón de cola de pato, modelada con scripts de Blender: 1,94 millones de triángulos, sin texturas ni mallas externas. Puertas, capó, maletero, interior, cristales y ruedas son piezas separadas.

| Materiales finales | Material neutro, para ver la geometría |
|---|---|
| ![Ocho vistas con materiales finales](docs/capturas/coche-estudio.jpg) | ![Ocho vistas en gris](docs/capturas/coche-neutro.jpg) |

Estas dos láminas son renders de Blender.

## Cómo se juega

De momento es conducción libre: no hay cronómetro de vuelta ni rivales. En pantalla se ven velocidad, marcha, revoluciones, tiempo de 0 a 100 km/h y distancia de frenada. Si caes al río, vuelves a la salida.

| Acción | Teclado | Mando |
|---|---|---|
| Acelerar y frenar | W / S | Gatillos |
| Girar | A / D | Stick izquierdo |
| Freno de mano | Espacio | B |
| Subir y bajar marcha | E / Q | RB / LB |
| Cambio automático o manual | G | Cruceta arriba |
| Control de tracción | T | Cruceta abajo |
| Cambiar de cámara | C | Sin comprobar |
| Recolocar el coche | R | Sin comprobar |
| Créditos | H | Atrás |

El mando está configurado, pero no se ha probado. Con el control de tracción quitado, el coche se cruza si das demasiado gas.

## Instalación

No hay una versión descargable: hay que compilar el proyecto.

**Requisitos**
- Windows 11 y Git con LFS.
- Unreal Engine 5.9 con «Templates and Feature Packs».
- Visual Studio 2022 con desarrollo de juegos con C++, escritorio de .NET y el SDK de .NET Framework 4.8.

**1. Clona el repositorio**

```powershell
git clone https://github.com/rnachoc/SevillaDrive.git
```

```powershell
cd SevillaDrive
```

**2. Copia los assets de la plantilla Vehicle de Epic.** Las acciones de control y los conos de la pista son de Epic y no se incluyen aquí; el script los copia de tu instalación del motor. Si no está en la ruta por defecto, añade `-Engine "<ruta>"`.

```powershell
powershell -ExecutionPolicy Bypass -File Tools\unreal\copy_template_assets.ps1
```

**3. Abre `SevillaDrive\SevillaDrive.uproject`,** acepta compilar los módulos y pulsa Play.

**4. Opcional: empaqueta el juego.** El ejecutable queda en `SevillaDrive\Saved\Package\Windows`.

```powershell
& "C:\Program Files\Epic Games\UE_5.9\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun "-project=$PWD\SevillaDrive\SevillaDrive.uproject" -noP4 -platform=Win64 -clientconfig=Development -build -cook -stage -pak -iostore -archive "-archivedirectory=$PWD\SevillaDrive\Saved\Package"
```

```powershell
& "SevillaDrive\Saved\Package\Windows\SevillaDrive.exe" -windowed -ResX=1920 -ResY=1080
```

## Mediciones

En un Ryzen 5 5500 con RTX 4060 de 8 GB y 32 GB de RAM, con la build Development empaquetada. Las pruebas las conduce un piloto automático.

### Rendimiento

A 1920×1080 con TSR y resolución interna al 67 %. «p99» es el percentil 99.

| Medida | Pista, 3 min | Pista, 10 min | Sevilla, segunda vuelta | Sevilla, primer arranque | Límite |
|---|---|---|---|---|---|
| fps medios | 104,7 | 107,5 | 78,1 | 73,1 | 60 |
| fps, 1 % más lento | sin medir | sin medir | 49,8 | **25,3** | 45 |
| Fotograma, p99 | 14,0 ms | 14,1 ms | **16,9 ms** | **25,0 ms** | 16,6 ms |
| GPU, p99 | 7,3 ms | 7,3 ms | **15,2 ms** | **14,1 ms** | 14 ms |
| Hilo de juego, p99 | 4,2 ms | 4,1 ms | 3,5 ms | 5,3 ms | 8 ms |
| Tirón máximo | **99 ms** | **882 ms** | 41 ms | **170 ms** | 50 ms |
| RAM al terminar | 1,4 GB | 1,4 GB | 2,1 GB | 2,0 GB | 12 GB |

Las columnas de la pista son de la fase 1, con el coche provisional; las de Sevilla, del mapa actual, son las dos vueltas medidas con él. El primer arranque tras instalar da tirones de hasta 170 ms durante los primeros segundos.

El juego usa unos 4,7 GB de VRAM en Sevilla. En negrita, lo que no cumple su límite. Los tirones de la pista son casos aislados. En Sevilla, ninguna de las dos vueltas cumple todos los límites; con el mapa anterior los cumplió una de cuatro. La causa sigue sin aclarar en ambos casos.

### Conducción

| Prueba | Resultado | Objetivo |
|---|---|---|
| 0–100 km/h | 3,42 s | 3,2–3,8 s |
| 100–0 km/h | 31,5 m | 30–36 m |
| Desvío en recta a 200 km/h | 0,00 m | < 1 m |
| Eslalon a 80 km/h | 1,1° de balanceo, 4 ruedas en el suelo | no volcar |
| Exceso de gas sin control de tracción | se cruza 27° y se recupera en 1,53 s | recuperable |
| Exceso de gas con control de tracción | 2,5° de deriva | informativo |
| Vuelta a Sevilla a 60 km/h | 2,29 km en 152 s; en una de tres vueltas, una rueda se levanta 0,05 s al arrancar | sin saltos |

### Precisión del mapa

Desfase frente a la ortofoto PNOA de junio de 2025. El objetivo es 1 m como máximo.

| Elemento | Medidas | Desfase |
|---|---|---|
| Edificios junto al circuito | 8 | 0–0,35 m |
| Bordes de los puentes | 8 | 0,12–0,62 m |
| Eje de la ruta frente a la línea pintada | 8 | 0,13–1,25 m; 3 pasan de 1 m |
| Muelles | 6 | 0,75–2,75 m; 4 pasan de 1 m |
| Bordillos | 5 | 0,4–3,4 m; 2 pasan de 1 m |

El objetivo se cumple en edificios y puentes, pero no en todos los muelles y bordillos. El detalle está en [fase 1](docs/mediciones/fase-1.md), [fase 2](docs/mediciones/fase-2.md), [fase 3](docs/mediciones/fase-3.md) y [fase 4](docs/mediciones/fase-4.md).

### Repetir las pruebas

```powershell
& "SevillaDrive\Saved\Package\Windows\SevillaDrive.exe" -DrivingTest=lap -DrivingSeconds=150 -windowed -ResX=1920 -ResY=1080
```

`lap` usa el mapa de Sevilla. `launch`, `straight`, `slalom`, `slide`, `traction` y `cruise` usan la pista: añade `/Game/Maps/TestTrack` como primer argumento. Los resultados quedan en `SevillaDrive\Saved\Mediciones`, dentro de la carpeta del juego empaquetado.

## Fases

| Fase | Contenido | Estado |
|---|---|---|
| 1. Coche en pista vacía | Física, cámaras, telemetría y pista de pruebas | Terminada |
| 2. Circuito sin texturas | Datos, terreno, río, calles, puentes y volúmenes | Terminada, con la precisión de muelles y bordillos por mejorar |
| 3. Tramo bonito | Coche propio, calle Betis y Puente de Triana con calidad final | Aceptada el 28-12-2026 |
| 4. Circuito completo | Fachadas, monumentos y vegetación, siempre al atardecer | En curso |
| 5. Vida | Tráfico, peatones y sonido | Pendiente |
| 6. Juego | Contrarreloj con fantasma, menú, opciones y guardado | Pendiente |
| 7. Ampliación | Más Triana, Los Remedios y Centro | Pendiente |

Los criterios de aceptación de cada fase están en [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md).

## Cómo funciona

1. **Datos.** Un pipeline en Python recorta las fuentes a una zona de 1.650 × 1.500 m y genera mallas en un formato propio.
2. **Importación.** Un módulo de editor en C++ las convierte en mallas de Unreal con Nanite, y un script monta el mapa.
3. **Juego.** La lógica está en C++, sobre Chaos Vehicles.

| Carpeta | Contenido |
|---|---|
| `SevillaDrive/Source/SevillaDrive` | Coche, cámaras, telemetría, pruebas de conducción y créditos |
| `SevillaDrive/Source/SevillaDriveEditor` | Importador de mallas |
| `Tools/geo` | Pipeline de datos y sus tests |
| `Tools/blender` | Coche, puente, árboles, piezas de fachada y mobiliario, con sus tests |
| `Tools/unreal` | Generación de la pista, del coche y del mapa |
| `docs` | Arquitectura, mediciones, assets y capturas |

### Regenerar el mapa

El mapa ya viene hecho. Para rehacerlo desde los datos hace falta Python 3.12 y tener el editor cerrado:

```powershell
cd Tools\geo
```

```powershell
python -m venv .venv; .venv\Scripts\python -m pip install -r requirements.txt
```

```powershell
.venv\Scripts\python -m sevilla_geo.download
```

Las piezas de calle, el puente y los árboles se generan con Blender 5.3:

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python-exit-code 1 -P ..\blender\build_street.py -- --export
```

```powershell
powershell -ExecutionPolicy Bypass -File ..\unreal\build_sevilla.ps1
```

La descarga trae los datos vigentes ese día, así que el resultado puede variar respecto al publicado.

### Tests

Son 105 tests de los datos, 203 del modelado y 14 de Unreal. Los de los datos se pasan desde `Tools\geo`:

```powershell
.venv\Scripts\python -m pytest
```

Los del modelado necesitan Blender 5.3 y ese mismo entorno de Python. Se pasan desde la raíz:

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python-exit-code 1 -P Tools\blender\tests\run.py
```

Los de Unreal están en el editor, en Session Frontend → Automation, con el filtro `SevillaDrive`.

## Datos y licencias

| Fuente | Uso | Atribución |
|---|---|---|
| OpenStreetMap | Calles, río y puentes | Contiene información de OpenStreetMap, © [colaboradores de OpenStreetMap](https://www.openstreetmap.org/copyright), bajo la [ODbL 1.0](https://opendatacommons.org/licenses/odbl/) |
| IGN, MDT05 | Terreno | Obra derivada de MDT05 PNOA-LiDAR, CC-BY 4.0 scne.es |
| IGN, ortofoto PNOA | Solo para comprobar posiciones | PNOA de máxima actualidad, junio de 2025, CC-BY 4.0 scne.es |
| IGN, MDS normalizado | Alturas de edificios | Obra derivada del MDS normalizado, LiDAR PNOA, CC-BY 4.0 scne.es |
| Ayuntamiento de Sevilla, Parques y Jardines | Posición, especie y tamaño de árboles y palmeras | Inventario municipal, IDE.Sevilla, CC BY-NC 4.0: sin uso comercial |
| Gerencia de Urbanismo de Sevilla | Bordillos, marcas viales y mobiliario | Elaboración propia a partir de la cartografía 1:1.000 |
| [Poly Haven](https://polyhaven.com/license) | Texturas | CC0 |
| Dirección General del Catastro | Volúmenes de edificios | Elaboración propia a partir de datos de agosto de 2026, transformados. Sin valor oficial |

Las atribuciones también se ven dentro del juego, con la tecla H:

![Pantalla de créditos](docs/capturas/creditos.jpg)

- Los datos derivados de OpenStreetMap (suelo, río, puentes y ruta) se ofrecen bajo la ODbL 1.0.
- Los originales no se incluyen. El origen de cada descarga está en [Tools/geo/FUENTES.md](Tools/geo/FUENTES.md), y el de los assets externos, en [docs/ASSETS.md](docs/ASSETS.md).
- El código no tiene licencia abierta por ahora: se puede consultar, pero todos los derechos están reservados.
- El coche no lleva nombres, logos ni emblemas de ninguna marca.

SevillaDrive uses Unreal® Engine. Unreal® is a trademark or registered trademark of Epic Games, Inc. in the United States of America and elsewhere. Unreal® Engine, Copyright 1998 – 2026, Epic Games, Inc. All rights reserved.
