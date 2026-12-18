#!/usr/bin/env python3

# Se importan las librerías base de ROS 2 para la ejecución del nodo
import rclpy
from rclpy.node import Node
# Se importan mensajes de imagen cruda, comprimida y tipos de datos numéricos estándar
from sensor_msgs.msg import Image, CompressedImage
from std_msgs.msg import Float32
# Se importa el perfil de calidad de servicio para lectura directa de sensores
from rclpy.qos import qos_profile_sensor_data
from cv_bridge import CvBridge
import cv2
import numpy as np

# Se importan las utilidades para la gestión de múltiples hilos de ejecución concurrentes (Multi-Threading)
from rclpy.callback_groups import MutuallyExclusiveCallbackGroup
from rclpy.executors import MultiThreadedExecutor

class VisionPipelineNode(Node):

    def __init__(self):
        # Se define la creación del nodo enfocado a tareas de visión local dentro de la Jetson Nano
        super().__init__('vision_node')
        self.bridge = CvBridge()
        
        # Se crea un grupo de callbacks de exclusión mutua para independizar el hilo del seguidor de línea
        cb_group_follower = MutuallyExclusiveCallbackGroup()
        
        # Se declaran los publicadores para enviar el error del camino y las imágenes comprimidas de depuración
        self.error_pub = self.create_publisher(Float32, '/line_error', 10)
        self.debug_pub = self.create_publisher(CompressedImage, '/vision_debug/compressed', 10)
        
        # Publicadores de transmisión de video optimizados para el procesamiento asíncrono en la PC remota
        self.semaforo_video_pub = self.create_publisher(CompressedImage, '/video_source/semaforo/compressed', 10)
        self.senales_video_pub = self.create_publisher(CompressedImage, '/video_source/senales/compressed', 10)
        
        # Se establece la suscripción al tópico de video crudo capturado por la cámara física
        self.img_sub = self.create_subscription(
            Image, 
            '/video_source/raw', 
            self.callback, 
            qos_profile_sensor_data,
            callback_group=cb_group_follower
        )
        
        # Variables persistentes para el control y la retención del camino en giros complejos
        self.ultimo_error_conocido = 0.0 
        self.last_base_x = 160 
        self.contador_perdido = 0       
        
        self.last_promedio_x = 160
        self.last_cy_promedio = 120
        
        # Matrices convolucionales (kernels) para mejorar el contraste de bordes y operaciones morfológicas
        self.kernel_sharpen = np.array([[-1, -1, -1],
                                        [-1,  9, -1],
                                        [-1, -1, -1]])
        self.kernel_morph = np.ones((3, 3), np.uint8)
        
        # Contador incremental de cuadros procesados
        self.frame_counter = 0
        self.get_logger().info("Visión Jetson: Envíos independientes con PRIORIDAD DE RECUPERACIÓN CENTRAL listos.")

    def callback(self, msg):
        try:
            # Se transforma el mensaje de ROS a una matriz BGR compatible con la suite OpenCV
            raw_frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
            # Se aplica una rotación de 180 grados debido a la disposición física de montaje de la cámara
            raw_frame = cv2.rotate(raw_frame, cv2.ROTATE_180)
            
            self.frame_counter += 1
            
            # ======================================================================
            # TRANSMISIÓN SEPARADA Y COMPRIMIDA A 3 HZ (AHORRO CRÍTICO DE ANCHO DE BANDA)
            # ======================================================================
            # Se ejecuta un diezmado para transmitir hacia la PC únicamente 1 de cada 10 cuadros recibidos
            if self.frame_counter % 10 == 0:
                pc_frame = cv2.resize(raw_frame, (640, 480))
                h_pc, w_pc = pc_frame.shape[:2]

                # Segmentación de Regiones de Interés (ROIs) laterales para aislar elementos del entorno
                ancho_franja = 160
                franja_izq = pc_frame[:, 0:ancho_franja]              # ROI Izquierda enfocada a Semáforos
                franja_der = pc_frame[:, w_pc - ancho_franja:w_pc]    # ROI Derecha enfocada a Señales Viales

                # Se establece una calidad de compresión JPEG balanceada al 70%
                encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 70] 

                # 1. Empaquetado y publicación comprimida de la zona correspondiente al semáforo
                _, buffer_izq = cv2.imencode('.jpg', franja_izq, encode_param)
                msg_semaforo = CompressedImage()
                msg_semaforo.header = msg.header
                msg_semaforo.format = "jpeg"
                msg_semaforo.data = buffer_izq.tobytes()
                self.semaforo_video_pub.publish(msg_semaforo)

                # 2. Empaquetado y publicación comprimida de la zona correspondiente a señales de tráfico
                _, buffer_der = cv2.imencode('.jpg', franja_der, encode_param)
                msg_senales = CompressedImage()
                msg_senales.header = msg.header
                msg_senales.format = "jpeg"
                msg_senales.data = buffer_der.tobytes()
                self.senales_video_pub.publish(msg_senales)

            # ======================================================================
            # 3. ALGORITMO DEL SEGUIDOR DE LÍNEA LOCAL (EJECUCIÓN INTERNA A 30 FPS)
            # ======================================================================
            # Se escala la imagen a una resolución de 320x240 píxeles para acelerar el procesamiento en la CPU
            frame = cv2.resize(raw_frame, (320, 240))
            # Se recorta la mitad inferior del plano para centrar el análisis sobre la pista próxima al robot
            roi = frame[120:240, 0:320]
            # Se atenúa el brillo para contrarrestar efectos nocivos causados por destellos lumínicos
            roi = cv2.convertScaleAbs(roi, alpha=0.85, beta=0)

            h_roi, w_roi = roi.shape[:2]
            debug_frame = roi.copy()

            # Pipeline de filtrado digital: escala de grises, desenfoque gaussiano y realce de bordes (Sharpening)
            gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
            blurred = cv2.GaussianBlur(gray, (3, 3), 0)
            sharpened = cv2.filter2D(blurred, -1, self.kernel_sharpen)
            # Se segmenta mediante umbralización binaria inversa para destacar componentes oscuros (línea negra)
            _, mask = cv2.threshold(sharpened, 100, 255, cv2.THRESH_BINARY_INV)
            # Se aplica una apertura morfológica para purgar ruido aislado o pixeles espurios
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, self.kernel_morph)

            # Se anulan los extremos laterales de la máscara para descartar interferencias ajenas a la pista
            mask[:, 0:5] = 0
            mask[:, (w_roi - 5):w_roi] = 0
            debug_frame[mask == 255] = [0, 0, 150] 

            # Detección de intersecciones masivas analizando la densidad de contornos concurrentes
            interseccion_detectada = False
            contornos_totales, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            contador_bloques = sum(1 for c in contornos_totales if cv2.contourArea(c) > 40)
            
            if contador_bloques >= 3:
                interseccion_detectada = True

            # División vertical en 6 ventanas deslizantes horizontales para el mapeo de la trayectoria
            num_ventanas = 6
            alto_ventana = h_roi // num_ventanas
            trayectoria = []
            
            # CORRECCIÓN DE PÉRDIDA: Si el objeto se extravía por más de 4 cuadros, se fuerza la búsqueda al centro
            if self.contador_perdido < 4:
                ultimo_x_valido = self.last_base_x
            else:
                ultimo_x_valido = w_roi // 2

            if interseccion_detectada:
                ultimo_x_valido = w_roi // 2

            # Bucle de exploración iterativa por cada ventana horizontal (de abajo hacia arriba)
            for i in range(num_ventanas):
                y_end = h_roi - (i * alto_ventana)
                y_start = y_end - alto_ventana
                cy_global = y_start + (alto_ventana // 2)

                # Configuración dinámica del centro de búsqueda y tolerancias según el nivel de la ventana
                if i == 0:
                    x_referencia = ultimo_x_valido
                    limite_actual = 65 
                elif i == 1:
                    x_referencia = trayectoria[0][0]
                    limite_actual = 55 
                else:
                    # En niveles superiores se estima la tendencia de la curva basándose en la inclinación previa
                    dx_real = trayectoria[-1][0] - trayectoria[-2][0]
                    dx_suave = int(dx_real * 0.75) 
                    x_referencia = trayectoria[-1][0] + dx_suave
                    limite_actual = min(85, 50 + (i * 7))

                x_referencia = max(5, min(x_referencia, w_roi - 5))

                # Extracción del segmento horizontal bajo análisis dentro de la máscara binaria
                mask_slice = mask[y_start:y_end, 0:w_roi]
                contours, _ = cv2.findContours(mask_slice, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                
                mejor_cx = None
                menor_distancia = float('inf')

                # Búsqueda local estándar orientada al contorno más cercano al punto estimado
                for c in contours:
                    if cv2.contourArea(c) > 35: 
                        M = cv2.moments(c)
                        if M["m00"] != 0:
                            cx = int(M["m10"] / M["m00"])
                            distancia = abs(cx - x_referencia)
                            if distancia < limite_actual and distancia < menor_distancia:
                                menor_distancia = distancia
                                mejor_cx = cx

                # ── ESTRATEGIA DE RECUPERACIÓN ANTE SALIDAS DE GIROS FORZADOS ──
                # Si la ventana base queda vacía tras un giro ciego, se pesca el contorno central de la recta
                if i == 0 and mejor_cx is None:
                    centro_pista = w_roi // 2 
                    limite_recuperacion = 95  # Tolerancia ampliada para reenganchar la línea central
                    for c in contours:
                        if cv2.contourArea(c) > 35:
                            M = cv2.moments(c)
                            if M["m00"] != 0:
                                cx = int(M["m10"] / M["m00"])
                                dist_al_centro = abs(cx - centro_pista)
                                if dist_al_centro < limite_recuperacion and dist_al_centro < menor_distancia:
                                    menor_distancia = dist_al_centro
                                    mejor_cx = cx
                    if mejor_cx is not None:
                        x_referencia = mejor_cx # Se actualiza la referencia espacial de las ventanas superiores

                # Integración del punto al vector de trayectoria o extrapolación virtual en caso de fallas puntuales
                if mejor_cx is not None:
                    trayectoria.append((mejor_cx, cy_global))
                    ultimo_x_valido = mejor_cx
                else:
                    if i > 1 and i < (num_ventanas - 1):
                        dx_falso = trayectoria[-1][0] - trayectoria[-2][0]
                        x_virtual = trayectoria[-1][0] + int(dx_falso * 0.5)
                        x_virtual = max(5, min(x_virtual, w_roi - 5))
                        trayectoria.append((x_virtual, cy_global))
                        ultimo_x_valido = x_virtual
                    else:
                        break 

            # Consolidación final del cálculo del error espacial basándose en los puntos recolectados
            if len(trayectoria) > 0:
                self.contador_perdido = 0
                self.last_base_x = trayectoria[0][0]

                for i in range(len(trayectoria)):
                    cv2.circle(debug_frame, trayectoria[i], 4, (0, 255, 0), -1) 
                
                # Se aplica un promedio ponderado dando mayor peso matemático a las ventanas superiores (proyección)
                num_puntos = len(trayectoria)
                pesos = [(j + 1.0) for j in range(num_puntos)] 
                suma_ponderada = sum(trayectoria[j][0] * pesos[j] for j in range(num_puntos))
                promedio_x = suma_ponderada / sum(pesos)
                # Normalización del error final en un espectro continuo comprendido entre -1.0 y +1.0
                error_calculado = float(promedio_x - (w_roi / 2)) / (w_roi / 2)
                
                if interseccion_detectada:
                    error_val = (self.ultimo_error_conocido * 0.85) + (error_calculado * 0.15)
                    text = f"Int_Recta: {error_val:.3f}"
                else:
                    error_val = error_calculado
                    # Amplificación de la respuesta en curvas pronunciadas para agilizar la acción correctora
                    if abs(error_val) > 0.15:
                        error_val *= 1.15
                        error_val = max(-1.0, min(error_val, 1.0)) 
                    text = f"Error: {error_val:.3f}"
                
                self.ultimo_error_conocido = error_val
                cy_promedio = sum([pt[1] for pt in trayectoria]) // len(trayectoria)
                self.last_promedio_x = promedio_x
                self.last_cy_promedio = cy_promedio
                cv2.circle(debug_frame, (int(promedio_x), int(cy_promedio)), 6, (255, 0, 0), -1)
                
            else:
                # Lógica de memoria histórica para mantener el giro si el robot pierde la línea por completo
                self.contador_perdido += 1
                if abs(self.ultimo_error_conocido) > 0.25:
                    error_val = self.ultimo_error_conocido
                    text = f"Mem Giro: {error_val:.3f}"
                    cv2.circle(debug_frame, (int(self.last_promedio_x), int(self.last_cy_promedio)), 6, (255, 0, 0), -1)
                else:
                    # Amortiguación exponencial del error hacia cero para buscar la línea de forma estable
                    self.ultimo_error_conocido *= 0.85
                    error_val = self.ultimo_error_conocido
                    text = f"Buscando... {error_val:.3f}"
                    self.last_promedio_x = (self.last_promedio_x * 0.8) + ((w_roi / 2) * 0.2)
                    cv2.circle(debug_frame, (int(self.last_promedio_x), int(self.last_cy_promedio)), 6, (255, 0, 0), -1)

            # Publicación formal del error hacia el bus del controlador principal
            self.error_pub.publish(Float32(data=error_val))
            cv2.putText(debug_frame, text, (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 2)
            
            # Envío periódico del flujo de video de depuración a baja tasa para inspección visual externa
            if self.frame_counter % 6 == 0:  
                encode_param_debug = [int(cv2.IMWRITE_JPEG_QUALITY), 60] 
                _, debug_buffer = cv2.imencode('.jpg', debug_frame, encode_param_debug)
                comp_msg = CompressedImage()
                comp_msg.header = msg.header
                comp_msg.format = "jpeg"
                comp_msg.data = debug_buffer.tobytes()
                self.debug_pub.publish(comp_msg)

        except Exception:
            pass

def main(args=None):
    rclpy.init(args=args)
    node = VisionPipelineNode()
    # Se genera un ejecutor multihilo con 2 hilos para procesar las llamadas concurrentemente en la Jetson Nano
    executor = MultiThreadedExecutor(num_threads=2)
    executor.add_node(node)
    try:
        executor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
