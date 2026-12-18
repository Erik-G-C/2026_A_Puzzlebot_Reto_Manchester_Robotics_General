# Estado de licencias y permisos

Este repositorio **no declara una licencia** de uso para su contenido. Antes de publicarlo o reutilizarlo conviene revisar lo siguiente:

| Contenido | Estado | Acción recomendada |
|---|---|---|
| Código de `src/` | Trabajo del equipo Bachata. Sin licencia declarada. | Acordar con el equipo la licencia (por ejemplo, MIT) antes de publicarla. |
| PDFs de Canvas en `course/` | Material de la unidad de formación del Tecnológico de Monterrey; incluyen la URL del curso. | Confirmar que se pueden redistribuir; si hay duda, retirarlos y dejar solo el resumen de [`docs/01`](docs/01-contexto-y-requerimientos.md). |
| Piezas de la pista (`assets/presentacion/piezas_pista.png`) y diagrama del robot | Provienen de la presentación; el origen de la imagen de las piezas no está indicado (posible material del socio formador). | Confirmar su origen o retirarla. |
| Reporte y presentación | Trabajo del equipo; el reporte contiene reflexiones personales encabezadas con nombres de pila y enlaces a Drive. | Confirmar el consentimiento del equipo y los permisos de los enlaces. |
| Imágenes de la Jetson Nano, la Hackerboard y el dibujo del Puzzlebot del reporte | **No se incluyeron** en este paquete por provenir de terceros. | — |
| Pesos `.pt`, `.onnx` y CSV de `training/` | Derivados de datasets de Roboflow cuyo `data.yaml` indica licencia **CC BY 4.0** (exige atribución). Sin licencia declarada para los pesos. | Atribuir los datasets al publicar los pesos y acordar con el equipo la licencia. |
| Notebooks de `training/notebooks/` | Los originales contenían una clave de API de Roboflow y el nombre de un espacio de trabajo ajeno; aquí están sustituidos por marcadores. | Si algún notebook original sigue en una versión anterior del repositorio, tratar esa clave como expuesta. |
| Metadatos de Roboflow (`training/metadatos_roboflow/`) | Texto de los README y `data.yaml` exportados; indican CC BY 4.0 y «Provided by a Roboflow user». El nombre del espacio de trabajo está sustituido por un marcador. | Si se atribuye el dataset, decidir con el compañero propietario si se publica su nombre de usuario. |
| Datasets | No incluidos y ya no descargables de Roboflow. Según el autor, el de señales fusiona imágenes propias con las de otros equipos; la licencia de esas fuentes no consta. | Verificar autoría y licencia de cada fuente y conservar las versiones descargadas del Drive del reporte (ya aumentadas) antes de publicarlas. |
| Scripts de `training/captura/` | Escritos para esta documentación. Sin licencia declarada. | Incluirlos en la licencia que el equipo elija para `src/`. |
| Logotipos y marcas (NVIDIA, Roboflow, Ultralytics, Manchester Robotics) | Marcas de sus titulares; solo se mencionan con fines descriptivos. | — |
