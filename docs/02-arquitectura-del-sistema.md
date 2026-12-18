# 02 · Arquitectura del sistema

[← README](../README.md) · Anterior: [01](01-contexto-y-requerimientos.md) · Siguiente: [03 Nodo de visión](03-nodo-de-vision.md)

## Por qué una arquitectura distribuida

El reporte y la presentación justifican la división por dos limitaciones del hardware del Puzzlebot:

| Componente | Limitación declarada | Consecuencia de diseño |
|---|---|---|
| NVIDIA Jetson Nano | 2 GB de RAM compartida con la GPU (Maxwell, 128 núcleos CUDA); cargar ROS 2 y varios modelos YOLO a la vez satura la memoria. | La inferencia pesada se traslada a una PC con GPU. |
| Hackerboard | Microcontrolador Xtensa de doble núcleo, 520 KB de SRAM, sin capacidad de alojar ROS 2/DDS. | Solo sirve de puente de bajo nivel (encoders y PWM de motores). |

La estrategia resultante separa el **lazo rápido** (visión de la línea y control, en el robot) de la **percepción semántica** (señales y semáforos, en la PC, a baja frecuencia).

![Arquitectura distribuida](../assets/diagramas/arquitectura_distribuida.png)

## Grafo de nodos y tópicos

El grafo siguiente se reconstruyó leyendo `create_publisher`, `create_subscription` y los perfiles QoS de cada archivo.

![Grafo ROS 2](../assets/diagramas/grafo_ros2_topicos.png)

| Tópico | Tipo | Publica | Suscribe | QoS observado |
|---|---|---|---|---|
| `/video_source/raw` | `sensor_msgs/Image` | Cámara (fuera del repo) | `vision_node` | `qos_profile_sensor_data` |
| `/line_error` | `std_msgs/Float32` | `vision_node` | `controller_node` | Publicador: profundidad 10. Suscriptor: BEST_EFFORT, profundidad 1 |
| `/video_source/semaforo/compressed` | `CompressedImage` | `vision_node` | `yolo_semaforo_node` | Suscriptor BEST_EFFORT, profundidad 1 |
| `/video_source/senales/compressed` | `CompressedImage` | `vision_node` | `yolo_pc_node` | Suscriptor BEST_EFFORT, profundidad 1 |
| `/semaforo_detectado` | `std_msgs/String` | `yolo_semaforo_node` | `controller_node` | Profundidad 10 |
| `/senal_detectada` | `std_msgs/String` | `yolo_pc_node` | `controller_node` | Profundidad 10 |
| `/cmd_vel` | `geometry_msgs/Twist` | `controller_node` | Puente a Hackerboard (fuera del repo) | Profundidad 10 |
| `/vision_debug/compressed` | `CompressedImage` | `vision_node` | — | Profundidad 10 |
| `/yolo_debug/compressed` · `/yolo_semaforo_debug/compressed` | `CompressedImage` | Nodos YOLO | — | Profundidad 10 |

**Observación sobre QoS.** Los publicadores usan la política por defecto (fiable) y los suscriptores de flujo continuo usan BEST_EFFORT con profundidad 1. Un publicador fiable es compatible con un suscriptor BEST_EFFORT, y el suscriptor conserva solo el dato más reciente: es una configuración coherente con la meta de minimizar latencia.

**Nombre relativo.** `yolo_pc_node.py` se suscribe a `video_source/senales/compressed` **sin barra inicial**; con espacio de nombres vacío equivale a `/video_source/senales/compressed`, pero cambiaría si el nodo se lanzara dentro de un namespace.

## Esquema multitasa

![Esquema multitasa](../assets/diagramas/esquema_multitasa.png)

| Etapa | Frecuencia | Origen del dato |
|---|---|---|
| Visión de la línea | Cada cuadro recibido (~30 Hz según el reporte) | `callback` de `line_detecto.py`; el código no fija un temporizador, depende de la cámara |
| Controlador | 15 Hz | `create_timer(0.0666, …)` en `controller_node.py` |
| ROIs hacia la PC | 1 de cada 10 cuadros (≈3 Hz) | `frame_counter % 10 == 0` |
| Imagen de depuración de visión | 1 de cada 6 cuadros (≈5 Hz) | `frame_counter % 6 == 0`, JPEG calidad 60 |
| Inferencia YOLO | 3 Hz | `create_timer(0.333, …)` en ambos nodos |

## Dependencia con el resto del stack

El repositorio **no** contiene el nodo de la cámara que publica `/video_source/raw` ni el nodo que traduce `/cmd_vel` y lo envía por UART a la Hackerboard (el reporte describe ese enlace como serial hacia una tarjeta que genera PWM y mantiene un PID local de ruedas). Tampoco hay `package.xml`, `setup.py` ni archivos `launch`: los cuatro nodos son scripts independientes.

## Cinemática del robot (según el reporte)

Robot diferencial con radio de rueda r = 0.05 m y distancia entre ruedas L = 0.19 m:

- v = (r/2)(ω_d + ω_i)  ·  ω = (r/L)(ω_d − ω_i)
- Cinemática inversa: ω_i = (v − ωL/2)/r  ·  ω_d = (v + ωL/2)/r

El código del repositorio **no** implementa estas ecuaciones: publica `Twist` (v, ω) y la conversión a velocidades de rueda ocurre en el stack del robot, fuera de este repositorio.
