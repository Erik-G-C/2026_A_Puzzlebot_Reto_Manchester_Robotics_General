#!/usr/bin/env python3

# Se importan los módulos base para el funcionamiento de nodos en ROS 2
import rclpy
from rclpy.node import Node
# Se importan las tipologías de mensajes para transferencia de flotantes, textos y comandos de velocidad
from std_msgs.msg import Float32, String
from geometry_msgs.msg import Twist
# Se cargan los componentes para la estructuración de la calidad de servicio
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy

class StateMachineController(Node):

    def __init__(self):
        # Se establece la creación del nodo encargado del control centralizado y toma de decisiones
        super().__init__('controller_node')
        
        # Se configura un perfil QoS con política "Best Effort" para minimizar la latencia en la recepción del error
        qos_control = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=1
        )
        
        # Se define el canal de publicación para los comandos cinemáticos de movimiento del robot
        self.cmd_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        # Se realiza la suscripción al error posicional provisto por el algoritmo de visión
        self.error_sub = self.create_subscription(Float32, '/line_error', self.error_cb, qos_control)
        
        # ── SUSCRIPTORES PROVENIENTES DE AMBAS REDES DE LA PC ──
        # Se generan los receptores para captar las detecciones asíncronas de señales y semáforos
        self.senal_sub = self.create_subscription(String, '/senal_detectada', self.senal_cb, 10)
        self.semaforo_sub = self.create_subscription(String, '/semaforo_detectado', self.semaforo_cb, 10)
        
        # Se guardan variables de persistencia para registrar los últimos valores captados en la red
        self.ultima_senal_recibida = "ninguna"
        self.ultimo_semaforo_recibido = "ninguna"

        # Parámetros cinemáticos límites y ganancias fijas del bucle de control PD
        self.v_max_normal = 0.09
        self.v_min_normal = 0.08
        self.w_limite = 0.5
        self.kp = 0.35      
        self.kd = 0.05      
        
        # Variables de memoria histórica del error y filtros para mitigación de anomalías visuales (glitches)
        self.last_error = 0.0
        self.direccion_bloqueada = 0  
        self.lecturas_en_recta = 0   
        self.conteo_glitch = 0        

        # Inicialización de estados de la máquina y banderas asociadas a las maniobras en lazo abierto
        self.estado_actual = "forward" 
        self.en_maniobra_giro = False
        self.tiempo_inicio_giro = 0.0
        
        # Banderas e intervalos temporales correspondientes a los sectores con restricción de velocidad
        self.en_maniobra_velocidad = False
        self.tiempo_inicio_velocidad = 0.0
        self.duracion_estados_lentos = 4.5  

        # Inicialización de las variables dinámicas de velocidad angular y magnitud del error
        self.abs_error_actual = 0.0
        self.w_calculada_base = 0.0

        # Se inicializa el bucle temporal del controlador a una tasa periódica fija de 15 Hz (~0.0666 s)
        self.control_timer = self.create_timer(0.0666, self.control_timer_callback)
        # Se reporta al log la inicialización exitosa del nodo supervisor
        self.get_logger().info("Controlador Puzzlebot: Escuchando Señales (Derecha) y Semáforos (Izquierda) sin interferencias.")

    def semaforo_cb(self, msg):
        # Se normaliza la cadena de texto recibida para eliminar espacios o inconsistencias de formato
        color = msg.data.lower().strip()
        if color != self.ultimo_semaforo_recibido:
            self.get_logger().info(f"Bus Semáforo: [{color.upper()}]")
            self.ultimo_semaforo_recibido = color

        # CONTROL ESTRICTO ROJO: Se restringe la salida del estado de detención obligando la llegada de luz verde
        if self.estado_actual == "rojo":
            if color in ["verde", "green"]:
                self.estado_actual = "forward"
                self.get_logger().info("Semáforo VERDE. Reanudando marcha [FORWARD]")
            return

        # Se descarta el cambio si el bus se encuentra vacío o si el vehículo ejecuta un giro forzado
        if color == "ninguna" or self.en_maniobra_giro:
            return

        # Evaluación jerárquica de cambios de estado gatillados por el semáforo
        if color in ["rojo", "red"]:
            if self.estado_actual != "rojo":
                self.estado_actual = "rojo"
                self.get_logger().info("¡Semáforo ROJO! Bloqueo absoluto de motores.")
        elif color in ["amarillo", "yellow"]:
            if self.estado_actual != "amarillo" and not self.en_maniobra_velocidad:
                self.estado_actual = "amarillo"
                self.en_maniobra_velocidad = True
                self.tiempo_inicio_velocidad = self.get_clock().now().nanoseconds / 1e9
                self.get_logger().info("¡Semáforo AMARILLO! Reducción de velocidad por tiempo activa.")

    def senal_cb(self, msg):
        # Se normaliza el mensaje string proveniente del tópico de señales viales
        nueva_senal = msg.data.lower().strip()
        if nueva_senal != self.ultima_senal_recibida:
            self.get_logger().info(f"Bus Señal: [{nueva_senal.upper()}]")
            self.ultima_senal_recibida = nueva_senal

        # Bloqueo prioritario: Si existe detención por Stop o Rojo, se descartan instrucciones secundarias
        if self.estado_actual in ["stop", "rojo"]:
            if self.estado_actual == "stop" and nueva_senal == "ninguna":
                self.estado_actual = "forward"
                self.get_logger().info("STOP liberado. Volviendo a [FORWARD]")
            return

        # Se gestiona el retorno al estado normal cuando cesan las detecciones en tramos despejados
        if nueva_senal == "ninguna":
            if not self.en_maniobra_giro and not self.en_maniobra_velocidad:
                if self.estado_actual != "forward" and self.estado_actual != "amarillo":
                    self.estado_actual = "forward"
            return
        
        # Transición lógica hacia nuevos estados si no hay otra maniobra temporal activa
        if self.estado_actual != nueva_senal:
            if self.en_maniobra_giro or self.en_maniobra_velocidad:
                return

            self.estado_actual = nueva_senal
            # Activación de banderas de temporización según la naturaleza de la señal de tráfico
            if nueva_senal in ["left_turn", "right_turn"]:
                self.en_maniobra_giro = True
                self.tiempo_inicio_giro = self.get_clock().now().nanoseconds / 1e9
            elif nueva_senal in ["give_way", "construction", "roundabout"]:
                self.en_maniobra_velocidad = True
                self.tiempo_inicio_velocidad = self.get_clock().now().nanoseconds / 1e9

    def error_cb(self, msg):
        # Se recupera el error espacial emitido desde el nodo de visión
        error_real = msg.data
        
        # Manejo de lazo abierto para giros forzados (sustitución temporal del error real)
        if self.en_maniobra_giro:
            tiempo_actual = self.get_clock().now().nanoseconds / 1e9
            # Condición de término de la maniobra de giro tras 2.65 segundos de ejecución
            if (tiempo_actual - self.tiempo_inicio_giro) > 2.65:
                self.en_maniobra_giro = False
                self.estado_actual = "forward"
                self.direccion_bloqueada = 0
                self.conteo_glitch = 0
                self.last_error = 0.0
                return
            else:
                # Se fuerza un valor constante extremo para obligar al robot a rotar sobre su propio eje
                error_real = -1.45 if self.estado_actual == "left_turn" else 1.45

        error = error_real
        
        # Algoritmo de filtrado de ruido y saltos abruptos de línea (Anti-Glitch)
        if abs(error) > 0.16:  
            self.lecturas_en_recta = 0  
            signo_actual = 1 if error > 0 else -1
            if self.direccion_bloqueada == 0:
                self.direccion_bloqueada = signo_actual
                self.conteo_glitch = 0
            else:
                # Si el signo cambia repentinamente, se considera una anomalía temporal (glitch)
                if signo_actual != self.direccion_bloqueada:
                    self.conteo_glitch += 1
                    if self.conteo_glitch > 4:
                        self.direccion_bloqueada = signo_actual
                        self.conteo_glitch = 0
                    else:
                        # Se mantiene el error previo para ignorar la lectura anómala del cuadro actual
                        error = self.last_error  
                else:
                    self.conteo_glitch = 0  
        else:
            # Si el error es mínimo, se incrementa el contador de permanencia en tramo recto
            self.lecturas_en_recta += 1
            if self.lecturas_en_recta > 15:  
                self.direccion_bloqueada = 0  
                self.conteo_glitch = 0

        # Ecuación del Controlador Proporcional Derivativo (PD)
        delta_error = error - self.last_error
        self.w_calculada_base = -(self.kp * error + self.kd * delta_error)
        self.abs_error_actual = min(abs(error), 1.0)
        # Se almacena el error actual para el cálculo derivativo subsecuente
        self.last_error = error

    def control_timer_callback(self):
        # Se crea una estructura de mensaje de tipo Twist vacía
        twist = Twist()
        v_max_actual = self.v_max_normal
        v_min_actual = self.v_min_normal

        # Verificación y extinción del temporizador para zonas con atenuación de velocidad lineal
        if self.en_maniobra_velocidad:
            tiempo_actual = self.get_clock().now().nanoseconds / 1e9
            if (tiempo_actual - self.tiempo_inicio_velocidad) > self.duracion_estados_lentos:
                self.en_maniobra_velocidad = False
                if self.estado_actual in ["give_way", "construction", "roundabout", "amarillo"]:
                    self.estado_actual = "forward"
                    self.get_logger().info("Tramo lento concluido. Velocidad normal restablecida.")

        # Lógica de asignación de consignas cinemáticas según el estado operativo
        if self.estado_actual in ["stop", "rojo"]:
            # Detención absoluta de los actuadores
            twist.linear.x = 0.0
            twist.angular.z = 0.0
            self.publicar_comando(twist)
            return 

        elif self.estado_actual in ["give_way", "construction", "roundabout", "amarillo"]:
            # Reducción controlada de los límites de velocidad del robot
            v_max_actual = 0.045
            v_min_actual = 0.035

        # Se calcula de manera dinámica la velocidad lineal inversamente proporcional a la magnitud del error angular
        v_calculada = v_max_actual - (self.abs_error_actual * (v_max_actual - v_min_actual))
        twist.linear.x = float(v_calculada)
        # Se aplica un filtro de saturación estricto para mantener la velocidad angular dentro del rango admisible
        twist.angular.z = max(min(float(self.w_calculada_base), self.w_limite), -self.w_limite)
        self.publicar_comando(twist)

    def publicar_comando(self, twist_msg):
        try:
            # Se verifica que el contexto de ROS permanezca activo antes de efectuar el envío del mensaje
            if rclpy.ok():
                self.cmd_pub.publish(twist_msg)
        except Exception:
            pass

    def detener_robot(self):
        # Método auxiliar para forzar la inmovilización del vehículo en caso de paradas de emergencia
        twist_stop = Twist()
        twist_stop.linear.x = 0.0
        twist_stop.angular.z = 0.0
        self.publicar_comando(twist_stop)

def main(args=None):
    rclpy.init(args=args)
    node = StateMachineController()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        # Se garantiza el frenado de los motores como paso previo a la destrucción del nodo
        node.detener_robot()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()

if __name__ == '__main__':
    main()
