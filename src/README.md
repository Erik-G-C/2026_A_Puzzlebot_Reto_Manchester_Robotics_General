# Código fuente

[← README](../README.md)

| Archivo | Se ejecuta en | Nodo | Documentación |
|---|---|---|---|
| [`jetson/line_detecto.py`](jetson/line_detecto.py) | Jetson Nano | `vision_node` | [docs/03](../docs/03-nodo-de-vision.md) |
| [`jetson/controller_node.py`](jetson/controller_node.py) | Jetson Nano | `controller_node` | [docs/05](../docs/05-controlador-y-maquina-de-estados.md) |
| [`pc/yolo_pc_node.py`](pc/yolo_pc_node.py) | PC con GPU | `yolo_pc_node` (señales) | [docs/04](../docs/04-nodos-yolo-pc.md) |
| [`pc/yolo_semaforo_node.py`](pc/yolo_semaforo_node.py) | PC con GPU | `yolo_semaforo_node` | [docs/04](../docs/04-nodos-yolo-pc.md) |

Son los archivos entregados por el equipo, con dos cambios de forma (saltos de línea LF y ruta personal reemplazada por `/home/<usuario>/Downloads/`); la lógica no se modificó. Los comentarios internos están en español y describen cada bloque. Los pesos están en [`../training/`](../training/README.md). Antes de ejecutar los nodos YOLO hay que ajustar `ruta_modelo` (véase [docs/07](../docs/07-puesta-en-marcha.md)).
