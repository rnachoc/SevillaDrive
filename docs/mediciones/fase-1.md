# Fase 1. Mediciones

Fecha: 26-12-2026. Build Development empaquetada, Ryzen 5 5500, RTX 4060 8 GB, 32 GB RAM.
Las pruebas de conducción las hace un piloto automático: `SevillaDrive.exe -DrivingTest=<prueba>`.

## Conducción

Sin gráficos y a paso fijo de 60 fps, para que el resultado sea repetible.

| Prueba | Resultado | Objetivo |
|---|---|---|
| `launch`: 0–100 km/h | 3,36 s | 3,2–3,8 s |
| `launch`: 100–0 km/h | 31,6 m | 30–36 m |
| `straight`: desvío a 200 km/h | 0,00 m | < 1 m en 200 m |
| `slalom`: eslalon a 80 km/h | 0,9° de balanceo, 4 ruedas en el suelo | no vuelca |
| `slide`: exceso de gas sin control de tracción | se cruza 25° y se recupera en 1,35 s | recuperable |
| `traction`: lo mismo con control de tracción | 2,3° de deriva, no se cruza | informativo |

Con teclado, en pantalla: 0–100 en 3,35 s y 100–0 en 31,67 m.

## Rendimiento

Prueba `cruise` a 1920×1080, resolución interna al 67 %.

| Medida | 3 min | 10 min | Límite |
|---|---|---|---|
| fps medios | 104,7 | 107,5 | 60 |
| Fotograma, percentil 99 | 14,0 ms | 14,1 ms | 16,6 ms |
| GPU, percentil 99 | 7,3 ms | 7,3 ms | 14 ms |
| Hilo de juego, percentil 99 | 4,2 ms | 4,1 ms | 8 ms |
| Tirón máximo | 99 ms | 882 ms | 50 ms |
| RAM al terminar | 1,4 GB | 1,4 GB | 12 GB |

VRAM: 5,7 GB en uso en toda la tarjeta durante la prueba y 2,7 GB con el juego cerrado; unos 3,1 GB del juego.

Los 10 minutos (23,4 km) terminaron sin caídas, sin atravesar el suelo y sin errores en el log.

## Tirones

El tirón máximo supera el presupuesto en las dos pruebas. Son casos aislados: uno de 882 ms en 10 minutos y uno de 99 ms en 3 minutos, en puntos distintos de la pista y sin nada en el log.

En una tercera prueba de 3 minutos con el perfilador del motor (17.000 fotogramas capturados), los mayores tirones una vez en marcha fueron de 36,6 y 30,1 ms. En ambos esperaba el hilo de render; el hilo de juego y la GPU no subieron. Durante esa prueba la CPU estuvo al 78 % de media, y justo después WSL ocupaba unos dos núcleos y otro programa, uno más. Apunta a falta de CPU por otros programas, pero no está demostrado: falta repetir la prueba sin ellos.

Con `-csvCaptureFrames` el proceso termina con código 777003 (fallo del informador de errores del motor). Sin el perfilador termina con 0.
