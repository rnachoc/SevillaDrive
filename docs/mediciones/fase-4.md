# Fase 4. Mediciones

## Diferencias de las comparativas

Mapa con 1.058 mallas y 87.241 piezas colocadas. Cuatro vueltas completas de la build empaquetada, el 28-12-2026, con el mismo equipo, resolución, ajustes y recorrido que en la fase 3.1.

| Medida | Fase 3.1 | Vuelta 1 | Vuelta 2 | Vuelta 3 | Vuelta 4 | Límite |
|---|---|---|---|---|---|---|
| fps medios | 81,4 | 75,3 | 75,4 | 79,7 | 78,4 | 60 |
| fps, 1 % más lento | 66,9 | **43,7** | **42,2** | 59,1 | 46,7 | 45 |
| Peor fotograma | 20 ms | 38 ms | **120 ms** | 24 ms | 34 ms | 50 ms |
| Fotograma, percentil 99 | 14,6 ms | **18,8 ms** | **19,2 ms** | 15,8 ms | **18,3 ms** | 16,6 ms |
| GPU, media | 11,6 ms | 12,4 ms | 12,2 ms | 11,8 ms | 11,8 ms | – |
| GPU, percentil 99 | 13,2 ms | **14,8 ms** | **14,7 ms** | 13,7 ms | 13,8 ms | 14 ms |
| Hilo de juego, percentil 99 | 3,2 ms | 3,8 ms | 3,7 ms | 3,7 ms | 3,9 ms | 8 ms |
| Tiempo sin las cuatro ruedas en el suelo | 0,05 s en una de tres | 0 s | 0 s | 0 s | 0,08 s | – |

En negrita, lo que no cumple su límite.

- **El rendimiento no está cerrado.** La media de fps se cumple en las cuatro vueltas, pero solo la tercera cumple todos los límites.
- Coste de los cambios: unos 0,6 ms de GPU en el Paseo de Colón, donde han crecido los árboles, según las vueltas 3 y 4. En los primeros 12 s y entre los segundos 48 y 60 la diferencia es de 0,2 ms o menos.
- Los fotogramas de más de 20 ms (68, 69, 3 y 53 por vuelta) caen en sitios distintos cada vez, y en tres de las cuatro vueltas su tiempo de GPU es normal, de 12 a 13 ms. En la fase 3.1 no hubo ninguno. No se ha encontrado la causa.
- En la vuelta 4 se registró el uso de GPU por programa: durante la vuelta solo aparece el juego.
- Una quinta vuelta se cortó al cerrarse la aplicación y no se cuenta.

## Fachadas de Betis sur

Diecisiete fincas estimadas pasan a tener foto: Betis 43 a 46, 56 y 58 a 68, y la que hace esquina con Plaza de Cuba. Las fincas de Betis en primera línea sin foto bajan de 29 a 12. En once de ellas la foto es aérea, de 2005, y no enseña la planta baja, que sigue contando como estimada.

![Betis 60 y 59, y Betis 46 a 43](../capturas/betis-sur.jpg)

Mapa con 1.059 mallas y 87.274 piezas. Dos vueltas completas de la build empaquetada, el 28-12-2026.

| Medida | Primer arranque del paquete | Segunda vuelta | Límite |
|---|---|---|---|
| fps medios | 73,1 | 78,1 | 60 |
| fps, 1 % más lento | **25,3** | 49,8 | 45 |
| Peor fotograma | **170 ms** | 41 ms | 50 ms |
| Fotograma, percentil 99 | **25,0 ms** | **16,9 ms** | 16,6 ms |
| GPU, media | 12,2 ms | 12,0 ms | – |
| GPU, percentil 99 | **14,1 ms** | **15,2 ms** | 14 ms |
| Hilo de juego, percentil 99 | 5,3 ms | 3,5 ms | 8 ms |
| Tiempo sin las cuatro ruedas en el suelo | 0 s | 0,05 s | – |

- Las fachadas no añaden un coste medible: la GPU media está entre las de las cuatro vueltas anteriores.
- El primer arranque tras empaquetar da 19 fotogramas de más de 50 ms, todos en los primeros 13 s y con tiempo de GPU normal. En la segunda vuelta no hay ninguno. Encaja con la preparación de sombreadores, pero no se ha comprobado.
- El rendimiento sigue sin cerrarse: ninguna de las dos vueltas cumple todos los límites.
