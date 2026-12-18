# Captura de imágenes para el dataset

[← training](../README.md)

## Cómo se hizo (según el autor)

Las imágenes propias se tomaron **a mano**: se movía el Puzzlebot con teleoperación y se guardaba una foto cada ~2 s con un script de Python. **Ese script se perdió**; los de esta carpeta son una reconstrucción nueva, no el código original.

| Archivo | Para qué | Requiere |
|---|---|---|
| [`capturar_imagenes.py`](capturar_imagenes.py) | Nodo ROS 2 que guarda un fotograma cada N s (2 s por omisión) desde `/video_source/raw` | ROS 2, `cv_bridge`, OpenCV |
| [`extraer_frames_video.py`](extraer_frames_video.py) | Extrae ~3 fotogramas por segundo de uno o varios videos | Solo OpenCV |

```bash
# En el robot, mientras se teleopera; una carpeta por clase o escena
python3 capturar_imagenes.py --etiqueta stop --carpeta ~/dataset_raw
python3 capturar_imagenes.py --etiqueta semaforo_rojo --intervalo 1.0 --maximo 200
python3 capturar_imagenes.py --etiqueta stop --topico /video_source/senales/compressed --comprimido

# Alternativa recomendada: videos
python3 extraer_frames_video.py videos/stop_01.mp4 videos/rojo_01.mp4 --fps 3 --salida ~/dataset_raw
```

**Coherencia con el robot.** `capturar_imagenes.py` aplica por omisión la misma geometría que `line_detecto.py` (rotación de 180° y reescala a 640×480), porque el tópico `/video_source/raw` llega al revés por el montaje de la cámara; sin eso las imágenes de entrenamiento quedarían invertidas respecto a lo que ve el modelo. `--franja izquierda|derecha` guarda solo la franja de 160×480 que recibe cada nodo YOLO. `extraer_frames_video.py` **no** rota ni recorta: si los videos salen de la cámara cruda, rótalos antes.

Estado de las pruebas: la lógica de muestreo, la geometría de `preparar()` y el extractor de video se probaron con datos sintéticos; **el nodo ROS 2 no se pudo ejecutar aquí** (no hay ROS 2 en el entorno de trabajo), así que conviene probarlo en el robot.

## Qué habría sido mejor: grabar video

Tomar fotos sueltas cada 2 s funciona, pero es lento y deja huecos. Lo más robusto habría sido:

1. **Un video por señal o por color de semáforo**, variando distancia, ángulo, iluminación y fondo.
2. **Algunos videos con varias señales a la vez**, aunque en la corrida física el robot solo vea una en cada momento: dan ejemplos con distractores y con señales parciales.
3. **Extraer ~3 fotogramas por segundo** (`extraer_frames_video.py`) y usarlos como imágenes originales; después etiquetar y recién entonces aplicar los aumentos.
4. **Dividir en train/valid/test por video o escena, no por imagen.** Fotogramas vecinos son casi idénticos; si se reparten al azar entre particiones, la validación se parece demasiado al entrenamiento y las métricas salen optimistas.

Con la captura cada 2 s ocurre lo mismo en menor grado: dos fotos consecutivas de la misma señal comparten fondo y posición aproximada.
