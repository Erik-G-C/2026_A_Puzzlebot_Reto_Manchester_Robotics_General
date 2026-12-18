# Procedencia y trazabilidad

[← README](../README.md)

## Origen de los archivos

| Carpeta | Origen | Modificaciones |
|---|---|---|
| `src/` | Los cuatro scripts `.py` cargados originalmente en la raíz del repositorio (idénticos a los del ZIP `Codigos proyecto puzzlebot.zip`, comparados byte a byte). | Saltos de línea CRLF → LF. En los dos nodos YOLO, la ruta absoluta a un directorio personal se reemplazó por `/home/<usuario>/Downloads/`. No se modificó ninguna otra línea. |
| `course/` | PDFs exportados de Canvas (impresos el 15/12/26). | Renombrados; contenido sin cambios. |
| `reports/` | Reporte de la Evidencia 2 y presentación final. | Sin portada (retirada por el autor del repositorio); sin otros cambios. |
| `assets/reporte/`, `assets/presentacion/`, `assets/fotos/` | Imágenes extraídas de esos PDFs. | Recortes/recodificación sin edición del contenido. |
| `training/` | Notebooks de Colab y dos carpetas de exportación de Google Drive (`Puzzlebot_Señales_YOLO-…` y `Puzzlebot_Semaforo_YOLO-…`) subidas por el autor. | Reorganizadas (mapa abajo). En los notebooks se sustituyeron la clave de API de Roboflow y el nombre del espacio de trabajo por marcadores; el resto, intacto. |
| `training/metadatos_roboflow/` | `README.dataset.txt`, `README.roboflow.txt` y `data.yaml` de ambos datasets (zip `Metadatos_Roboflow`). | Carpetas renombradas a `senales/` y `semaforo/`; el nombre del espacio de trabajo de Roboflow sustituido por `<workspace-roboflow>`. |
| `training/captura/` | Scripts nuevos (reconstrucción; el original se perdió). | — |
| `assets/diagramas/` | Diagramas y gráficas creados para esta documentación, con fuentes (`.dot`, `.svg`) y scripts de generación descritos abajo. | — |

## Diagramas y gráficas

| Archivo | Cómo se hizo | Qué representa |
|---|---|---|
| `arquitectura_distribuida`, `maquina_de_estados` | SVG dibujado a mano (fuente `.svg`) | Lectura del código y del reporte |
| `grafo_ros2_topicos`, `flujo_seguidor_de_linea` | Graphviz (`fuentes/*.dot`) | Tópicos y QoS observados; flujo del algoritmo |
| `esquema_multitasa` | Matplotlib | Frecuencias nominales; no son mediciones |
| `ley_de_control` | Matplotlib | Función evaluada con las constantes del código; no son mediciones |
| `metricas_yolo` | Matplotlib | Valores transcritos de las capturas y matrices del reporte |

## Mapa de reorganización de `training/`

| Origen (exportación de Drive) | Destino |
|---|---|
| `Puzzlebot_Señales_YOLO-…/Puzzlebot_YOLO/senales_model_20260602_0344/*` | `training/senales/run_20260602_0344/` |
| `Puzzlebot_Señales_YOLO-…/Puzzlebot_YOLO/senales_model_20260605_1958/*` | `training/senales/run_20260605_1958/` |
| `Puzzlebot_Señales_YOLO-…/Puzzlebot_YOLO/best.onnx` | `training/senales/best.onnx` |
| `Puzzlebot_Semaforo_YOLO-…/Puzzlebot_Semaforo_YOLO/senales_model_20260605_2146/*` | `training/semaforo/run_20260605_2146/` |
| `Puzzlebot_Semaforo_YOLO-…/Puzzlebot_Semaforo_YOLO/best.onnx` | `training/semaforo/best.onnx` |
| `Colab_Pro_Señales_Entrenamiento_Pro.ipynb` | `training/notebooks/Entrenamiento_Senales_Colab.ipynb` (saneado) |
| `Colab_Pro_Semaforo_Entrenamiento_Pro.ipynb` | `training/notebooks/Entrenamiento_Semaforo_Colab.ipynb` (saneado) |

Se eliminaron los `historial_epocas.csv` de la raíz de cada exportación porque son copias exactas del de la corrida más reciente (`run_20260605_1958` y `run_20260605_2146`), y los archivos `__pycache__/*.pyc` de `src/`, que se habían colado en una versión anterior del paquete.

## Integridad

Las sumas SHA-256 de los archivos originales y de los de este paquete están en [`SHA256SUMS.md`](SHA256SUMS.md). Para verificar un archivo:

```bash
sha256sum src/jetson/controller_node.py
```

## Criterio de redacción

La documentación distingue **observado** (leído en código o figuras), **afirmado** (texto del reporte o la presentación sin evidencia en el repositorio), **inferencia/cálculo** y **recomendación**. Las discrepancias se listan en [`docs/08`](../docs/08-discrepancias-y-trazabilidad.md).
