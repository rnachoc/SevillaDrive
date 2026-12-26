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
