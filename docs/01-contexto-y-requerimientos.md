# 01 · Contexto del reto y requerimientos

[← Volver al README](../README.md) · Siguiente: [02 Arquitectura](02-arquitectura-del-sistema.md)

## Origen del trabajo

El proyecto corresponde a la unidad de formación **TE3002B · Implementación de robótica inteligente (Gpo 501)** del Tecnológico de Monterrey, cursada en Canvas (`experiencia21.tec.mx`). El socio formador técnico fue **Manchester Robotics**: las actividades semanales y la rúbrica del reto aparecen en Canvas como «Reto semanal 1–6. Manchester Robotics». El equipo se registró como **Equipo Bachata**.

Los tres PDFs exportados de Canvas se conservan en [`../course/`](../course/README.md). Este documento resume lo que dicen y lo contrasta con lo que el repositorio contiene.

## Qué pide el Reto en Canvas

| Elemento | Texto del Reto (resumen) |
|---|---|
| Tema | Navegación autónoma de vehículos con visión computacional, aprendizaje profundo y control inteligente. |
| Plataforma | Kit JetBot de NVIDIA con Jetson Nano; simulación en ROS. |
| Control | «Métodos de control difuso» y redes neuronales profundas para la información visual. |
| Entorno de prueba | Escenario a escala con caminos, cruces, curvas y obstáculos. |
| Etapa 1 | Investigación bibliográfica, familiarización con plataformas y modelación del robot. |
| Etapa 2 | Construcción, integración de sensores/actuadores, visión, aprendizaje profundo y control; simulación en ROS en paralelo. |
| Etapa 3 | Pruebas en ambiente a escala y presentación formal ante el socio formador. |
| Actividad adicional | Webinar educativo (ODS 4) para jóvenes interesados en robótica e IA. |
| Ética | Reflexión sobre problemas morales de la conducción autónoma (módulo 6, ODS 11). |

Evidencias de competencia listadas en Canvas: examen argumentativo y **reporte escrito del proyecto** (Evidencia 2), cuyo PDF está en [`../reports/`](../reports/README.md).

## Módulos del curso relacionados con el proyecto

| Módulo | Contenido relevante para el reto |
|---|---|
| 1 · Robots móviles terrestres | Cinemática diferencial, control de posición, seguimiento de trayectorias, SLAM, planeación. |
| 2 · Visión computacional | Segmentación, caracterización de regiones, seguimiento de caminos, detección de objetos. |
| 3 · Aprendizaje profundo | Redes neuronales, CNN, regularización, hiperparámetros. |
| 4 · (actividades Puzzlebot) | Configuración inicial del Puzzlebot, cálculo del error de un robot diferencial, visión con ROS, seguidor de líneas y velocidad de transmisión. En Canvas estas actividades aparecen bajo el encabezado «Módulo 4 – Vehículos aéreos no tripulados / Actividades Prof. Rigoberto». |
| 5 · Control inteligente | Lógica difusa y probabilidad (actividades 5.1–5.5). |
| 6 · Ética | Ética profesional, ética de la IA y dilema social de los vehículos autónomos. |

## Reto implementado frente a reto descrito (observado)

El Reto de Canvas describe un contexto general (JetBot, control difuso, simulación en ROS, webinar). El sistema que documenta este repositorio es el **mini reto de Manchester Robotics con el Puzzlebot**: seguidor de línea, detección de señales y semáforos con YOLO y una máquina de estados. La siguiente tabla separa lo que **se encuentra** en el repositorio de lo que **no**:

| Requerimiento descrito | ¿Evidencia en este repositorio? |
|---|---|
| Robot móvil con visión navegando de forma autónoma | Sí: código de los cuatro nodos, reporte y video (enlaces en el reporte). |
| Redes neuronales profundas para visión | Sí: dos modelos YOLOv8n documentados (los pesos `.pt` **no** están incluidos). |
| Control clásico del seguimiento | Sí: controlador PD y máquina de estados. |
| Control difuso / neuro-difuso | No: ningún archivo del repositorio implementa lógica difusa. |
| Simulación del robot en ROS | No: no hay archivos de simulación. |
| Webinar educativo | No: no hay material del webinar. |
| Archivo «Requerimientos Manchester Robotics» y retos semanales 1–6 | No: solo aparecen sus títulos y fechas en el PDF de módulos. |

Esto no implica que no se hayan realizado en el curso; solo que **no hay evidencia de ellos en lo que se cargó**.

## Pista y escenario

La presentación muestra una pista modular de cartón con rectas, curvas y una zona punteada que funciona como intersección, donde se prueban semáforos y señales.

![Piezas modulares de la pista](../assets/presentacion/piezas_pista.png)

<p align="center"><img src="../assets/fotos/puzzlebot_pista.jpg" alt="Puzzlebot sobre la pista de pruebas" width="320"></p>

Los semáforos usados son módulos de tres LED (rojo, amarillo, verde) controlables con Arduino UNO o ESP32 según el reporte:

<p align="center">
  <img src="../assets/fotos/semaforo_rojo.png" width="150" alt="Semáforo en rojo">
  <img src="../assets/fotos/semaforo_amarillo.png" width="150" alt="Semáforo en amarillo">
  <img src="../assets/fotos/semaforo_verde.png" width="150" alt="Semáforo en verde">
</p>

## Señales de tránsito

Las ilustraciones de entrenamiento corresponden a las señales **stop, giro a la izquierda, giro a la derecha, obra (construction), rotonda (roundabout) y ceda el paso (give way)**. El modelo detecta además la clase **forward** (Ahead Only), de modo que son **siete clases** (véase [08](08-discrepancias-y-trazabilidad.md)).

![Señales de entrenamiento](../assets/reporte/senales_ilustracion.png)
