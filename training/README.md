# Entrenamiento de los modelos YOLO

[← README](../README.md) · Interpretación de resultados: [docs/06](../docs/06-entrenamiento-y-resultados.md)

Esta carpeta contiene los notebooks de Google Colab, los pesos y los historiales de los dos modelos YOLOv8 Nano usados en el robot. Todo lo que se afirma aquí se leyó de los archivos incluidos (CSV, notebooks, metadatos de los `.pt`); lo que proviene del autor del repositorio se marca como **«según el autor»** y lo que es una deducción mía, como **inferencia**.

## Contenido

```text
training/
├── notebooks/
│   ├── Entrenamiento_Senales_Colab.ipynb        # señales, 7 clases
│   └── Entrenamiento_Semaforo_Colab.ipynb       # semáforo, 3 clases
├── metadatos_roboflow/                          # README y data.yaml de ambos datasets (preprocesado y aumento)
├── captura/                                     # scripts para capturar imágenes / extraer fotogramas de video
├── senales/
│   ├── best.onnx                                # exportación del último notebook ejecutado
│   ├── run_20260602_0344/                       # corrida A: best.pt, last.pt, results.csv, historial_epocas.csv
│   └── run_20260605_1958/                       # corrida B: ídem (es la que muestra el notebook guardado)
└── semaforo/
    ├── best.onnx
    └── run_20260605_2146/                       # best.pt, last.pt, results.csv, historial_epocas.csv
```

Los nombres de carpeta `run_AAAAMMDD_HHMM` son la marca de tiempo con que el notebook copió cada corrida a Google Drive (celda 11).

## Corridas

| Corrida | Modelo | GPU (salida del notebook) | Épocas | Mejor época | Precision | Recall | mAP50 | mAP50-95 | Duración (suma de `historial_epocas.csv`) |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| `senales/run_20260602_0344` | Señales | — | 100 | 92 | 0.9636 | 0.9977 | 0.9800 | 0.8008 | 178 min |
| `senales/run_20260605_1958` ★ | Señales | NVIDIA A100-SXM4-40GB | 100 | 92 | 0.9636 | 0.9977 | 0.9800 | 0.8008 | 176 min |
| `semaforo/run_20260605_2146` | Semáforo | Tesla T4 | 100 | 99 | 0.9988 | 1.0000 | 0.9950 | 0.7852 | 278 min |

★ Corrida que, **según el autor** (de memoria), es la más reciente y la usada en el robot como `best-mix-dataset.pt`. Coincide con ser la más reciente por marca de tiempo y con la que guarda el notebook; los archivos no lo prueban.

Valores de la mejor época tomados de `results.csv` (mejor época = máximo de 0.1·mAP50 + 0.9·mAP50-95, la misma fitness de Ultralytics). Los valores de la validación final con `best.pt` (celda 9 de cada notebook) son los que cita el reporte: señales P 0.9636 · R 0.9978 · mAP50 0.9800 · mAP50-95 0.8006; semáforo P 0.9989 · R 1.0000 · mAP50 0.9950 · mAP50-95 0.7839.

![Curvas de entrenamiento](../assets/diagramas/curvas_entrenamiento_csv.png)

**Observaciones**

- Las dos corridas de señales tienen métricas idénticas en la mejor época y curvas casi superpuestas (`seed=0` en ambas). No consta en los archivos por qué hay dos; el autor recuerda que la usada fue `run_20260605_1958`.
- Ninguna corrida activó la parada temprana: las tres completaron las 100 épocas (`patience=20`).
- Los `results.csv` de las dos corridas de señales difieren en bytes, pero no en las métricas de la mejor época.
- El mAP50-95 de validación alcanza el 98 % de su máximo en la época 30 (señales) y 21 (semáforo). Las pérdidas de entrenamiento siguen bajando hasta la época 100; el escalón visible hacia la época 91 coincide con el valor por defecto de Ultralytics (`close_mosaic=10`) — **inferencia**, el argumento no se registró en el notebook.
- La carpeta del semáforo se llama `senales_model_…` en el original porque el notebook reutilizó el mismo nombre de proyecto.

## Configuración registrada

Lectura de `train_args` dentro de cada `best.pt` (Ultralytics 8.4.60) y de la celda de entrenamiento:

| Parámetro | Valor |
|---|---|
| Modelo base | `yolov8n.pt` (Transfer Learning) |
| Épocas / paciencia | 100 / 20 |
| Tamaño de imagen | 640 |
| **Tamaño de lote (batch)** | **32** |
| Optimizador | AdamW, `lr0 = 0.001`, `lrf = 0.0001` |
| Aumento en línea | `hsv_h=0.015, hsv_s=0.7, hsv_v=0.4, degrees=10, translate=0.1, scale=0.5, fliplr=0, flipud=0` |
| Otros | `amp=True`, `cache='ram'`, `workers=4`, `seed=0`, `save_period=5` |

> El reporte y la presentación indican un lote de **64**. Los metadatos de los tres `best.pt` y el código de ambos notebooks registran **32** (véase [docs/08](../docs/08-discrepancias-y-trazabilidad.md)).

## Datasets (Roboflow)

Las cifras salen del conteo que imprimen los notebooks (celda 5).

| | Señales | Semáforo |
|---|---|---|
| Proyecto / versión | `recto-2`, versión 1 | `semaforo-bachata`, versión 2 |
| Clases | construction, forward, give_way, left_turn, right_turn, roundabout, stop | amarillo, rojo, verde |
| Imágenes de entrenamiento | 31,374 | 10,392 |
| Imágenes de validación | 1,307 (44 sin objetos; 1,263 instancias) | 217 (217 instancias) |
| Imágenes de prueba | 1,307 | 216 |
| **Total** | **33,988** | **10,825** |
| Licencia indicada en `data.yaml` | CC BY 4.0 | CC BY 4.0 |

### Imágenes originales (cálculo a partir de los metadatos)

Los [metadatos de Roboflow](metadatos_roboflow/README.md) indican que el aumento fue ×3 (señales) y ×6 (semáforo). Roboflow solo aumenta la partición de entrenamiento, y los conteos lo confirman: 31,374 = 3 × 10,458 y 10,392 = 6 × 1,732 (divisiones exactas), mientras que 1,307 y 217 no son múltiplos del factor.

| | Señales | Semáforo |
|---|---:|---:|
| Entrenamiento tras el aumento | 31,374 | 10,392 |
| **Originales de entrenamiento** (÷ factor) | **10,458** | **1,732** |
| Validación + prueba (sin aumento) | 1,307 + 1,307 | 217 + 216 |
| **Originales totales** | **13,072** | **2,165** |
| Reparto de originales (train / valid / test) | 80.0 / 10.0 / 10.0 % | 80.0 / 10.0 / 10.0 % |

El reparto 80/10/10 casi exacto respalda el cálculo, pero sigue siendo una **inferencia** (supone que cada imagen original produce exactamente `factor` copias en entrenamiento).

**Preprocesado (de los metadatos):** redimensión a 640×640 con **estiramiento**. **Inferencia / pregunta abierta:** en el robot, los nodos YOLO reciben franjas de 160×480 px y las pasan a `predict` con el tamaño por defecto (con relleno, sin estirar). Si las imágenes de entrenamiento eran fotogramas completos estirados, la apariencia en inferencia difiere de la de entrenamiento; los archivos no permiten saber qué encuadre tenían.

### Cómo se obtuvieron las imágenes propias

**Según el autor:** se movía el Puzzlebot con teleoperación y se tomaba una foto manual cada ~2 s con un script de Python que se perdió. El etiquetado y el aumento se hicieron en Roboflow. En [`captura/`](captura/README.md) hay una reconstrucción del script y una alternativa recomendada con video.

**Los datasets ya no se pueden descargar de Roboflow.** Según el autor, el proyecto estaba en la cuenta de un compañero que usó la versión de prueba y la eliminó; los notebooks por eso no son reproducibles tal cual. El autor descargó los datasets del Drive del reporte y ya incluyen las aumentaciones; no consta una copia de las imágenes originales sin aumentar.

Los nombres visibles en valid/test (únicas particiones impresas) muestran numeración consecutiva con huecos: p. ej. `bueno_mp4-0019` y `-0020`, o `SemaforoAmarillo_29` y `_31`. Los sufijos `_mp4` indican fotogramas de video de alguna de las fuentes (probablemente de otros equipos: **inferencia**), y los `SemaforoAmarillo_NN` son coherentes con las fotos cada ~2 s que describe el autor.

## Protocolo de evaluación

- Las métricas que cita el reporte se calcularon con `best.val(data=data.yaml)`, y `data.yaml` apunta a la **partición `valid`**. El notebook borra la entrada `test` del `data.yaml` antes de entrenar, por lo que **la partición de prueba no se usó para reportar métricas**.
- `best.pt` se escoge con la misma partición de validación sobre la que luego se reportan los resultados. Eso hace que las cifras sean optimistas respecto a un conjunto realmente no visto. **Inferencia:** como el aumento se aplica después de la división (las copias aumentadas no pasan a validación), la fuga más probable no son las copias aumentadas sino los **originales vecinos**: fotos cada ~2 s y fotogramas de video con numeración consecutiva, repartidos al azar (el 80/10/10 apunta a un reparto aleatorio por imagen). Al faltar índices en los nombres de valid/test, lo más probable es que sus vecinos estén en `train`. Eso haría las imágenes de validación muy parecidas a las de entrenamiento y explicaría métricas tan altas, pero los archivos no permiten confirmarlo (la curva precisión-recall del reporte, con 0.995 en todas las clases, no coincide con el AP50 por clase de los notebooks).
- El semáforo se validó con `conf=0.001` y `iou=0.6`; las señales, con los valores por defecto de Ultralytics.

## AP50 por clase (salida de la celda 9)

| Señales | AP50 | Semáforo | AP50 |
|---|---:|---|---:|
| construction | 0.9949 | amarillo | 0.9950 |
| forward | 0.9674 | rojo | 0.9950 |
| give_way | 0.9937 | verde | 0.9950 |
| left_turn | 0.9701 | | |
| right_turn | 0.9778 | | |
| roundabout | 0.9760 | | |
| stop | 0.9800 | | |

Las clases más débiles (`forward`, `left_turn`) coinciden con las que más predicciones sobre fondo tienen en la matriz de confusión ([docs/06](../docs/06-entrenamiento-y-resultados.md)).

## Relación con el código del robot

Los nodos YOLO cargan `best-mix-dataset.pt` (señales) y `best_semaforo.pt` (semáforo). Estos nombres **no existen** en esta carpeta: los archivos incluidos se llaman `best.pt`. Para usarlos, copia el `best.pt` elegido y renómbralo:

```bash
cp training/semaforo/run_20260605_2146/best.pt  <ruta>/best_semaforo.pt
cp training/senales/run_20260605_1958/best.pt   <ruta>/best-mix-dataset.pt   # corrida indicada por el autor (de memoria)
```

Los `best.onnx` provienen de la celda 12 (exportación con `imgsz=640`, `simplify=True`, `dynamic=False`). Los nodos del repositorio **no** los usan (cargan `.pt` con Ultralytics); el notebook sugiere `cv2.dnn.readNetFromONNX` para desplegarlos sin PyTorch. Como el notebook copia el ONNX a la raíz de la carpeta de Drive en cada ejecución, el de señales corresponde, con probabilidad alta, a la última corrida (`run_20260605_1958`) — **inferencia**.
