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
