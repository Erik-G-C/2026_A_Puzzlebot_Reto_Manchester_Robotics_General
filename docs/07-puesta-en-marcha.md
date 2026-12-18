# 07 · Puesta en marcha (reconstruida)

[← README](../README.md) · Anterior: [06](06-entrenamiento-y-resultados.md) · Siguiente: [08 Discrepancias](08-discrepancias-y-trazabilidad.md)

> **Alcance.** El repositorio no incluye instrucciones de instalación, un paquete ROS 2 ni archivos `launch`. Lo siguiente se **reconstruye a partir de las importaciones y la estructura del código**; no es el procedimiento registrado por el equipo. La distribución de ROS 2, la versión de Python y la de Ultralytics **no están documentadas** en los archivos.

## Requisitos inferidos de las importaciones

| Equipo | Paquetes |
|---|---|
| Jetson Nano (Puzzlebot) | `rclpy`, `sensor_msgs`, `std_msgs`, `geometry_msgs`, `cv_bridge`, `opencv-python` (cv2), `numpy` |
| PC con GPU | `rclpy`, `sensor_msgs`, `std_msgs`, `cv_bridge`, `opencv-python`, `ultralytics`, `torch` |

## Preparación

1. Tener ROS 2 instalado y cargado en ambos equipos (`source` del entorno) con la **misma** `ROS_DOMAIN_ID` y conectividad de red entre ellos.
2. Disponer de los dos archivos de pesos (`best_semaforo.pt` y `best-mix-dataset.pt`). Los `best.pt` entrenados están en [`training/`](../training/README.md); hay que copiarlos y renombrarlos (el archivo de señales corresponde, según el autor, a la corrida `run_20260605_1958`).
3. Editar la variable `ruta_modelo` en `src/pc/yolo_pc_node.py` y `src/pc/yolo_semaforo_node.py` con la ruta real de cada archivo.

## Ejecución (orden sugerido)

Con el stack del Puzzlebot ya publicando `/video_source/raw` y escuchando `/cmd_vel`:

```bash
# En la Jetson Nano
python3 src/jetson/line_detecto.py
python3 src/jetson/controller_node.py

# En la PC con GPU
python3 src/pc/yolo_semaforo_node.py
python3 src/pc/yolo_pc_node.py
```

Se usa `python3 archivo.py` porque los scripts originales tenían saltos de línea CRLF; en este repositorio ya están normalizados a LF (véase [provenance](../provenance/README.md)).

## Comprobaciones útiles

```bash
ros2 topic list
ros2 topic hz /line_error
ros2 topic hz /video_source/senales/compressed      # esperado ≈ 3 Hz
ros2 topic echo /senal_detectada
ros2 topic echo /semaforo_detectado
ros2 topic hz /cmd_vel                              # esperado ≈ 15 Hz
```

Para visualizar las imágenes de depuración se pueden abrir `/vision_debug/compressed`, `/yolo_debug/compressed` y `/yolo_semaforo_debug/compressed` en `rqt_image_view`.

## Parámetros que conviene revisar antes de probar

| Archivo | Parámetro | Valor actual |
|---|---|---|
| `controller_node.py` | `kp`, `kd` | 0.35, 0.05 |
| `controller_node.py` | `v_max_normal`, `v_min_normal` | 0.09, 0.08 m/s |
| `controller_node.py` | Duración del giro forzado / del tramo lento | 2.65 s / 4.5 s |
| `controller_node.py` | Error simulado en giros | ∓1.45 |
| `line_detecto.py` | Umbral binario, ROI | 100, filas 120–239 de 240 |
| Nodos YOLO | `conf`, `MIN_ALTO_BOX` | 0.5, 138 px |
