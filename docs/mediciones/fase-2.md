# Fase 2. Mediciones

Fecha: 26-12-2026. Build Development empaquetada, Ryzen 5 5500, RTX 4060 8 GB, 32 GB RAM.
El mapa se genera con `Tools/unreal/build_sevilla.ps1`: 400 mallas, 19.225 volúmenes de edificios y un circuito de 2.288 m.

## Criterios

| Criterio | Resultado | Estado |
|---|---|---|
| 1. Vuelta completa conducible | 2 de 2 vueltas del piloto automático en la build final, 2,29 km en 151 s | Cumple |
| 2. Error ≤ 1 m en 10 puntos | Edificios y puentes sí; muelles y algunos bordillos no | Parcial |
| 3. Sin saltos a 60 km/h | Las 4 ruedas en el suelo toda la vuelta; balanceo máximo de 1,8° | Cumple |
| 4. Un comando y mismo resultado | Datos idénticos byte a byte entre dos generaciones | Cumple |
| 5. 60 fps en toda la vuelta | 107–110 fps, percentil 99 de 13,2 ms | Cumple |
| 6. Créditos con las atribuciones | Tecla H, y aviso de OpenStreetMap visible al conducir | Cumple |

El criterio 4 se ha comprobado en los datos que lee Unreal, no en los `.uasset`.

## Vuelta

Prueba `-DrivingTest=lap`: sigue el eje de la calzada a 60 km/h y frena en las curvas. Velocidad máxima, 63 km/h. Desvío máximo respecto al eje, 3,0 m.

A 1920×1080 con resolución interna al 67 %:

| Medida | Vuelta 1 | Vuelta 2 | Límite |
|---|---|---|---|
| fps medios | 110,5 | 107,0 | 60 |
| Fotograma, percentil 99 | 13,2 ms | 13,1 ms | 16,6 ms |
| GPU, percentil 99 | 8,0 ms | 7,9 ms | 14 ms |
| Hilo de juego, percentil 99 | 4,4 ms | 4,3 ms | 8 ms |
| Tirón máximo | 40 ms | 31 ms | 50 ms |
| RAM al terminar | 1,6 GB | 1,6 GB | 12 GB |

VRAM: 4,6 GB en toda la tarjeta y 1,3 GB con el juego cerrado; unos 3,3 GB del juego.

Un intento anterior en tiempo real se salió de la calle: el registro muestra gas y dirección que no mandaba el piloto automático, y había un mando conectado. Ahora las pruebas desactivan los controles del jugador.

Las pruebas `launch`, `straight`, `slalom`, `slide` y `traction` dan lo mismo que en la fase 1.

Tras aceptar la fase se corrigieron las ruedas visuales, que estaban tumbadas. La física no las usa: la vuelta y las cinco pruebas de la pista repiten los mismos resultados.

## Precisión

Desfase frente a la ortofoto PNOA de junio de 2025, a 25 cm por píxel. Los puntos se eligieron al medir, no antes.

| Elemento | Medidas | Desfase |
|---|---|---|
| Edificios junto al circuito | 8 | 0–0,35 m |
| Bordes de los puentes de Triana y San Telmo | 8 | 0,12–0,62 m |
| Eje de la ruta frente a la línea pintada | 8 | 0,13–1,25 m; 3 pasan de 1 m |
| Muelles | 6 | 0,75–2,75 m; 4 pasan de 1 m |
| Bordillos | 5 | 0,4–3,4 m; 2 pasan de 1 m |

- El eje de OSM no tiene por qué coincidir con la línea pintada, así que esa medida es orientativa.
- Los muelles heredan la orilla dibujada en OSM.
- Los bordillos salen del ancho estimado por número de carriles. El peor es el interior de la glorieta de Plaza de Cuba.

## Limitaciones

- La altura de los tableros es la recta entre los extremos del puente, no una medida.
- Los edificios son volúmenes de 3,2 m por planta. No hay árboles, aceras elevadas ni mobiliario.
- La calle Betis se recorre de Plaza de Cuba a Altozano, como pide el circuito; en la realidad el sentido es el contrario.
- El río no tiene agua física: el coche cae y reaparece en la salida.
