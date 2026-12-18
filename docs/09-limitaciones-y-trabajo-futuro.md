# 09 · Limitaciones y trabajo futuro

[← README](../README.md) · Anterior: [08](08-discrepancias-y-trazabilidad.md)

## Limitaciones del repositorio

1. Los pesos y los notebooks de entrenamiento están en `training/`, pero **los datasets no**: ya no se pueden descargar de Roboflow y el Drive del reporte solo tiene versiones ya aumentadas (según el autor); no consta una copia de las imágenes originales sin aumentar.
2. No hay paquete ROS 2, `launch`, `requirements.txt` ni versión de ROS/Ultralytics documentada.
3. No se incluyen el nodo de cámara ni el puente a la Hackerboard.
4. No hay registros de las pruebas físicas (tiempos, distancias de frenado, latencias); solo las cifras del texto del reporte y el video.
5. No hay evidencia del control difuso, la simulación ni el webinar descritos en Canvas.
6. Las métricas se calcularon sobre la partición de validación, la misma con la que se eligió `best.pt`; la partición de prueba no se usó y puede haber imágenes originales muy parecidas entre particiones (fotos cada ~2 s y fotogramas de video repartidos al azar; inferencia, ver `training/README.md`).
7. Los datasets mezclan imágenes propias con las de otros equipos (según el autor); la autoría y la licencia de cada fuente no se pudieron verificar.
8. Las imágenes de entrenamiento se estiraron a 640×640, mientras que en el robot los nodos YOLO reciben franjas de 160×480 px; no consta qué encuadre tenían las imágenes de entrenamiento (inferencia, ver `training/README.md`).

## Observaciones técnicas (hechos del código y riesgos asociados)

| Observación | Tipo | Posible mejora (recomendación) |
|---|---|---|
| El controlador mantiene el último comando si `/line_error` deja de llegar | Hecho + riesgo | Registrar la marca de tiempo del último error y detener el robot tras un umbral |
| Los callbacks de visión y YOLO descartan las excepciones | Hecho | Registrar el error con `get_logger().warn` |
| `stop` solo termina cuando la señal deja de detectarse | Hecho | Añadir una espera temporizada y un periodo de gracia tras reanudar |
| Se acepta la primera caja que cumple el filtro de altura | Hecho | Elegir la de mayor confianza o la más cercana |
| 125 predicciones sobre fondo en señales, concentradas en `roundabout`, `forward` y `left_turn` | Observado | Exigir persistencia de varias detecciones antes de activar un giro |
| El giro forzado depende de un tiempo fijo y no de la orientación real | Hecho | Usar odometría o IMU para cerrar el giro |
| `conf` y la altura mínima no son parámetros ROS | Hecho | Declararlos con `declare_parameter` |
| La ruta de los pesos está fija en el código | Hecho | Pasarla como parámetro |

## Trabajo futuro sugerido

- Empaquetar los nodos como paquete ROS 2 con `launch` y dependencias declaradas.
- Medir y registrar latencias y distancia de frenado con rosbags.
- Publicar los datasets y los pesos con licencia clara.
- Unificar parámetros entre reporte, presentación y código.
- Recolectar datos con **video** (uno por señal y algunos con varias señales), extraer ~3 fotogramas por segundo y aumentar después ([`training/captura/`](../training/captura/README.md)).
- Evaluar los modelos finales sobre la partición de prueba, con una división que separe videos o escenas completas.
- Capturar y entrenar con el mismo encuadre que ve el modelo en el robot (las franjas laterales de 160×480 px).
- Guardar `args.yaml` de cada corrida y alinear el reporte con los hiperparámetros registrados (lote 32).
- Nunca escribir claves de API en los notebooks: leerlas de `userdata` de Colab o de una variable de entorno.
