# Metadatos de los datasets de Roboflow

[← training](../README.md)

Archivos que venían dentro de cada dataset exportado (`README.dataset.txt`, `README.roboflow.txt`, `data.yaml`). No contienen imágenes ni etiquetas, pero son la única fuente verificable del preprocesado, del aumento de datos y de las fechas de exportación, ya que los datasets no se pueden descargar.

| Carpeta | Proyecto | Versión | Exportado (GMT) | Clases | Imágenes |
|---|---|---|---|---:|---:|
| `senales/` | `recto-2` | v1 («recto 2 - v1 2026-06-01 2:55pm») | 1 jun 2026, 21:00 | 7 | 33,988 |
| `semaforo/` | `semaforo-bachata` | v2 («Semaforo-1 (6X)») | 4 jun 2026, 08:16 | 3 | 10,825 |

**Preprocesado (ambos):** orientación automática (se elimina el EXIF) y redimensión a **640×640 con estiramiento** (*Stretch*, no conserva la proporción).

**Aumento (solo se genera para entrenamiento):**

| | Señales (×3) | Semáforo (×6) |
|---|---|---|
| Recorte | 0–15 % | — |
| Rotación | ±10° | ±8° |
| Cizalladura | ±10° horizontal y vertical | — |
| Brillo | ±25 % | ±15 % |
| Exposición | — | ±10 % |
| Desenfoque gaussiano | — | 0–1 px |
| Ruido sal y pimienta | — | 0.1 % de los píxeles |

Ambos `data.yaml` indican **CC BY 4.0** y «Provided by a Roboflow user». El nombre del espacio de trabajo de Roboflow que aparece en los originales se sustituyó por `<workspace-roboflow>` (mismo criterio que en los notebooks); el resto no se modificó. Cómo se usan estos datos para reconstruir el número de imágenes originales: [`../README.md`](../README.md#datasets-roboflow).
