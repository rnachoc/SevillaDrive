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

## Betis, Puente de Triana y mejora visual

Mapa con 1.049 mallas y 81.699 piezas colocadas, 6.558 árboles según el inventario municipal y 1.028 volúmenes con fachada propia. Dos vueltas seguidas de la build empaquetada a 1920×1080, con TSR al 67 %, el 27-12-2026.

| Medida | Antes, coche detallado | Vuelta 1 | Vuelta 2 | Límite |
|---|---|---|---|---|
| fps medios | 105,1 | 78,7 | 78,6 | 60 |
| Fotograma, percentil 99 | 12,8 ms | 14,8 ms | 14,9 ms | 16,6 ms |
| GPU, percentil 99 | 8,4 ms | 13,6 ms | 13,7 ms | 14 ms |
| Hilo de juego, percentil 99 | 4,2 ms | 3,0 ms | 2,9 ms | 8 ms |
| Tirón máximo | 21 ms | 18 ms | 18 ms | 50 ms |
| VRAM del juego | 3,3 GB | 4,2 GB | 4,2 GB | 6,5 GB |
| RAM al terminar | 1,6 GB | 2,1 GB | 2,1 GB | 12 GB |

- La GPU queda a 0,3 ms del límite. Lo siguiente que se añada en esa zona tiene que salir de otro sitio.
- La primera vuelta después de empaquetar tuvo un fotograma de 83 ms con el coche aún parado. No se repite en los arranques siguientes.
- La vuelta se completa sin choques: 2,29 km en 152 s. Cuatro ruedas en el suelo salvo un instante (0,05–0,07 s) en algunas vueltas: el piloto automático se cierra en la primera curva y roza el bordillo de 10 cm. No hay más golpes en el resto del recorrido.
- Las copas de los árboles se han visto completas entre 15 y 76 km/h. No se ha probado a más velocidad.
- El paquete final, con los créditos corregidos, repite los valores: 78,6 fps, percentil 99 de 14,8 ms y GPU en 13,6 ms.
- El coche no ha cambiado, así que no se han repetido las pruebas de pista.

Comparativas con las mismas cámaras, sacadas del editor: [fachadas](../capturas/antes-despues-fachadas.jpg), [vegetación y aceras](../capturas/antes-despues-vegetacion.jpg) y [río y puente](../capturas/antes-despues-rio.jpg).

## Fase 3.1: fidelidad, comercios y mobiliario

Mapa con 1.058 mallas y 87.216 piezas colocadas. Tres vueltas seguidas de la build empaquetada, el 28-12-2026, con el mismo equipo, resolución, ajustes y recorrido que las anteriores.

| Medida | Antes | Vuelta 1 | Vuelta 2 | Vuelta 3 | Límite |
|---|---|---|---|---|---|
| fps medios | 78,6 | 81,4 | 81,2 | 81,7 | 60 |
| fps, 1 % más lento | sin medir | 66,9 | 66,9 | 67,7 | 45 |
| Peor fotograma | 18 ms | 20,0 ms | 18,7 ms | 17,8 ms | 50 ms |
| Fotograma, percentil 99 | 14,8 ms | 14,6 ms | 14,6 ms | 14,4 ms | 16,6 ms |
| GPU, media | 12,0 ms | 11,6 ms | 11,6 ms | 11,6 ms | – |
| GPU, percentil 99 | 13,6 ms | 13,2 ms | 13,2 ms | 13,1 ms | 14 ms |
| Hilo de juego, percentil 99 | 3,0 ms | 3,2 ms | 3,2 ms | 3,1 ms | 8 ms |
| Uso medio de GPU | sin medir | 94 % | 94 % | 94 % | – |
| Uso medio de CPU del juego | sin medir | 36 % | 36 % | 35 % | – |
| VRAM del juego | 4,2 GB | 4,2 GB | 4,2 GB | 4,2 GB | 6,5 GB |
| RAM al terminar | 2,1 GB | 2,1 GB | 2,1 GB | 2,1 GB | 12 GB |
| Carga hasta ver el coche | sin medir | 4,7 s | 4,6 s | 4,6 s | – |

- «1 % más lento» es la media del 1 % de fotogramas peores.
- Con los comercios nuevos y sin recortar, la GPU se pasaba: 14,15 ms de percentil 99 y 75,8 fps. Se ha compensado dejando los interiores de los comercios fuera de las sombras y del trazado de rayos, porque ya llevan la luz calculada, y con la rejilla de la niebla a 16 píxeles en vez de 8.
- La primera vuelta de aquel paquete, con otros programas ocupando 3 GB de VRAM, tuvo un fotograma de 140 ms. No se repite en las siete vueltas posteriores.
- Zonas más cargadas: calle Betis entre los metros 290 y 385 (GPU 12,5 ms de media, 13,7 de máximo) y Paseo de Colón entre 1.567 y 1.758 (12,4 ms de media). Un solo fotograma pasa de 14 ms de GPU: 14,2 ms en Colón, en la vuelta 1.
- El peor fotograma cae en calle Betis en las tres vueltas y equivale a 50 fps.

### Coche

No se ha tocado. Pruebas de pista repetidas en el editor en modo juego, sin gráficos y a 60 Hz:

| Prueba | Resultado | Versión anterior |
|---|---|---|
| `launch`: 0–100 y 100–0 km/h | 3,42 s y 31,5 m | igual |
| `straight`: desvío a 200 km/h | 0,00 m | igual |
| `slalom`: balanceo a 80 km/h | 1,1°, 4 ruedas en el suelo | igual |
| `slide`: sin control de tracción | 26,8°, se recupera en 1,53 s | igual |
| `traction`: con control de tracción | 2,5° | igual |
| `lap`: vuelta a Sevilla | 2,29 km en 152 s, desvío máximo de 3,2 m | igual |

- En dos de las tres vueltas las cuatro ruedas no se separan del suelo; en la otra, una se levanta 0,05 s al arrancar girando, a 17 km/h. No se ha buscado la causa.
- Choque: lanzado recto a 93 km/h dentro del mapa, el coche se para contra el obstáculo sin atravesarlo ni volcar.
- Cámara, sombras y reflejos revisados en diez puntos de la vuelta. El mando sigue sin probarse.
