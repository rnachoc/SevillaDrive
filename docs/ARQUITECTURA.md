# SevillaDrive: arquitectura y fases

## Estructura del repositorio

```
Liberty SVQ/
├── CLAUDE.md              decisiones, presupuesto y licencias
├── docs/                  este documento y mediciones por fase
├── SevillaDrive/          proyecto de Unreal (plantilla Vehicle, C++)
│   ├── Source/SevillaDrive/        módulo de juego
│   │   ├── Vehicle/                coche, ruedas, aerodinámica, ayudas, cámaras
│   │   ├── Core/                   GameMode
│   │   ├── Telemetry/              telemetría en pantalla y pruebas de conducción
│   │   └── Tests/                  tests de automatización
│   ├── Source/SevillaDriveEditor/  importador de datos (desde la fase 2)
│   └── Content/
├── Art/                   fuentes .blend y texturas (desde la fase 3)
└── Tools/
    ├── unreal/            generador de la pista de pruebas y del coche
    └── geo/               pipeline Python de datos (desde la fase 2)
        └── data/raw/      descargas originales, nunca en Git
```

## Capas

| Capa | Responsabilidad | Regla |
|---|---|---|
| Datos | Python descarga, recorta y limpia OSM, Catastro y PNOA | Sale un formato intermedio propio; Unreal no lee los originales |
| Importación | Módulo de editor que convierte los datos en mallas estáticas Nanite, y script que monta el mapa | Regenerable: no se edita a mano lo generado |
| Mundo | World Partition, PCG y piezas hechas a mano | Lo manual va en capas separadas de lo generado |
| Vehículo | C++ sobre Chaos Vehicles | No conoce el mapa: solo consulta la superficie bajo cada rueda |
| Juego | Tiempos, HUD, menús, guardado | Lee del vehículo; el vehículo no depende de ella |

Los parámetros del coche van en Data Assets, no en el código. Blueprint solo para enlazar assets y ajustar valores.

## Vehículo

- Base: Chaos Vehicles, partiendo de la plantilla de Epic.
- Lógica propia separada en funciones puras, para poder probarla sin abrir un mapa: curva de par, decisión de cambio, apoyo aerodinámico, ángulo del eje trasero.
- Los nombres de clases y parámetros de Chaos se comprueban en las cabeceras de 5.9 antes de usarlos.

Objetivos del coche (diseño propio, valores de partida):

| Magnitud | Valor |
|---|---|
| Masa | 1.450 kg, 40/60 delante/detrás |
| Motor | Atmosférico, unos 525 CV, corte a 9.000 rpm |
| Cambio | 7 marchas, doble embrague, automático y manual |
| Tracción | Trasera |
| Velocidad máxima | 290–300 km/h |

## Coordenadas

- Sistema de trabajo: ETRS89 / UTM 30N (EPSG:25830), en metros. Unreal usa centímetros.
- Origen local: E 234500, N 4141600, fijado en la fase 2 (`ORIGIN` en `Tools/geo/sevilla_geo/config.py`). En Unreal, X va al este e Y al sur.
- El meridiano 6° O, frontera entre los husos 29 y 30, pasa por la zona del circuito. Hay que leer el EPSG de cada descarga y reproyectar todo a 25830, sin darlo por supuesto.

## Mapa generado

- Comando único, con el editor cerrado: `Tools/unreal/build_sevilla.ps1`.
- El suelo son mallas propias y no un Landscape, porque los muros del río son verticales y los bordes de calle no siguen una rejilla.
- `ground.svq` y `circuit.json` salen de OSM y del MDT; `buildings.svq`, del Catastro y del MDT. No se recortan entre sí.
- La calle sigue el perfil de su eje, con una mediana de 20 m que quita los hoyos que dejan los muelles en el MDT de 5 m.
- El MDT no incluye los tableros: su altura es la recta entre los dos extremos del puente.

## Fases

No se empieza una fase sin el visto bueno de Nacho a la anterior.
Cada medición se hace en build Development independiente, no dentro del editor, y se guarda en `docs/mediciones/`.

### Fase 1. Coche en pista vacía

Alcance: proyecto, coche, pista plana con zona de aceleración, frenada, círculo y eslalon, cámara de persecución y de capó, teclado y mando, telemetría en pantalla. Malla provisional. Sin ciudad, sonido ni daños.

Aceptación:
1. Compila sin errores ni avisos en el código propio.
2. Tests de automatización en verde.
3. 60 fps estables a 1080p: percentil 99 ≤ 16,6 ms durante 3 minutos de conducción.
4. 0–100 km/h en 3,2–3,8 s; 100–0 km/h en 30–36 m.
5. En línea recta a 200 km/h sin tocar la dirección, desvío < 1 m en 200 m.
6. En eslalon a 80 km/h no vuelca; el derrape por exceso de gas se puede corregir.
7. Diez minutos sin caídas, sin atravesar el suelo y sin errores en el log.
8. Nacho lo conduce y da el visto bueno a las sensaciones.

### Fase 2. Blockout del circuito

Alcance: pipeline de datos, terreno, río, calles, puentes y volúmenes de edificios, sin texturas.

Aceptación:
1. Vuelta completa conducible: Plaza de Cuba, Betis, Altozano, Puente de Triana, Paseo de Colón, Torre del Oro, Puente de San Telmo y Plaza de Cuba.
2. Error de posición ≤ 1 m en 10 puntos de control frente a la ortofoto.
3. Sin escalones ni huecos que hagan saltar el coche a 60 km/h.
4. Regenerar el mapa desde los datos es un solo comando y da el mismo resultado.
5. 60 fps en toda la vuelta.
6. Pantalla de créditos con las atribuciones.

### Fase 3. Tramo bonito

Alcance: primero, el coche propio, modelado en Blender a partir de las imágenes de Nacho; después, calle Betis y Puente de Triana con calidad final a una hora fija.

Aceptación:
1. Diez capturas comparadas con fotos reales de licencia libre, aprobadas por Nacho.
2. Dentro del presupuesto de CLAUDE.md; mínimo 45 fps y objetivo 60.
3. VRAM del juego ≤ 6,5 GB.
4. Ninguna marca real visible.
5. El coche propio sustituye al provisional de Epic: ruedas alineadas, sin nombres ni logos de marcas en lo publicado, y las pruebas de conducción siguen dentro de sus objetivos.

Es el punto de decisión: si el resultado no convence o no cabe en el presupuesto, se ajusta el nivel gráfico antes de seguir.

### Fase 4. Circuito completo

Alcance: resto de fachadas, monumentos y vegetación, con atardecer fijo. Sin ciclo de día y noche, por decisión de Nacho.

Aceptación: calidad de la fase 3 en toda la vuelta; mínimo 45 fps; sin tirones > 50 ms por carga de zonas.

### Fase 5. Vida

Alcance: tráfico, peatones y sonido.

Aceptación: 30 minutos sin bloqueos permanentes de tráfico; los coches respetan semáforos; los peatones esquivan el coche; mínimo 45 fps con la densidad elegida.

### Fase 6. Juego

Alcance: contrarreloj con fantasma, menú, HUD, opciones y guardado.

Aceptación: jugar, cerrar y volver a abrir conserva tiempos y opciones; error del cronómetro ≤ 10 ms; todo manejable con mando; build empaquetada que arranca sin el editor.

### Fase 7. Ampliación

Alcance: más Triana, Los Remedios y Centro, zona a zona.

Aceptación: cada zona nueva cumple los criterios de las fases 2 a 5 sin empeorar los fps del circuito.

## Riesgos

| Riesgo | Medida |
|---|---|
| 8 GB de VRAM | Medir desde la fase 1; decidir nivel gráfico en la fase 3 |
| Poco disco libre (107 GB el 25-12-2026, con el motor sin instalar) | Instalar el motor sin plataformas extra ni símbolos; recortar los datos a la zona |
| MCP de Unreal experimental | Commit antes de cada cambio grande hecho por MCP |
| Alturas de puentes, que el terreno no recoge bien | Puentes modelados aparte, no sacados del terreno |
