# 05 · Controlador y máquina de estados (`controller_node.py`)

[← README](../README.md) · Anterior: [04](04-nodos-yolo-pc.md) · Siguiente: [06 Entrenamiento](06-entrenamiento-y-resultados.md)

Archivo: [`src/jetson/controller_node.py`](../src/jetson/controller_node.py) · Nodo: `controller_node` · Se ejecuta en la Jetson Nano.

## Entradas, salidas y temporización

| Elemento | Valor |
|---|---|
| Suscripciones | `/line_error` (BEST_EFFORT, profundidad 1), `/senal_detectada`, `/semaforo_detectado` |
| Publicación | `/cmd_vel` (`Twist`), mediante un temporizador a 15 Hz (`0.0666 s`) |
| Cálculo del PD | Dentro del callback de `/line_error` (a la cadencia de la visión) |
| Aplicación de v y ω | En el temporizador, con el último valor calculado |

![Lazo de control](../assets/reporte/lazo_control_reporte.png)

## Controlador PD

```text
Δe = e − e_anterior                       # por mensaje, sin dividir entre Δt
ω  = −(Kp · e + Kd · Δe)    con Kp = 0.35, Kd = 0.05
ω  = clip(ω, −0.5, +0.5) rad/s
v  = v_max − min(|e|, 1) · (v_max − v_min)
```

| Modo | v_max | v_min |
|---|---|---|
| Normal | 0.09 m/s | 0.08 m/s |
| Reducido | 0.045 m/s | 0.035 m/s |

![Ley de control](../assets/diagramas/ley_de_control.png)

Observaciones:

- **Hecho:** la velocidad lineal casi no varía con el error (0.01 m/s entre extremos); la corrección ocurre principalmente en ω.
- **Hecho:** con Δe = 0 y |e| ≤ 1, |ω| ≤ 0.35 rad/s; la saturación en 0.5 se alcanza con los giros forzados o con saltos bruscos del error.
- **Hecho:** el reporte escribe D = Kd·(e(t) − e(t−Δt))/Δt y v = v_max/(1 + α|e|); el código usa la diferencia sin dividir y una interpolación lineal.

## Filtro anti-glitch

Si |e| > 0.16, el controlador «bloquea» el signo del error. Un cambio de signo se considera ruido hasta que se repite más de 4 veces seguidas (mientras tanto se reutiliza el error previo). Tras más de 15 lecturas consecutivas con |e| ≤ 0.16, el bloqueo se libera.

## Máquina de estados

![Máquina de estados](../assets/diagramas/maquina_de_estados.png)

### Prioridades

| Prioridad | Estados | Efecto | Salida |
|---|---|---|---|
| 1 | `stop`, `rojo` | v = 0, ω = 0 | `stop`: cuando la señal deja de reportarse. `rojo`: solo con luz verde |
| 2 | `left_turn`, `right_turn` | Se sustituye el error real por −1.45 / +1.45 durante 2.65 s | Temporizador, luego `forward` |
| 3 | `give_way`, `construction`, `roundabout`, `amarillo` | Velocidad reducida 4.5 s | Temporizador, luego `forward` |
| — | `forward` | Seguimiento PD normal | — |

### Detalles de comportamiento (leídos del código)

- Durante una maniobra temporizada (giro o tramo lento), una señal vial nueva se ignora.
- El semáforo rojo se ignora durante un giro forzado, pero sí interrumpe un tramo lento.
- Con `stop` o `rojo` activos se descartan las demás señales viales.
- `stop` no tiene temporizador: el robot solo sale cuando YOLO deja de reportar la señal (altura de caja < 138 px o ausencia). Con el robot detenido y la señal a la misma distancia, la liberación depende de que la señal se retire o se tape; el reporte lo describe como detenido «hasta el cambio de estado físico de la pista».
- `rojo` se mantiene aunque la luz salga del campo visual; solo termina con verde.
- El fin de un giro o de un tramo lento se evalúa al recibir `/line_error` (giro) o en el temporizador (tramo lento).

## Giro forzado: verificación de consistencia (inferencia, no medición)

Con el error simulado ±1.45, la ley PD da |ω| = 0.35·1.45 + 0.05·Δe ≈ 0.51–0.58, que se satura a 0.5 rad/s. La velocidad lineal es v_min = 0.08 m/s porque |e| se limita a 1.

| Magnitud | Valor calculado |
|---|---|
| Velocidad angular comandada | 0.5 rad/s |
| Duración | 2.65 s |
| Cambio de rumbo comandado | 0.5 · 2.65 ≈ 1.33 rad ≈ **76°** |
| Radio de la trayectoria | v/ω = 0.08/0.5 = 0.16 m |
| Arco recorrido | 0.08 · 2.65 ≈ 0.21 m |

Es decir, el giro comandado es un **arco** de unos 76°, no un giro de 90° sobre el propio eje como indican el comentario del código y el reporte. Después del temporizador, el seguidor reengancha la línea. Esta cuenta supone que el robot realiza la velocidad comandada; no hay mediciones en el repositorio que la confirmen.

## Ausencia de vigilancia (hecho + riesgo)

Si `/line_error` deja de llegar, el temporizador sigue publicando el último v y ω calculados. El código no incluye un *watchdog* que detenga el robot por falta de datos. Combinado con los `except: pass` de los nodos de visión, un fallo silencioso de la visión mantendría el último comando. Es una recomendación de mejora, no un fallo observado durante las pruebas (véase [09](09-limitaciones-y-trabajo-futuro.md)).
