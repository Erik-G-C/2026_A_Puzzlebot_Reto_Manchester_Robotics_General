<div align="center">

  <img src="assets/fotos/puzzlebot_pista.jpg" alt="Puzzlebot sobre la pista de pruebas" width="260">

  <h1>Puzzlebot · Navegación autónoma con visión distribuida</h1>

  <p><strong>Reto Manchester Robotics · TE3002B Implementación de robótica inteligente — seguidor de línea en la Jetson Nano, detección de señales y semáforos con YOLOv8 Nano en una PC con GPU y una máquina de estados que decide la marcha del robot.</strong></p>

  <p>
    <img src="https://img.shields.io/badge/Robot-Puzzlebot-20232A?style=for-the-badge" alt="Puzzlebot">
    <img src="https://img.shields.io/badge/Embebido-Jetson%20Nano-76B900?style=for-the-badge&logo=nvidia&logoColor=white" alt="Jetson Nano">
    <img src="https://img.shields.io/badge/Middleware-ROS%202-22314E?style=for-the-badge&logo=ros&logoColor=white" alt="ROS 2">
    <img src="https://img.shields.io/badge/Detecci%C3%B3n-YOLOv8n-00FFFF?style=for-the-badge" alt="YOLOv8n">
    <img src="https://img.shields.io/badge/Lenguaje-Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
    <img src="https://img.shields.io/badge/Visi%C3%B3n-OpenCV-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white" alt="OpenCV">
  </p>

</div>

---

## Contenido

- [Resumen](#resumen)
- [Resultados principales](#resultados-principales)
- [Arquitectura](#arquitectura)
- [Cómo funciona](#cómo-funciona)
- [Documentación](#documentación)
- [Código fuente](#código-fuente)
- [Resultados de los modelos](#resultados-de-los-modelos)
- [Demostración y materiales](#demostración-y-materiales)
- [Discrepancias documentadas](#discrepancias-documentadas)
- [Reproducibilidad y estructura](#reproducibilidad-y-estructura)
- [Limitaciones y trabajo futuro](#limitaciones-y-trabajo-futuro)
- [Créditos y permisos](#créditos-y-permisos)

## Resumen

Este repositorio reúne el código, los materiales del curso y la documentación técnica del proyecto final de la unidad **TE3002B · Implementación de robótica inteligente (Gpo 501)** del Tecnológico de Monterrey, desarrollado por el **Equipo Bachata** con **Manchester Robotics** como socio formador técnico. El objetivo fue que un **Puzzlebot** (robot diferencial con NVIDIA Jetson Nano) siguiera una línea negra sobre una pista a escala y reaccionara a **siete clases de señales de tránsito** y a **tres estados de semáforo**.

La Jetson Nano tiene 2 GB de RAM y la Hackerboard (microcontrolador de 520 KB de SRAM) no puede alojar ROS 2; por eso el sistema es **distribuido y multitasa**: el seguimiento de la línea y el control corren en el robot, y la inferencia de dos modelos YOLOv8 Nano corre en una PC con GPU sobre recortes laterales de la imagen enviados a unos 3 Hz.

> **Alcance de la evidencia.** El repositorio contiene los cuatro nodos Python, los notebooks y pesos de entrenamiento, el reporte final, la presentación y los PDFs de Canvas. **No** incluye los datasets (ya no se pueden descargar de Roboflow), un paquete ROS 2 ni el stack propio del Puzzlebot (cámara y puente a la Hackerboard). Lo que se afirma en el reporte sin figura o registro que lo respalde se marca como *afirmación*; los cálculos propios, como *inferencia*. Véase [docs/08](docs/08-discrepancias-y-trazabilidad.md).

## Resultados principales

| Línea | Resultado documentado | Fuente y alcance |
|---|---:|---|
| Detector de señales (7 clases) | **mAP50 = 0.9800 · mAP50-95 = 0.8006** | Captura de consola del reporte; partición de **validación** (1,307 imágenes), según los notebooks |
| Detector de señales | **P = 0.9636 · R = 0.9978 · F1 = 0.9804** | Misma captura |
| Detector de semáforo (3 clases) | **mAP50 = 0.9950 · mAP50-95 = 0.7839** | Captura de consola del reporte |
| Matriz de confusión de señales | 1,263 aciertos · 0 confusiones entre clases · **125 predicciones sobre fondo** | Conteos de la figura; fondo concentrado en `roundabout` (39), `forward` (34) y `left_turn` (28) |
| Matriz de confusión del semáforo | 70 / 88 / 59 · sin errores | Conteos de la figura |
| Frecuencias del sistema | 30 Hz visión · 15 Hz control · 5 Hz depuración · 3 Hz inferencia | Código y reporte (nominales) |
| Controlador | PD con **Kp = 0.35, Kd = 0.05** | Código |
| Latencia de inferencia 4.2 ms (238 FPS) | *Afirmación del reporte* | Sin registro en el repositorio |

Las cifras de clasificación y detección no son intercambiables con las de latencia. El texto del reporte indica un mAP@0.5 de 0.962 que **no coincide** con las capturas incluidas (véase [Discrepancias](#discrepancias-documentadas)).

## Arquitectura

![Arquitectura distribuida](assets/diagramas/arquitectura_distribuida.png)

| Equipo | Nodos | Función |
|---|---|---|
| Puzzlebot (Jetson Nano) | `vision_node`, `controller_node` | Error de línea a ~30 Hz, recorte y compresión de ROIs, máquina de estados y PD a 15 Hz |
| PC con GPU | `yolo_semaforo_node`, `yolo_pc_node` | Inferencia YOLOv8n a 3 Hz y filtro por tamaño de caja |
| Fuera del repositorio | Cámara, puente `/cmd_vel` → Hackerboard | Stack propio del Puzzlebot |

![Grafo ROS 2](assets/diagramas/grafo_ros2_topicos.png)

![Esquema multitasa](assets/diagramas/esquema_multitasa.png)

## Cómo funciona

### 1. Seguimiento de la línea (Jetson Nano)

El nodo de visión reduce el cuadro a 320 × 240, recorta la mitad inferior (320 × 120), umbraliza la línea negra y explora **6 ventanas** de abajo hacia arriba. El error normalizado entre −1 y +1 es el promedio ponderado de los centroides, con más peso en las ventanas lejanas para anticipar curvas. Incluye recuperación en intersecciones, extrapolación en línea punteada y memoria del último giro cuando se pierde la línea.

![Flujo del seguidor de línea](assets/diagramas/flujo_seguidor_de_linea.png)

<p align="center"><img src="assets/reporte/roi_linea_debug.png" alt="ROI de la línea con puntos detectados" width="420"></p>

### 2. Percepción semántica (PC con GPU)

Cada 10 cuadros el robot envía dos franjas de 160 × 480 px (izquierda: semáforo; derecha: señales) en JPEG calidad 70. Cada nodo YOLO conserva solo el cuadro más reciente, infiere a 3 Hz con `conf = 0.5` y **acepta una detección únicamente si la caja mide al menos 138 px de alto**, lo que equivale a «la señal está lo bastante cerca». Solo se publican los cambios de estado.

<p align="center">
  <img src="assets/fotos/semaforo_rojo.png" width="130" alt="Semáforo en rojo">
  <img src="assets/fotos/semaforo_amarillo.png" width="130" alt="Semáforo en amarillo">
  <img src="assets/fotos/semaforo_verde.png" width="130" alt="Semáforo en verde">
</p>

![Señales de tránsito](assets/reporte/senales_ilustracion.png)

### 3. Control y decisión (Jetson Nano)

El controlador calcula ω = −(Kp·e + Kd·Δe), saturada a ±0.5 rad/s, y una velocidad lineal de 0.09 a 0.08 m/s según |e|. Una máquina de estados con prioridades decide qué hacer con las señales:

| Prioridad | Estados | Efecto |
|---|---|---|
| 1 | `stop`, `rojo` | Detención total; `rojo` solo termina con verde |
| 2 | `left_turn`, `right_turn` | Giro en lazo abierto de 2.65 s con error simulado de ∓1.45 |
| 3 | `give_way`, `construction`, `roundabout`, `amarillo` | Velocidad reducida (0.045 → 0.035 m/s) durante 4.5 s |
| — | `forward` | Seguimiento PD normal |

![Máquina de estados](assets/diagramas/maquina_de_estados.png)

![Ley de control](assets/diagramas/ley_de_control.png)

> **Cálculo propio (inferencia).** Con ω saturada en 0.5 rad/s, el giro forzado de 2.65 s describe un arco de ≈76° con radio de ≈0.16 m, no un giro de 90° sobre el eje; el reenganche con la visión lo compensa. Detalle en [docs/05](docs/05-controlador-y-maquina-de-estados.md).

## Documentación

| Documento | Contenido |
|---|---|
| [01 · Contexto y requerimientos](docs/01-contexto-y-requerimientos.md) | Reto de Canvas, módulos y qué evidencia hay en el repositorio |
| [02 · Arquitectura](docs/02-arquitectura-del-sistema.md) | Hardware, tópicos, QoS y frecuencias |
| [03 · Nodo de visión](docs/03-nodo-de-vision.md) | Algoritmo de seguimiento de línea y ROIs |
| [04 · Nodos YOLO](docs/04-nodos-yolo-pc.md) | Inferencia, filtro de distancia y publicación por cambio |
| [05 · Controlador y máquina de estados](docs/05-controlador-y-maquina-de-estados.md) | PD, prioridades y verificación del giro |
| [06 · Entrenamiento y resultados](docs/06-entrenamiento-y-resultados.md) | Configuración, métricas, matrices y curvas |
| [07 · Puesta en marcha](docs/07-puesta-en-marcha.md) | Requisitos y ejecución reconstruidos del código |
| [08 · Discrepancias y trazabilidad](docs/08-discrepancias-y-trazabilidad.md) | Diferencias entre reporte, presentación y código |
| [09 · Limitaciones y trabajo futuro](docs/09-limitaciones-y-trabajo-futuro.md) | Riesgos observados y mejoras |
| [Entrenamiento](training/README.md) | Notebooks, pesos, corridas, datasets y protocolo de evaluación |
| [Código](src/README.md) · [Curso](course/README.md) · [Reportes](reports/README.md) · [Procedencia](provenance/README.md) · [Permisos](LICENSE-STATUS.md) | Recursos y trazabilidad |

## Código fuente

| Archivo | Equipo | Nodo | Líneas |
|---|---|---|---:|
| [`src/jetson/line_detecto.py`](src/jetson/line_detecto.py) | Jetson Nano | `vision_node` | 305 |
| [`src/jetson/controller_node.py`](src/jetson/controller_node.py) | Jetson Nano | `controller_node` | 255 |
| [`src/pc/yolo_pc_node.py`](src/pc/yolo_pc_node.py) | PC con GPU | `yolo_pc_node` | 180 |
| [`src/pc/yolo_semaforo_node.py`](src/pc/yolo_semaforo_node.py) | PC con GPU | `yolo_semaforo_node` | 133 |

Son scripts independientes (sin `package.xml`). Los comentarios están en español. Los nodos YOLO requieren ajustar la ruta de los pesos; véase [docs/07](docs/07-puesta-en-marcha.md).

## Resultados de los modelos

Ambos modelos son **YOLOv8 Nano** entrenados con Transfer Learning durante 100 épocas (**lote 32** según los metadatos de los pesos; el reporte dice 64), AdamW con tasa de aprendizaje inicial 0.001 y parada temprana con paciencia 20 que no llegó a activarse. Se entrenaron en Google Colab (señales en A100, semáforo en T4), con etiquetado y aumento de datos en Roboflow.

| | Señales | Semáforo |
|---|---|---|
| Imágenes (train / valid / test) | 31,374 / 1,307 / 1,307 (33,988) | 10,392 / 217 / 216 (10,825) |
| Originales antes del aumento (cálculo ×3 / ×6) | ≈13,072 | ≈2,165 |
| Mejor época (`results.csv`) | 92 | 99 |
| Pesos incluidos | 2 corridas idénticas en métricas (la usada: `run_20260605_1958`, según el autor) | 1 corrida |

Los datasets, notebooks, pesos y CSV están descritos en [`training/README.md`](training/README.md).

![Métricas YOLO](assets/diagramas/metricas_yolo.png)

<p align="center">
  <img src="assets/reporte/matriz_confusion_senales.png" width="48%" alt="Matriz de confusión de señales">
  <img src="assets/reporte/matriz_confusion_semaforo.png" width="48%" alt="Matriz de confusión del semáforo">
</p>

- **Observado:** no hay confusión entre clases; los errores de señales son predicciones sobre fondo.
- **Inferencia:** como un giro falso dispara 2.65 s de maniobra ciega, el filtro de 138 px es una protección importante pero no suficiente.
- **Observado:** las métricas se calcularon sobre la partición de validación, que es también la que eligió `best.pt`; la partición de prueba no se usó.
- **Según el autor (de memoria):** la corrida de señales usada en el robot fue `run_20260605_1958`; los archivos no lo prueban, pero las dos corridas tienen métricas idénticas.

Detalle en [docs/06](docs/06-entrenamiento-y-resultados.md).

## Demostración y materiales

| Recurso | Enlace |
|---|---|
| Video del recorrido en pista | [YouTube Shorts](https://youtube.com/shorts/6VBvk0W6Z-g) |
| Video de presentación para Manchester Robotics | [YouTube](https://youtu.be/B2YqWBm43Xo?si=hOkRA7CFkx8W9yRq) |
| Reporte final (Evidencia 2) | [`reports/Reporte_Final_Bachata.pdf`](reports/Reporte_Final_Bachata.pdf) |
| Presentación final | [`reports/Presentacion_Final_Bachata.pdf`](reports/Presentacion_Final_Bachata.pdf) |
| Datasets, entrenamiento y ZIP de códigos | Enlaces de Google Drive en la última página del reporte (no verificados). Según el autor, los datasets descargados de ahí ya incluyen las aumentaciones; las imágenes originales sin aumentar no constan |

![Diagrama de control del robot de la presentación](assets/presentacion/diagrama_control_robot.png)

## Discrepancias documentadas

El reporte, la presentación y el código no siempre coinciden. Los más relevantes (lista completa en [docs/08](docs/08-discrepancias-y-trazabilidad.md)):

| Tema | Reporte / presentación | Código o figuras |
|---|---|---|
| mAP@0.5 | 0.962 (texto) | 0.9800 señales · 0.9950 semáforo (capturas) |
| Confianza de inferencia | 0.75 (presentación) | `conf=0.5` |
| Matriz de señales | «Diagonal perfecta de 1.00» | Conteos con 125 predicciones sobre fondo |
| Término derivativo | Dividido entre Δt | Diferencia por mensaje, sin dividir |
| Velocidad | v = v_max/(1 + α·\|e\|); zona lenta 0.05 m/s | Interpolación lineal; zona lenta 0.045 → 0.035 m/s |
| Tópico del semáforo | `/semaforo_detected` | `/semaforo_detectado` |
| Clases de señales | Seis (resumen) | Siete (incluye `forward`) |
| Tamaño de lote | 64 | 32 (metadatos de los `best.pt` y notebooks) |

El Reto de Canvas menciona JetBot, control difuso y simulación en ROS; el repositorio implementa Puzzlebot con PD y máquina de estados, y no contiene archivos de lógica difusa, simulación ni del webinar.

## Reproducibilidad y estructura

```text
2026_A_Puzzlebot_Reto_Manchester_Robotics_General/
├── README.md
├── LICENSE-STATUS.md
├── .gitignore · .gitattributes
├── assets/
│   ├── diagramas/           # Diagramas y gráficas (con fuentes .dot y .svg)
│   ├── fotos/               # Pista y semáforo
│   ├── presentacion/        # Figuras extraídas de la presentación
│   └── reporte/             # Figuras extraídas del reporte
├── course/                  # PDFs de Canvas (reto, contenidos, módulos)
├── docs/                    # Documentación técnica 01–09
├── provenance/              # Procedencia y sumas SHA-256
├── reports/                 # Reporte final y presentación
├── src/
│   ├── jetson/              # line_detecto.py, controller_node.py
│   └── pc/                  # yolo_pc_node.py, yolo_semaforo_node.py
└── training/
    ├── notebooks/           # Notebooks de Colab (sin clave de API)
    ├── metadatos_roboflow/  # Preprocesado, aumento y fechas de exportación de los datasets
    ├── captura/             # Scripts de captura de imágenes y extracción de fotogramas
    ├── senales/             # Corridas, pesos .pt y ONNX de señales
    └── semaforo/            # Corrida, pesos .pt y ONNX del semáforo
```

| Recurso | ¿Incluido? | Observación |
|---|:---:|---|
| Cuatro nodos Python | Sí | `src/` |
| Reporte, presentación y PDFs de Canvas | Sí | Sin portada |
| Pesos `best.pt` / `last.pt` / `best.onnx` | Sí | `training/`; hay que renombrarlos a `best_semaforo.pt` y `best-mix-dataset.pt` para los nodos |
| Notebooks de entrenamiento | Sí | `training/notebooks/`, sin clave de API |
| Datasets | No | Ya no disponibles en Roboflow; el Drive del reporte tiene versiones ya aumentadas (según el autor) y no consta una copia de los originales sin aumentar |
| Paquete ROS 2, `launch`, `requirements.txt` | No | Los nodos son scripts independientes |
| Nodo de cámara y puente a la Hackerboard | No | Stack propio del Puzzlebot |
| Versión de ROS 2 y Python en el robot | No consta | Ultralytics 8.4.60 y PyTorch 2.11 en Colab (notebooks) |

## Limitaciones y trabajo futuro

1. Añadir un *watchdog*: si `/line_error` deja de llegar, el controlador conserva el último comando.
2. Sustituir los `except: pass` por registros de error en visión y nodos YOLO.
3. Dar a `stop` una espera temporizada en lugar de depender de que la señal deje de verse.
4. Exigir varias detecciones consecutivas antes de iniciar un giro ciego.
5. Cerrar el giro con odometría o IMU en lugar de un tiempo fijo.
6. Convertir `conf`, la altura mínima y la ruta de los pesos en parámetros ROS.
7. Empaquetar el sistema (paquete ROS 2 y `launch`) y registrar mediciones con rosbags.
8. Evaluar los modelos en la partición de prueba y separar los videos entre particiones.

Detalle y tipificación de cada punto en [docs/09](docs/09-limitaciones-y-trabajo-futuro.md).

## Créditos y permisos

Proyecto desarrollado por el **Equipo Bachata** en la unidad TE3002B · Implementación de robótica inteligente, Tecnológico de Monterrey, con **Manchester Robotics** como socio formador técnico. Repositorio y documentación mantenidos por **Erik**. Las portadas del reporte y de la presentación se retiraron para no exponer datos personales del equipo.

Este repositorio no declara una licencia; consulta [`LICENSE-STATUS.md`](LICENSE-STATUS.md) antes de redistribuir material del curso.

---

<div align="center">
  <sub><strong>Puzzlebot · Navegación autónoma con visión distribuida</strong></sub><br>
  <sub>ROS 2 · Jetson Nano · YOLOv8n · OpenCV · Python</sub>
</div>
