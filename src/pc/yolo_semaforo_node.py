#!/usr/bin/env python3

# Se importan los paquetes para compatibilidad con tensores en GPU
import torch
# Se carga el framework de visión computacional YOLO de Ultralytics
from ultralytics import YOLO
# Se importan las librerías base de ROS 2 para estructurar nodos
import rclpy
from rclpy.node import Node
# Se importan las estructuras de mensajes requeridas para cadenas de texto e imágenes en formato JPEG
from sensor_msgs.msg import CompressedImage
from std_msgs.msg import String
from cv_bridge import CvBridge
import cv2

# Se importan las definiciones de configuración para las comunicaciones en ROS 2
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy

class YoloSemaforoNode(Node):

    def __init__(self):
        # Se establece la inicialización del nodo dedicado de manera exclusiva al semáforo en la PC
        super().__init__('yolo_semaforo_node')
        self.bridge = CvBridge()
        
        # Ruta absoluta hacia los pesos optimizados del modelo detector de luces del semáforo
        ruta_modelo = '/home/<usuario>/Downloads/best_semaforo.pt'
        self.get_logger().info('Cargando modelo YOLO de SEMÁFOROS en la PC...')
        self.model = YOLO(ruta_modelo)
        
        # Variables internas de estado de publicación única para evitar saturar el flujo de la red
        self.ultima_senal = "ninguna"
        self.ultima_senal_impresa = "ninguna"
        # Dimensión vertical mínima en píxeles requerida para validar la caja delimitadora del semáforo
        self.MIN_ALTO_BOX = 138
        self.latest_frame = None
        
        # Configuración del perfil de comunicación no fiable orientada al flujo continuo de imágenes
        qos_profile = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT, 
            history=HistoryPolicy.KEEP_LAST,
            depth=1
        )
        
        # SUSCRIPCIÓN EXCLUSIVA DIRIGIDA A LA REGION DE INTERÉS IZQUIERDA (FLUJO DEL SEMÁFORO)
        self.subscription = self.create_subscription(
            CompressedImage,
            '/video_source/semaforo/compressed',
            self.compressed_image_callback,
            qos_profile)
            
        # Se estructuran los canales de salida para publicar los colores interpretados y el video de diagnóstico
        self.publisher_datos = self.create_publisher(String, '/semaforo_detectado', 10)
        self.publisher_debug = self.create_publisher(CompressedImage, '/yolo_semaforo_debug/compressed', 10)
        # Temporizador periódico configurado a una tasa de refresco fija de 3 Hz
        self.timer = self.create_timer(0.333, self.timer_callback)

    def compressed_image_callback(self, msg):
        try:
            # Descompresión y conversión de la franja izquierda de video a una matriz estándar de OpenCV
            self.latest_frame = self.bridge.compressed_imgmsg_to_cv2(msg, desired_encoding='bgr8')
        except Exception:
            pass

    def timer_callback(self):
        # Se detiene la rutina si la memoria intermedia del cuadro se encuentra vacía
        if self.latest_frame is None:
            return
        
        frame_a_procesar = self.latest_frame.copy()
        try:
            # Ejecución de la inferencia mediante YOLO con un umbral de confianza mínimo de aceptación del 50%
            resultados = self.model.predict(frame_a_procesar, conf=0.5, verbose=False)
            anotado = resultados[0].plot()

            senal_valida_detectada = False
            nombre_clase_detectada = "ninguna"

            # Evaluación e inspección de los bounding boxes generados por el modelo detector
            if len(resultados[0].boxes) > 0:
                for box in resultados[0].boxes:
                    x1, y1, x2, y2 = box.xyxy[0].tolist()
                    alto_caja = y2 - y1 
                    clase_id = int(box.cls[0])
                    nombre_clase = self.model.names[clase_id]
                    
                    # Verificación del cumplimiento del criterio geométrico mínimo de aceptación (distancia segura)
                    if alto_caja >= self.MIN_ALTO_BOX:
                        nombre_clase_detectada = nombre_clase
                        senal_valida_detectada = True
                        break

            # Emisión selectiva de estados en consola ante transiciones del sistema
            if nombre_clase_detectada != self.ultima_senal_impresa:
                if nombre_clase_detectada == "ninguna":
                    self.get_logger().info("YOLO Semáforo: Vía Libre...")
                else:
                    self.get_logger().info(f"YOLO Semáforo: ¡Luz detectada! -> '{nombre_clase_detectada.upper()}'")
                self.ultima_senal_impresa = nombre_clase_detectada

            # Envío controlado del color del semáforo para mitigar la redundancia de datos redundantes en la red
            if senal_valida_detectada:
                if nombre_clase_detectada != self.ultima_senal:
                    msg_datos = String()
                    msg_datos.data = nombre_clase_detectada
                    self.publisher_datos.publish(msg_datos)
                    self.ultima_senal = nombre_clase_detectada
            else:
                if self.ultima_senal != "ninguna":
                    msg_datos = String()
                    msg_datos.data = "ninguna"
                    self.publisher_datos.publish(msg_datos)
                    self.ultima_senal = "ninguna"
            
            # Conversión del plano gráfico anotado a formato binario comprimido para depuración remota
            comp_msg = self.bridge.cv2_to_compressed_imgmsg(anotado, dst_format='jpg')
            self.publisher_debug.publish(comp_msg)
        except Exception:
            pass

def main(args=None):
    rclpy.init(args=args)
    nodo = YoloSemaforoNode()
    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    finally:
        nodo.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
