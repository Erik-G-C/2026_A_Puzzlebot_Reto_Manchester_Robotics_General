#!/usr/bin/env python3
"""Captura de imágenes para el dataset: guarda un fotograma cada N segundos.

Reconstrucción del procedimiento que usó el equipo (teleoperar el Puzzlebot y
tomar una foto cada ~2 s). El script original se perdió; este es nuevo y NO es
el código original.

Se ejecuta en la Jetson (o en cualquier equipo con ROS 2) mientras se mueve el
robot con teleop:

    python3 capturar_imagenes.py --etiqueta stop --carpeta ~/dataset_raw
    python3 capturar_imagenes.py --etiqueta semaforo_rojo --intervalo 1.0

Se suscribe por omisión a /video_source/raw (sensor_msgs/Image), el mismo
tópico que usa line_detecto.py. Con --comprimido usa sensor_msgs/CompressedImage.
Por omisión cada foto se procesa igual que line_detecto.py antes de enviar los
recortes a YOLO: rotación de 180° (montaje de la cámara) y reescala a 640x480.
Así las imágenes de entrenamiento se ven como las ve el modelo en el robot. Usa
--sin-rotar si el tópico ya llega derecho. Con --franja izquierda|derecha se guarda
solo la franja de 160x480 px que el robot envía a cada nodo YOLO.
Ctrl+C para terminar; al final imprime cuántas imágenes se guardaron.
"""
import argparse
import os
import time
from datetime import datetime


class Muestreador:
    """Decide cuándo guardar. Lógica separada de ROS para poder probarla sola."""

    def __init__(self, intervalo):
        self.intervalo = intervalo
        self.ultimo = None

    def debe_guardar(self, ahora):
        if self.ultimo is None or ahora - self.ultimo >= self.intervalo:
            self.ultimo = ahora
            return True
        return False


def preparar(frame, rotar=True, franja='ninguna'):
    """Misma geometría que line_detecto.py: rota 180°, reescala a 640x480 y recorta.

    Separada de ROS para poder probarla sola.
    """
    import cv2
    if rotar:
        frame = cv2.rotate(frame, cv2.ROTATE_180)
    frame = cv2.resize(frame, (640, 480))
    if franja == 'izquierda':
        frame = frame[:, 0:160]
    elif franja == 'derecha':
        frame = frame[:, 640 - 160:640]
    return frame


def construir_nodo(args):
    import cv2
    import numpy as np
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import CompressedImage, Image

    class NodoCaptura(Node):
        def __init__(self):
            super().__init__('captura_dataset')
            self.args = args
            self.muestreador = Muestreador(args.intervalo)
            self.contador = 0
            self.sesion = datetime.now().strftime('%Y%m%d_%H%M%S')
            self.carpeta = os.path.join(os.path.expanduser(args.carpeta), args.etiqueta)
            os.makedirs(self.carpeta, exist_ok=True)
            if args.comprimido:
                self.create_subscription(CompressedImage, args.topico, self.cb_comprimida,
                                         qos_profile_sensor_data)
            else:
                from cv_bridge import CvBridge
                self.bridge = CvBridge()
                self.create_subscription(Image, args.topico, self.cb_cruda,
                                         qos_profile_sensor_data)
            self.get_logger().info(
                f'Guardando en {self.carpeta} cada {args.intervalo} s desde {args.topico}')

        def cb_cruda(self, msg):
            if self.muestreador.debe_guardar(time.monotonic()):
                self.guardar(self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8'))

        def cb_comprimida(self, msg):
            if self.muestreador.debe_guardar(time.monotonic()):
                frame = cv2.imdecode(np.frombuffer(msg.data, np.uint8), cv2.IMREAD_COLOR)
                if frame is not None:
                    self.guardar(frame)

        def guardar(self, frame):
            self.contador += 1
            nombre = f'{self.args.etiqueta}_{self.sesion}_{self.contador:05d}.jpg'
            frame = preparar(frame, not self.args.sin_rotar, self.args.franja)
            cv2.imwrite(os.path.join(self.carpeta, nombre), frame,
                        [cv2.IMWRITE_JPEG_QUALITY, 95])
            self.get_logger().info(f'{nombre}')
            if self.args.maximo and self.contador >= self.args.maximo:
                self.get_logger().info('Se alcanzó --maximo; terminando.')
                raise KeyboardInterrupt

    rclpy.init()
    return rclpy, NodoCaptura()


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--etiqueta', required=True,
                   help='Clase o escena que se está grabando (subcarpeta y prefijo del nombre)')
    p.add_argument('--carpeta', default='~/dataset_raw', help='Carpeta base de salida')
    p.add_argument('--intervalo', type=float, default=2.0, help='Segundos entre fotos (2.0)')
    p.add_argument('--topico', default='/video_source/raw', help='Tópico de la cámara')
    p.add_argument('--comprimido', action='store_true',
                   help='El tópico es sensor_msgs/CompressedImage')
    p.add_argument('--sin-rotar', action='store_true',
                   help='No rotar 180° (por omisión se rota, como hace line_detecto.py)')
    p.add_argument('--franja', choices=['ninguna', 'izquierda', 'derecha'], default='ninguna',
                   help='Guardar solo la franja de 160x480 que se envía a YOLO (semáforo=izquierda, señales=derecha)')
    p.add_argument('--maximo', type=int, default=0, help='Parar tras N fotos (0 = sin límite)')
    args = p.parse_args()

    rclpy, nodo = construir_nodo(args)
    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    finally:
        print(f'Imágenes guardadas: {nodo.contador} en {nodo.carpeta}')
        nodo.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
