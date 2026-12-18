#!/usr/bin/env python3
"""Extrae fotogramas espaciados de uno o varios videos (no requiere ROS).

Es el flujo que habría sido mejor que tomar fotos sueltas: grabar un video por
señal (y algunos con varias señales a la vez), extraer ~3 fotogramas por segundo
y usarlos como imágenes originales antes de etiquetar y aumentar.

    python3 extraer_frames_video.py videos/stop_01.mp4 videos/rojo_01.mp4 \
        --fps 3 --salida ~/dataset_raw

Si grabas con rosbag, convierte antes el bag a video o usa capturar_imagenes.py
con --intervalo 0.33.

IMPORTANTE: guarda el nombre del video en el de cada imagen. Al dividir en
train/valid/test hay que repartir por VIDEO (o por escena), no por imagen; si
no, fotogramas casi idénticos caen en particiones distintas y las métricas de
validación salen optimistas.
"""
import argparse
import os
import sys

import cv2


def indices_a_guardar(fps_video, total, fps_salida):
    """Índices de fotograma a conservar para obtener ~fps_salida por segundo."""
    paso = max(fps_video / fps_salida, 1.0)
    i, k = 0.0, []
    while round(i) < total:
        k.append(int(round(i)))
        i += paso
    return k


def extraer(ruta, fps_salida, salida, calidad):
    cap = cv2.VideoCapture(ruta)
    if not cap.isOpened():
        print(f'No se pudo abrir {ruta}', file=sys.stderr)
        return 0
    fps_video = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    base = os.path.splitext(os.path.basename(ruta))[0]
    destino = os.path.join(os.path.expanduser(salida), base)
    os.makedirs(destino, exist_ok=True)
    quiero = set(indices_a_guardar(fps_video, total, fps_salida))
    n = idx = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if idx in quiero:
            n += 1
            cv2.imwrite(os.path.join(destino, f'{base}_{idx:06d}.jpg'), frame,
                        [cv2.IMWRITE_JPEG_QUALITY, calidad])
        idx += 1
    cap.release()
    print(f'{ruta}: {n} fotogramas ({fps_video:.1f} fps de origen) -> {destino}')
    return n


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('videos', nargs='+')
    p.add_argument('--fps', type=float, default=3.0, help='Fotogramas por segundo a extraer (3)')
    p.add_argument('--salida', default='~/dataset_raw')
    p.add_argument('--calidad', type=int, default=95, help='Calidad JPEG')
    a = p.parse_args()
    total = sum(extraer(v, a.fps, a.salida, a.calidad) for v in a.videos)
    print(f'Total: {total} imágenes')


if __name__ == '__main__':
    main()
