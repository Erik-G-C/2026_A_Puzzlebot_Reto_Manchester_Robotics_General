# 06 · Entrenamiento de los modelos y resultados

[← README](../README.md) · Anterior: [05](05-controlador-y-maquina-de-estados.md) · Siguiente: [07 Puesta en marcha](07-puesta-en-marcha.md)

Este documento separa lo **observado en las figuras, capturas y archivos de entrenamiento** de lo que solo **afirma el texto** del reporte. Los notebooks, los pesos y los historiales están en [`training/`](../training/README.md); los datasets **no** están en el repositorio y ya no se pueden descargar de Roboflow.

## Modelos

| Modelo | Arquitectura | Archivo de pesos | Clases |
|---|---|---|---|
| Señales | YOLOv8 Nano (Ultralytics) | `best-mix-dataset.pt` | construction, forward, give_way, left_turn, right_turn, roundabout, stop |
| Semáforo | YOLOv8 Nano (Ultralytics) | `best_semaforo.pt` | amarillo, rojo, verde |

Se separaron en dos modelos para evitar falsos positivos cruzados entre luces de colores y señales circulares (argumento del reporte).

## Configuración declarada

| Parámetro | Valor | Fuente |
|---|---|---|
| Épocas | 100 (las tres corridas las completaron) | Notebooks, `train_args` de los `best.pt` y `results.csv` |
| Tamaño de lote | **32** (el reporte y la presentación dicen 64) | `train_args` de los `best.pt` y notebooks |
| Optimizador y tasa de aprendizaje | AdamW, `lr0 = 0.001`, `lrf = 0.0001` | Notebooks y `train_args` |
| Paciencia de parada temprana | 20 épocas; no se activó | Notebooks y `results.csv` |
| Entorno | Señales: NVIDIA A100-SXM4-40GB. Semáforo: Tesla T4 | Salida de la celda 3 de cada notebook |
| Aumento de datos y etiquetado | Roboflow (aumento) y aumento en línea de Ultralytics | Notebooks |
| Pérdidas | BCE (clasificación), CIoU y DFL (caja) | Reporte (valores por defecto de YOLOv8) |
| Tamaño del dataset | Señales: 33,988 imágenes (31,374 / 1,307 / 1,307). Semáforo: 10,825 (10,392 / 217 / 216) | Conteo impreso por los notebooks |

![Especificaciones de entrenamiento](../assets/presentacion/especificaciones_entrenamiento.png)

Los enlaces a los datasets, a los ZIP de entrenamiento y al ZIP de códigos están en la última página del reporte (Google Drive). Según el autor, uno contiene los datasets (ya aumentados), otro las corridas de entrenamiento y los notebooks (ya incluidos en [`training/`](../training/README.md)) y otro los mismos códigos de `src/`. Esos enlaces no se pudieron verificar desde aquí.

Con los metadatos de Roboflow se calculó que los datasets tenían unas **13,072** imágenes originales (señales) y **2,165** (semáforo) antes del aumento ×3 y ×6, repartidas 80/10/10; el de señales mezcla imágenes propias con las de otros equipos (según el autor). Detalle y supuestos en [`training/README.md`](../training/README.md#datasets-roboflow).

Detalle de corridas, protocolo de evaluación y AP50 por clase: [`training/README.md`](../training/README.md).

<p align="center"><img src="../assets/reporte/mosaico_entrenamiento.jpg" alt="Mosaico de lote de entrenamiento" width="520"></p>

## Métricas finales (capturas de consola, `best.pt`)

| Métrica | Señales | Semáforo |
|---|---:|---:|
| Precision | 0.9636 | 0.9989 |
| Recall | 0.9978 | 1.0000 |
| F1 | 0.9804 | 0.9994 |
| mAP50 | 0.9800 | 0.9950 |
| mAP50-95 | 0.8006 | 0.7839 |

![Métricas YOLO](../assets/diagramas/metricas_yolo.png)

Capturas originales: [señales](../assets/reporte/metricas_senales.png) · [semáforo](../assets/reporte/metricas_semaforo.png). Los notebooks muestran que se calcularon sobre la partición **de validación** (`valid`): 1,307 imágenes con 1,263 instancias para señales y 217 imágenes con 217 instancias para el semáforo, que coinciden con los totales de las matrices de confusión. La partición de prueba (1,307 y 216 imágenes) **no se usó** para reportar métricas, y `best.pt` se escogió con la misma partición de validación.

## Matrices de confusión

![Matriz de confusión de señales](../assets/reporte/matriz_confusion_senales.png)

Lectura (según los ejes rotulados «Predicted» en filas y «True» en columnas):

| Clase | Aciertos | Predicciones sobre fondo |
|---|---:|---:|
| construction | 197 | 2 |
| forward | 209 | 34 |
| give_way | 160 | 3 |
| left_turn | 173 | 28 |
| right_turn | 192 | 12 |
| roundabout | 163 | 39 |
| stop | 169 | 7 |
| **Total** | **1,263** | **125** |

- **Observado:** no hay confusión entre clases (todos los ceros fuera de la diagonal, salvo la columna de fondo); la fila de fondo es cero, es decir, no se registran objetos omitidos.
- **Observado:** los errores son predicciones donde no había objeto, concentradas en `roundabout`, `forward` y `left_turn`.
- **Inferencia:** como `left_turn` y `right_turn` activan una maniobra en lazo abierto de 2.65 s, una predicción espuria de giro tiene más consecuencia que una de otra clase; el filtro de 138 px mitiga ese riesgo sin eliminarlo.

![Matriz de confusión del semáforo](../assets/reporte/matriz_confusion_semaforo.png)

Semáforo: 70 (amarillo), 88 (rojo) y 59 (verde) aciertos, sin errores.

## Curvas

<p align="center">
  <img src="../assets/reporte/curva_f1.png" width="32%" alt="Curva F1-confianza">
  <img src="../assets/reporte/curva_precision_confianza.png" width="32%" alt="Curva precisión-confianza">
  <img src="../assets/reporte/curva_precision_recall.png" width="32%" alt="Curva precisión-recall">
</p>

| Curva (señales) | Valor leído en la leyenda |
|---|---|
| F1 de todas las clases | 1.00 con confianza 0.781 |
| Precisión de todas las clases | 1.00 con confianza 0.954 |
| Precisión-recall | mAP@0.5 = 0.995 en cada clase y en total |

La curva precisión-recall es un cuadrado perfecto con 0.995 en cada clase de señales. **Observado:** esos valores no pueden provenir de la misma evaluación que la celda 9 del notebook guardado, donde el AP50 por clase va de 0.9674 (`forward`) a 0.9949 (`construction`) y el mAP50 global es 0.9800; tampoco coinciden con los `results.csv` (mejor mAP50 = 0.9800). **Inferencia:** las curvas del reporte vienen de otra ejecución de validación (otro modelo, partición o momento); los archivos no permiten identificarla. El nombre `best-mix-dataset.pt` es coherente con lo que indica el autor (dataset propio fusionado con el de otros equipos) y, también según el autor, el archivo vendría de la corrida `run_20260605_1958`; eso no explica por sí solo la diferencia con las curvas del reporte y los archivos no permiten confirmar ninguna de las dos cosas.

![Curvas de pérdida](../assets/reporte/curvas_perdida.png)

## Cifras que solo aparecen en el texto del reporte

Estas afirmaciones **no** se pudieron contrastar con figuras del repositorio:

| Afirmación | Observación |
|---|---|
| mAP@0.5 global de 0.962 | No coincide con 0.9800 ni con 0.9950 (véase [08](08-discrepancias-y-trazabilidad.md)). |
| Latencia pura de inferencia de 4.2 ms (238 FPS) | Sin registro en el repositorio. |
| Frenado a 18 cm de la línea de parada y respuesta < 8 ms | Sin registro en el repositorio. |
| Latencia de red < 1.5 ms | Sin registro en el repositorio. |
| Estabilización de las pérdidas desde la época 75 | En los `results.csv` las pérdidas de entrenamiento siguen bajando hasta la época 100 y el mAP50-95 de validación alcanza el 98 % de su máximo en la época 30 (señales) y 21 (semáforo). La afirmación no se sostiene tal cual; véase la figura de curvas de [`training/README.md`](../training/README.md). |

## Curvas leídas de los CSV

![Curvas de entrenamiento](../assets/diagramas/curvas_entrenamiento_csv.png)

## Video

El reporte enlaza un video de presentación para Manchester y un video corto del recorrido en pista (el mismo enlace aparece en la última diapositiva). Los enlaces están en [`reports/`](../reports/README.md).
