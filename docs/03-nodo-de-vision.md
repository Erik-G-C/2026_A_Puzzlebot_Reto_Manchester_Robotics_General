# 03 · Nodo de visión (`line_detecto.py`)

[← README](../README.md) · Anterior: [02](02-arquitectura-del-sistema.md) · Siguiente: [04 Nodos YOLO](04-nodos-yolo-pc.md)

Archivo: [`src/jetson/line_detecto.py`](../src/jetson/line_detecto.py) · Nodo: `vision_node` · Se ejecuta en la Jetson Nano.

## Responsabilidades

1. Seguir la línea negra de la pista y publicar un error lateral normalizado en `/line_error`.
2. Recortar dos franjas laterales del cuadro y enviarlas comprimidas a la PC (semáforo a la izquierda, señales a la derecha).
3. Publicar una imagen de depuración a baja tasa.

![Flujo del seguidor de línea](../assets/diagramas/flujo_seguidor_de_linea.png)

## Geometría de las regiones de interés

Los valores salen directamente del código:

| Región | Origen | Tamaño | Uso |
|---|---|---|---|
| Cuadro de trabajo para la PC | Cuadro rotado 180° y reescalado | 640 × 480 | Base para las franjas laterales |
| Franja izquierda | Columnas 0–159, alto completo | 160 × 480 | Semáforo → `/video_source/semaforo/compressed` |
| Franja derecha | Columnas 480–639, alto completo | 160 × 480 | Señales → `/video_source/senales/compressed` |
| Cuadro del seguidor | Cuadro rotado y reescalado | 320 × 240 | Procesamiento local |
| ROI de la línea | Filas 120–239 del cuadro de 320 × 240 | 320 × 120 | Seguidor de línea |

Las franjas laterales abarcan **todo el alto** del cuadro (no solo la parte superior, como sugiere la redacción del reporte) y se solapan con las esquinas inferiores de la ROI de la línea.

La rotación de 180° se debe a la forma de montaje de la cámara (comentario del código).

![ROI de la línea con depuración](../assets/reporte/roi_linea_debug.png)

## Preprocesamiento

1. Brillo escalado × 0.85 (`convertScaleAbs`) para atenuar destellos.
2. Escala de grises y `GaussianBlur` 3 × 3.
3. Realce con un kernel 3 × 3 de centro 9 y vecinos −1.
4. `threshold` binario inverso con umbral 100: la línea oscura queda en blanco.
5. Apertura morfológica 3 × 3; se anulan 5 px en cada borde lateral.

El reporte y la presentación hablan de umbralización en escala de grises, no de segmentación HSV; el código coincide con eso.

## Seguimiento por ventanas

La ROI se divide en **6 ventanas de 20 px** exploradas de abajo hacia arriba. En cada una se buscan contornos de área mayor a 35 px y se elige el centroide (por momentos) más cercano a una posición de referencia, dentro de un límite lateral.

| Ventana | Referencia | Límite lateral (px) |
|---|---|---|
| 0 (base) | Último x válido (o el centro si se perdió más de 4 cuadros o hay intersección) | 65 |
| 1 | x de la ventana 0 | 55 |
| 2–5 | x previo + 0.75 × pendiente entre las dos ventanas anteriores | min(85, 50 + 7·i) |

Mecanismos de robustez presentes en el código:

- **Intersección:** si hay 3 o más contornos de área > 40 px en toda la máscara, la búsqueda parte del centro y el error final se mezcla con el anterior (0.85 anterior + 0.15 nuevo).
- **Recuperación en la base:** si la ventana 0 queda vacía, se busca un contorno a ±95 px del centro de la imagen.
- **Línea punteada:** en las ventanas 2–4, si no hay contorno se crea un punto virtual con 0.5 × la pendiente previa.
- **Pérdida total:** si no hay puntos y el último error era mayor a 0.25 en valor absoluto, se mantiene; si no, se amortigua × 0.85 por cuadro y la referencia tiende al centro.

## Cálculo del error

Promedio ponderado de las coordenadas x de los puntos con pesos 1, 2, …, n (más peso a las ventanas lejanas, para anticipar curvas):

```text
error = (x_prom − 160) / 160            # rango aproximado [−1, 1]
si |error| > 0.15 (y no hay intersección): error ← clip(1.15 · error, −1, 1)
```

La presentación menciona «túneles» `x1_tunel`/`x2_tunel` y un recuadro «TÚNEL» en la imagen de depuración; esos nombres **no aparecen** en el archivo del repositorio, donde el equivalente es el límite lateral alrededor de la referencia (véase [08](08-discrepancias-y-trazabilidad.md)).

## Salidas y reducción de ancho de banda

| Salida | Condición | Detalle |
|---|---|---|
| `/line_error` | Cada cuadro procesado | `Float32` |
| `/video_source/semaforo/compressed` y `/senales/compressed` | `frame_counter % 10 == 0` | JPEG calidad 70 |
| `/vision_debug/compressed` | `frame_counter % 6 == 0` | JPEG calidad 60, ROI con superposición |

## Concurrencia

El suscriptor de imagen usa un `MutuallyExclusiveCallbackGroup` y `main()` crea un `MultiThreadedExecutor` de 2 hilos. En este archivo solo existe un callback de imagen, por lo que el beneficio práctico es permitir que otros callbacks del nodo (no hay otros) no se bloqueen entre sí; el grupo no incluye al controlador, que corre en un proceso aparte.

## Observaciones de código (hechos y riesgos)

- **Hecho:** todo el cuerpo del callback está dentro de `try … except Exception: pass`; cualquier error de OpenCV o de conversión se descarta sin registro.
- **Riesgo (inferencia):** si el callback falla de forma sostenida, `/line_error` deja de publicarse sin avisar; el controlador no detecta esa ausencia (véase [05](05-controlador-y-maquina-de-estados.md)).
- **Hecho:** el cuadro se recorta con `frame[120:240, 0:320]` y se vuelve a copiar para depuración en cada ciclo, además de imágenes JPEG; el costo por cuadro no se midió en este repositorio.
