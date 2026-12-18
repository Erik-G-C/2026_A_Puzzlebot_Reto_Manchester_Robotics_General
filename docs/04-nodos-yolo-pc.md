# 04 · Nodos YOLO en la PC

[← README](../README.md) · Anterior: [03](03-nodo-de-vision.md) · Siguiente: [05 Controlador](05-controlador-y-maquina-de-estados.md)

Archivos: [`yolo_pc_node.py`](../src/pc/yolo_pc_node.py) (señales) y [`yolo_semaforo_node.py`](../src/pc/yolo_semaforo_node.py) (semáforo). Son casi idénticos; cambian el modelo, el tópico de entrada y el de salida.

| | `yolo_pc_node` | `yolo_semaforo_node` |
|---|---|---|
| Pesos | `best-mix-dataset.pt` | `best_semaforo.pt` |
| Entrada | `video_source/senales/compressed` | `/video_source/semaforo/compressed` |
| Salida de decisión | `/senal_detectada` | `/semaforo_detectado` |
| Salida de depuración | `/yolo_debug/compressed` | `/yolo_semaforo_debug/compressed` |
| Clases (según figuras) | construction, forward, give_way, left_turn, right_turn, roundabout, stop | amarillo, rojo, verde |

La ruta de los pesos está escrita en el código con un directorio personal; en esta copia se reemplazó por `/home/<usuario>/Downloads/` y debe adaptarse (véase [07](07-puesta-en-marcha.md) y [provenance](../provenance/README.md)).

## Flujo de cada nodo

1. **Recepción.** El callback de imagen solo convierte el JPEG a BGR y lo guarda en `latest_frame`; no ejecuta YOLO. Con BEST_EFFORT y profundidad 1 siempre se trabaja con el cuadro más reciente.
2. **Temporizador a 3 Hz** (`0.333 s`): copia el cuadro, ejecuta `model.predict(frame, conf=0.5, verbose=False)` y genera la imagen anotada con `results[0].plot()`.
3. **Filtro de distancia.** Se recorre cada caja y se acepta la **primera** con `y2 − y1 ≥ 138` px (`MIN_ALTO_BOX`). Una caja más pequeña se interpreta como señal lejana y se ignora.
4. **Publicación por cambio.** Solo se publica cuando la clase detectada cambia, y se publica `"ninguna"` una sola vez cuando deja de haber detección válida. Esto evita saturar la red, pero implica que el controlador depende de que ese mensaje único no se pierda (el QoS del tópico es fiable, profundidad 10).
5. **Depuración.** En cada ciclo se publica el cuadro anotado como JPEG.

## Parámetros observados

| Parámetro | Valor en el código |
|---|---|
| Confianza mínima | `conf=0.5` |
| Altura mínima de caja | 138 px (sobre una franja de 160 × 480) |
| Frecuencia | 3 Hz |
| Dispositivo | No se especifica; Ultralytics elige automáticamente (GPU si hay CUDA) |

La presentación afirma `conf = 0.75` en cuatro diapositivas; el código entregado usa 0.5. El reporte, por su parte, justifica 0.5 con la curva F1. Véase [08](08-discrepancias-y-trazabilidad.md).

## Observaciones de código

- **Hecho:** se acepta la primera caja que cumple la altura mínima, no la de mayor confianza ni la más grande. El orden de las cajas lo determina Ultralytics.
- **Hecho:** `import torch` no se usa explícitamente en ninguno de los dos archivos.
- **Hecho:** el cuerpo del temporizador está envuelto en `try … except Exception: pass`, como en el nodo de visión.
- **Inferencia:** el filtro de 138 px acota el riesgo de que una falsa detección lejana dispare un giro en lazo abierto o un alto, pero no lo elimina: la matriz de confusión de señales muestra 125 predicciones sobre fondo (véase [06](06-entrenamiento-y-resultados.md)).

## Latencia de inferencia declarada

El reporte indica una inferencia pura de **4.2 ms por cuadro (≈238 FPS)** en la GPU de la PC. El repositorio no contiene el registro de esa medición; además, el nodo ejecuta la inferencia solo a 3 Hz, así que esa cifra no es la frecuencia efectiva del sistema.
