# 08 · Discrepancias y trazabilidad

[← README](../README.md) · Anterior: [07](07-puesta-en-marcha.md) · Siguiente: [09 Limitaciones](09-limitaciones-y-trabajo-futuro.md)

Este registro sigue un criterio simple: cuando dos fuentes del repositorio no coinciden, se anotan ambas **sin decidir cuál es la correcta**, salvo que los archivos lo permitan. Los archivos de referencia son el código en `src/` (lo que realmente se entregó como código), el [reporte](../reports/Reporte_Final_Bachata.pdf) y la [presentación](../reports/Presentacion_Final_Bachata.pdf).

## Resultados

| # | Tema | Una fuente dice | Otra fuente muestra | Comentario |
|---|---|---|---|---|
| R1 | mAP@0.5 | Reporte (texto y resumen): 0.962 global | Capturas: 0.9800 (señales) y 0.9950 (semáforo); curvas: 0.995 | 0.962 no corresponde a ninguna captura incluida |
| R2 | Matriz de señales | Reporte: «diagonal principal perfecta con valores de 1.00» | Figura: conteos; diagonal 160–209 y 125 predicciones sobre fondo | Sin confusión entre clases, pero con falsos positivos |
| R3 | Umbral óptimo | Reporte: 0.50 como balance óptimo; precisión 100 % desde 0.117 | Curvas: F1 = 1.00 en 0.781; precisión = 1.00 en 0.954 | El código usa 0.5 |
| R4 | Confianza en inferencia | Presentación: `conf = 0.75` | Código: `conf=0.5` | Hay dos versiones posibles del código |
| R5 | Clases de señales | Resumen del reporte: seis señales | Matrices y presentación: siete (incluye `forward`) | `forward` no altera el comportamiento |
| R6 | Tamaño de lote | Reporte y presentación: 64 | `train_args` de los tres `best.pt` y notebooks: 32 | Lo registrado en los archivos de entrenamiento es 32 |
| R7 | Estabilización del entrenamiento | Reporte: desde la época 75 | `results.csv`: mAP50-95 al 98 % del máximo en la época 30 (señales) y 21 (semáforo); pérdidas descienden hasta la 100 | Véase [training/README](../training/README.md) |
| R8 | GPU de entrenamiento | Reporte: A100 (T4 de respaldo) | Señales: A100; semáforo: Tesla T4 (salida del notebook) | La nota del notebook del semáforo también dice A100 |
| R9 | Tamaño del semáforo | Autor: ≈900 originales y ≈7 mil tras el aumento | Notebook y metadatos: 10,825 en total (×6); cálculo: 2,165 originales | No coincide con la cifra del autor; inferencia aritmética |
| R10 | Originales de señales | Autor: ≈3 mil propias; luego ≈10.5 mil con otros equipos | Cálculo: 10,458 originales de entrenamiento (13,072 en total) | Coincide con la segunda cifra del autor |
| R11 | Origen de las imágenes | Autor: fotos manuales cada ~2 s, no video | Nombres `*_mp4` en señales | Los `_mp4` serían de otras fuentes (inferencia) |

## Código frente a reporte

| # | Tema | Reporte / presentación | Código |
|---|---|---|---|
| C1 | Término derivativo | D = Kd·(e(t) − e(t−Δt))/Δt | `delta_error = error − last_error` sin dividir |
| C2 | Velocidad lineal | v = v_max/(1 + α·\|e\|) | Interpolación lineal v_max − \|e\|·(v_max − v_min) |
| C3 | Velocidad reducida | 0.05 m/s | 0.045 → 0.035 m/s |
| C4 | Tópico del semáforo | `/semaforo_detected` | `/semaforo_detectado` |
| C5 | Entrega de las ROIs | Se publican «hacia `/video_source/raw`» | Dos tópicos `…/semaforo/compressed` y `…/senales/compressed` |
| C6 | Callback group | Reporte: asociado al control a 15 Hz | Solo en el nodo de visión, con un ejecutor de 2 hilos |
| C7 | Giro forzado | «Giro ciego y perfecto de 90°» | Con ω saturada en 0.5 rad/s: arco de ≈76° (véase [05](05-controlador-y-maquina-de-estados.md)) |
| C8 | Túneles | Presentación: `x1_tunel`, `x2_tunel`, recuadro «TÚNEL» | No aparecen en `line_detecto.py` |
| C9 | ROIs laterales | Reporte: franjas «superiores y periféricas» | Franjas de 160 px de ancho y alto completo (480 px) |
| C10 | Mensajes de la PC | Reporte: transporte por UDP/IP | El código no fija el transporte; depende del middleware DDS |

## Alcance del reto

| # | Tema | Canvas | Repositorio |
|---|---|---|---|
| A1 | Plataforma | JetBot | Puzzlebot |
| A2 | Control | Difuso / neuro-difuso | PD + máquina de estados |
| A3 | Simulación en ROS y webinar | Solicitados | Sin archivos |

## Archivos y procedencia

| # | Observación |
|---|---|
| P1 | El ZIP `Codigos proyecto puzzlebot.zip` contiene los mismos cuatro `.py` que estaban sueltos (comparación byte a byte); en este paquete solo se conserva una copia. |
| P2 | Los `.py` originales tenían saltos de línea CRLF; las copias de `src/` están en LF. |
| P3 | Los nodos YOLO contenían una ruta absoluta de un directorio personal; las copias usan `/home/<usuario>/Downloads/`. Los SHA-256 de los originales están en [provenance](../provenance/README.md). |
| P4 | El reporte y la presentación se subieron sin portada; las reflexiones personales del reporte conservan el encabezado con nombre de pila. |
| P5 | Tamaño del dataset: ahora consta en los notebooks (33,988 señales; 10,825 semáforo). Los datasets ya no están disponibles en Roboflow. |
| P6 | Los notebooks originales tenían una clave de API de Roboflow y el nombre del espacio de trabajo de un compañero; las copias de `training/notebooks/` los sustituyen por marcadores. |
| P7 | Los pesos originales (`best.pt`, `last.pt`, `best.onnx`) y los CSV llegaron en dos carpetas de exportación de Drive; se reorganizaron en `training/` (mapa en [provenance](../provenance/README.md)). |
| P8 | Hay dos corridas de señales con métricas idénticas; según el autor (de memoria) `best-mix-dataset.pt` viene de `run_20260605_1958`. No verificable. |
| P9 | Los metadatos de Roboflow (`training/metadatos_roboflow/`) se añadieron después; se sustituyó el nombre del espacio de trabajo por un marcador. |
| P10 | El script original de captura de imágenes se perdió; `training/captura/` contiene una reconstrucción nueva. |

## Cómo se tomó cada dato

- Valores de código: leídos de `src/` en la versión entregada.
- Métricas: transcritas de las capturas del reporte; los textos del reporte se citan como «afirmación».
- Cálculos propios (ángulo del giro, totales de la matriz): marcados como inferencia o cálculo.
