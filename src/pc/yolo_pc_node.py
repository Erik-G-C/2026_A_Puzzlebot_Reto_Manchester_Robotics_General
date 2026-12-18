#!/usr/bin/env python3

# Se importan las librerías del sistema y soporte para tensores
import torch
# Se importa la biblioteca de Ultralytics para la gestión del modelo de visión artificial YOLO
from ultralytics import YOLO
# Se importan los módulos esenciales de ROS 2 para la creación y gestión de nodos
import rclpy
from rclpy.node import Node
# Se importan los tipos de mensajes estándar para imágenes comprimidas y cadenas de texto
from sensor_msgs.msg import CompressedImage
from std_msgs.msg import String
# Se importa CvBridge para realizar la conversión entre imágenes de ROS e imágenes de OpenCV
from cv_bridge import CvBridge
# Se importa la librería de visión artificial OpenCV
import cv2
# Se importa la librería de tiempo para gestionar retardos y mediciones de rendimiento
import time

# Se importan los perfiles de Calidad de Servicio (QoS) para configurar la comunicación de datos
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy

class YoloPCNode(Node):

    def __init__(self):
        # Se inicializa el nodo de ROS 2 bajo el nombre de 'yolo_pc_node'
        super().__init__('yolo_pc_node')
        # Se instancia el objeto puente para la conversión de formatos de imagen
        self.bridge = CvBridge()
        
        # Se define la ruta absoluta del archivo que contiene los pesos entrenados del modelo YOLO
        ruta_modelo = '/home/<usuario>/Downloads/best-mix-dataset.pt'
        # Se envía un mensaje informativo al log indicando el inicio de la carga del modelo
        self.get_logger().info('Cargando modelo YOLO en la PC...')
        # Se carga el modelo YOLO utilizando la ruta establecida
        self.model = YOLO(ruta_modelo)
        
        # Se inicializan las variables de estado para el seguimiento interno de la señal detectada
        self.ultima_senal = "ninguna"
        self.ultima_senal_impresa = "ninguna"

        # ── UMBRAL DE DISTANCIA (TAMAÑO DE LA ROI / CAJA DE DETECCIÓN) ───────────
        # Se establece la altura mínima en píxeles que debe poseer la caja para considerarse válida
        self.MIN_ALTO_BOX = 138
        # ─────────────────────────────────────────────────────────────────────────
        
        # Se inicializa la variable que almacenará el cuadro de video más reciente
        self.latest_frame = None
        
        # Se define el perfil de QoS optimizado para flujos de datos continuos o de tipo "Best Effort"
        qos_profile = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT, 
            history=HistoryPolicy.KEEP_LAST,
            depth=1
        )
        
        # Se crea la suscripción al tópico de imágenes comprimidas provenientes de la cámara (Región de Señales)
        self.subscription = self.create_subscription(
            CompressedImage,
            'video_source/senales/compressed',
            self.compressed_image_callback,
            qos_profile)
            
        # Se crean los publicadores para enviar la señal detectada y la imagen de depuración anotada
        self.publisher_datos = self.create_publisher(String, '/senal_detectada', 10)
        self.publisher_debug = self.create_publisher(CompressedImage, '/yolo_debug/compressed', 10)

        # ── TIMER DE INFERENCIA (AJUSTADO A 3 Hz) ─────────────────────────────────
        # Se configura un temporizador periódico para ejecutar la inferencia cada 0.333 segundos
        self.timer = self.create_timer(0.333, self.timer_callback)
        # ─────────────────────────────────────────────────────────────────────────

        # Se registra en el log la confirmación de la frecuencia y la activación del nodo
        self.get_logger().info(
            "PC YOLO: Timer optimizado a 3 Hz. Publicación de estado única activada."
        )

    def compressed_image_callback(self, msg):
        try:
            # Se convierte el mensaje de imagen comprimida de ROS a una matriz compatible con OpenCV (BGR8)
            self.latest_frame = self.bridge.compressed_imgmsg_to_cv2(msg, desired_encoding='bgr8')
        except Exception:
            # Se ignoran las excepciones en caso de corrupción de datos durante la transmisión de la imagen
            pass

    def timer_callback(self):
        # Se verifica la existencia de un cuadro de video válido antes de proceder
        if self.latest_frame is None:
            return
        
        # Se captura el tiempo de inicio para fines informativos de procesamiento
        t_inicio_procesamiento = time.time()
        # Se genera una copia del cuadro actual para evitar condiciones de carrera o mutaciones concurrentes
        frame_a_procesar = self.latest_frame.copy()
        
        try:
            # Se registra la marca de tiempo previa a la llamada de ejecución del modelo
            t_inicio_yolo = time.time()
            # Se ejecuta la predicción con un umbral de confianza del 50% y con el modo detallado desactivado
            resultados = self.model.predict(frame_a_procesar, conf=0.5, verbose=False)
            t_fin_yolo = time.time()

            # Se genera una versión visual del cuadro que incluye los cuadros delimitadores y etiquetas dibujadas
            anotado = resultados[0].plot()

            # Se inicializan las banderas de detección para el cuadro bajo análisis
            senal_valida_detectada = False
            nombre_clase_detectada = "ninguna"

            # Se evalúa si existen cajas delimitadoras detectadas en el resultado actual
            if len(resultados[0].boxes) > 0:
                # Se itera sobre cada una de las cajas de detección encontradas por YOLO
                for box in resultados[0].boxes:
                    # Se extraen las coordenadas cartesianas límites del cuadro delimitador
                    x1, y1, x2, y2 = box.xyxy[0].tolist()
                    # Se calcula el tamaño vertical de la caja de detección
                    alto_caja = y2 - y1 
                    # Se obtiene el identificador numérico de la clase y su nombre equivalente en cadena de texto
                    clase_id = int(box.cls[0])
                    nombre_clase = self.model.names[clase_id]
                    
                    # Se corrobora si la dimensión vertical cumple con la restricción de proximidad estipulada
                    if alto_caja >= self.MIN_ALTO_BOX:
                        nombre_clase_detectada = nombre_clase
                        senal_valida_detectada = True
                        # Se rompe el ciclo para priorizar la primera coincidencia válida que cumpla el criterio
                        break

            # Se gestiona la salida en consola del estado de detección únicamente ante cambios de valor
            if nombre_clase_detectada != self.ultima_senal_impresa:
                if nombre_clase_detectada == "ninguna":
                    self.get_logger().info("YOLO: Avanzando libremente...")
                else:
                    self.get_logger().info(f"YOLO: ¡Señal detectada a distancia correcta! -> '{nombre_clase_detectada.upper()}'")
                # Se actualiza la memoria del estado impreso para evitar duplicación de logs
                self.ultima_senal_impresa = nombre_clase_detectada

            # ── LÓGICA DE PUBLICACIÓN ÚNICA (PREVENCIÓN DE SATURACIÓN DE RED) ──────
            if senal_valida_detectada:
                # Se publica el estado únicamente en la transición inicial o si cambia la clase de la señal
                if nombre_clase_detectada != self.ultima_senal:
                    msg_datos = String()
                    msg_datos.data = nombre_clase_detectada
                    self.publisher_datos.publish(msg_datos)
                    self.ultima_senal = nombre_clase_detectada
            else:
                # Se publica la cadena "ninguna" una sola vez cuando el entorno vuelve a quedar despejado
                if self.ultima_senal != "ninguna":
                    msg_datos = String()
                    msg_datos.data = "ninguna"
                    self.publisher_datos.publish(msg_datos)
                    self.ultima_senal = "ninguna"
            
            # Se transforma el cuadro de video anotado a un mensaje de imagen comprimido en formato JPG
            comp_msg = self.bridge.cv2_to_compressed_imgmsg(anotado, dst_format='jpg')
            # Se publica el flujo visual de depuración en el tópico correspondiente
            self.publisher_debug.publish(comp_msg)

        except Exception:
            # Se mitigan fallas de ejecución o nulos durante la manipulación de arreglos numéricos
            pass

def main(args=None):
    # Se inicializa el subsistema de comunicaciones de ROS 2
    rclpy.init(args=args)
    # Se instancia el nodo ejecutor de YOLO para PC
    nodo = YoloPCNode()
    try:
        # Se bloquea el hilo principal para procesar las llamadas de retorno del nodo de forma continua
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        # Se gestiona la interrupción voluntaria por teclado de manera ordenada
        pass
    finally:
        # Se ejecuta el protocolo de destrucción del nodo y el cierre de la comunicación en ROS 2
        nodo.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
