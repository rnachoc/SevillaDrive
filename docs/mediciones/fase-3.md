# Fase 3. Mediciones

Fecha: 26-12-2026. Build Development empaquetada, Ryzen 5 5500, RTX 4060 8 GB, 32 GB RAM.

## Coche propio, primera versión

Sustituye al provisional de Epic, con esqueleto y colisiones propios. Las ruedas pasan de 39 y 40 cm de radio a 34,5 cm; la relación final, los frenos y la altura del centro de masas se han reajustado para conservar las mismas fuerzas.

| Prueba | Coche provisional | Coche propio | Objetivo |
|---|---|---|---|
| `launch`: 0–100 km/h | 3,36 s | 3,42 s | 3,2–3,8 s |
| `launch`: 100–0 km/h | 31,6 m | 31,5 m | 30–36 m |
| `straight`: desvío a 200 km/h | 0,00 m | 0,00 m | < 1 m |
| `slalom`: balanceo a 80 km/h | 0,9° | 1,1° | no volcar |
| `slide`: sin control de tracción | 25,1°, se recupera en 1,35 s | 26,8°, se recupera en 1,52 s | recuperable |
| `traction`: con control de tracción | 2,3° | 2,5° | informativo |

Vuelta a Sevilla (`lap`) a 1920×1080 con resolución interna al 67 %, una medición:

| Medida | Fase 2, dos vueltas | Coche propio | Límite |
|---|---|---|---|
| fps medios | 107–110 | 92,1 | 60 |
| Fotograma, percentil 99 | 13,2 ms | 15,7 ms | 16,6 ms |
| GPU, percentil 99 | 8,0 ms | 7,8 ms | 14 ms |
| Hilo de juego, percentil 99 | 4,4 ms | 4,4 ms | 8 ms |
| Tirón máximo | 31–40 ms | 22 ms | 50 ms |

Las 4 ruedas siguen en el suelo toda la vuelta. El fotograma tarda más, pero no por la GPU ni por el hilo de juego. La causa está sin aclarar: durante la medición había otros procesos en marcha.

## Coche propio, versión detallada

Mismo coche, rehecho por piezas: carrocería, capó, maletero, cuatro puertas, interior, cristales, ruedas y pinzas van en mallas separadas. Todo es Nanite menos los cristales, que son transparentes.

| Dato | Valor |
|---|---|
| Largo × ancho × alto | 4,755 × 1,839 × 1,436 m |
| Batalla | 2,84 m |
| Radio y ancho de rueda | 33,2 y 24,8 cm |
| Triángulos del modelo | 1.941.153 |

El radio de rueda baja de 34,5 a 33,2 cm. La relación final y la altura del centro de masas se han reajustado, y se han repetido todas las pruebas.

| Prueba | Primera versión | Versión detallada | Objetivo |
|---|---|---|---|
| `launch`: 0–100 km/h | 3,42 s | 3,42 s | 3,2–3,8 s |
| `launch`: 100–0 km/h | 31,5 m | 31,5 m | 30–36 m |
| `straight`: desvío a 200 km/h | 0,00 m | 0,00 m | < 1 m |
| `slalom`: balanceo a 80 km/h | 1,1° | 1,1°, 4 ruedas en el suelo | no volcar |
| `slide`: sin control de tracción | 26,8°, se recupera en 1,52 s | 26,8°, se recupera en 1,53 s | recuperable |
| `traction`: con control de tracción | 2,5° | 2,5° | informativo |

Estas cinco pruebas se han pasado en el editor en modo juego, sin gráficos y a paso fijo de 60 Hz. La vuelta a Sevilla (`lap`) sí es de la build empaquetada, una medición:

| Medida | Primera versión | Versión detallada | Límite |
|---|---|---|---|
| fps medios | 92,1 | 105,1 | 60 |
| Fotograma, percentil 99 | 15,7 ms | 12,8 ms | 16,6 ms |
| GPU, percentil 99 | 7,8 ms | 8,4 ms | 14 ms |
| Hilo de juego, percentil 99 | 4,4 ms | 4,2 ms | 8 ms |
| Tirón máximo | 22 ms | 21 ms | 50 ms |
| VRAM del juego | sin medir | 3,3 GB | 6,5 GB |
| RAM al terminar | sin medir | 1,6 GB | 12 GB |

El percentil 99 de la GPU sube 0,6 ms. Los fps suben aunque el modelo pesa más, probablemente porque la medición anterior se hizo con otros procesos en marcha. Las dos no son del todo comparables.
