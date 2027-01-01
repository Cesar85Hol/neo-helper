# ml/ — código de aprendizaje automático de Neo Helper

[English](README.md) · [Italiano](README_it.md) · **Español**

Aquí vive el código a partir del Hito 2: datos, líneas base con modelos congelados, evaluación.

## Requisitos
- macOS, Linux o Windows; Python 3.12 (`uv` lo descarga por sí solo).
- [`uv`](https://docs.astral.sh/uv/): en Mac, `brew install uv`.
- No hace falta GPU: todo funciona también **solo con CPU**, más despacio.

## Primer arranque
Desde la carpeta `ml/`:

```bash
uv sync
```

Crea el entorno `ml/.venv` con las versiones exactas escritas en `uv.lock`.

```bash
uv run neo-check
```

Muestra versiones, dispositivos disponibles y la carpeta de datos, y luego hace una prueba con 10 imágenes falsas.
Para probar el camino solo con CPU: `uv run neo-check --device cpu`.

```bash
uv run pytest
```

Ejecuta las pruebas. Cada prueba aparece con su nombre y su resultado (`PASSED`, `FAILED` o `SKIPPED`), seguida de una línea de resumen.

## Qué comprueban las pruebas
| Archivo | Qué comprueba |
|---------|---------------|
| `tests/test_environment.py` | carpeta de datos a partir de `NEO_DATA_DIR`; elección del dispositivo (MPS, CUDA, CPU) y errores para dispositivos desconocidos o ausentes; vectores de imágenes falsas en cada dispositivo; mismos vectores en CPU y GPU |
| `tests/test_data.py` | entradas del catálogo completas; descarga con suma de verificación, omisión si el archivo ya existe, rechazo de archivos corruptos; extracción segura de los zip; el ensayo de descarga no descarga nada; conversión de HAM10000; controles del registro |
| `tests/test_external_datasets.py` | conversión de DDI y Derm7pt: etiquetas en el vocabulario común, malignidad como en la fuente, grupos de fototipo, una fila por imagen con el caso como lesión, criterios de 7 puntos alineados, tablas accesorias omitidas al cargar todos los registros |
| `tests/test_isic.py` | colecciones ISIC: etiquetas de la jerarquía diagnóstica, columnas del registro, ID de lesión y de paciente, modalidad smartphone, diferencias de malignidad, manifiesto fijado y host de las imágenes controlado, solo se vuelven a descargar las imágenes incompletas, bloques de licencia excluidos del tamaño |
| `tests/test_bcn20000.py` | conversión de BCN20000: etiquetas en el vocabulario común, columnas del registro e ID de lesión, histología solo para los tumores malignos, parada ante una clase desconocida, por defecto solo se descarga la parte con diagnóstico |
| `tests/test_datacard.py` | data card (P6): recuentos de un registro, valores faltantes contados como `unknown` (nunca adivinados), localizaciones raras agrupadas, un registro a la vez, tabla resumen, archivos JSON y CSV escritos |
| `tests/test_ddi2.py` | conversión de DDI-2: etiquetas en el vocabulario común (SCC in situ y queratosis actínica a `akiec`), archivo encontrado para cada ID de foto, columnas del registro e ID de pacientes, parada ante un valor de malignidad desconocido, comprobación de los MD5 |
| `tests/test_split_and_duplicates.py` | ninguna lesión en dos partes; fracciones 70/15/15; proporciones de clases conservadas; misma semilla, misma partición; fugas e imágenes faltantes detectadas; una partición publicada no se sobrescribe; duplicados encontrados y clasificados; gráficos dibujados y guardados |
| `tests/test_concepts.py` | puntuación alta cuando la imagen corresponde a las palabras, baja cuando no; media sobre términos y plantillas; puntuaciones entre 0 y 1; mensaje claro si faltan los pesos; vectores guardados reutilizados solo para las mismas imágenes |
| `tests/test_artifacts.py` | borde negro: ausente en una imagen a campo completo, presente con campo redondo, menor con una apertura más ancha, no se activa por una lesión oscura en el centro |
| `tests/test_backbones.py` | cada modelo base tiene pesos fijados y verificados; tamaño del vector y número de parámetros; teselas y bloques de los vision transformer; cuatro etapas de ResNet-50; modelos congelados; imágenes preparadas como cuadrado de 224 × 224; mensaje claro si faltan los pesos; pesos reales cargados; un vector por imagen en orden; vectores guardados reutilizados solo para las mismas imágenes |
| `tests/test_baseline.py` | puntuación de malignidad, especificidad a sensibilidad fija y AUC parcial en ejemplos calculados a mano; el bootstrap extrae lesiones enteras y es reproducible; la cabeza lineal aprende clases separables; la validación cruzada nunca divide una lesión; la parte de prueba nunca se usa; todos los subgrupos presentes; ejecuciones registradas en MLflow |
| `tests/test_cpu_timing.py` | tiempos en procesador: ajustes de las cabezas leídos de la tabla, modelos base medidos por lotes y un caso a la vez, cabeza de atención extrapolada a todas las épocas y redes |
| `tests/test_panderm.py` | traducción de PanDerm con un ViT pequeño: mismos pesos, sesgo de la atención q-ceros-v, la carga se detiene si un peso falta o tiene la forma errónea, posiciones seno-coseno, posiciones del checkpoint real |
| `tests/test_finetune.py` | ajuste fino: antes de entrenar el modelo es igual al congelado; un paso cambia solo los pesos elegidos; el quinto reservado nunca divide una lesión; orden de las imágenes conservado; punto de partida y cada época registrados; parar antes no cambia la bajada prevista |
| `tests/test_final_models.py` | la regla de elección (un modelo gana solo si supera cada control, una comparación ausente lo detiene); ajustes iguales a los mejores de la búsqueda; los pesos guardados reconstruyen el mismo modelo; predicciones de otras imágenes rechazadas |
| `tests/test_calibration.py` | calibración y "no sé": frecuencias de entrenamiento restituidas exactamente; la temperatura corrige el exceso de confianza; umbral y error de calibración iguales a los cálculos a mano; una lesión cuenta una vez; en casos nuevos simulados los errores quedan de media dentro del 5% prometido; las tres respuestas; conjuntos de diagnósticos; imágenes insólitas; los tres criterios de éxito |
| `tests/test_crop.py` | recorte de la lesión: cuadrado, contiene la lesión, queda dentro de la imagen; cuadrado central con una máscara vacía; parada si falta una máscara |
| `tests/test_isic2018_test.py` | prueba de ISIC 2018: registro válido y separado, etiqueta sin imagen excluida, parada ante una clase desconocida, conocido por `neo-data` |

Las pruebas nunca usan la red ni los conjuntos de datos reales: trabajan con pequeños archivos falsos en una carpeta temporal.

## Si el proyecto está en una carpeta sincronizada con iCloud
En macOS, iCloud marca como "ocultos" algunos archivos dentro de `ml/.venv`, y Python 3.12 los ignora: el resultado es el error `ModuleNotFoundError: No module named 'neo'`. Un enlace simbólico no basta: iCloud lo renombra.

La solución real es mantener el proyecto **fuera** de las carpetas sincronizadas. Como alternativa, se indica a `uv` que ponga el entorno en otro lugar, en cada terminal antes de los demás comandos:

```bash
export UV_PROJECT_ENVIRONMENT="$HOME/.venvs/neo-helper-ml"
```

Después, `uv sync` y los demás comandos funcionan como arriba. Desde cualquier carpeta del repositorio, en una sola línea:

```bash
UV_PROJECT_ENVIRONMENT="$HOME/.venvs/neo-helper-ml" uv run --project ml pytest ml/tests
```

## En VS Code
1. Abrir la carpeta del proyecto.
2. `Cmd+Shift+P` → **Python: Select Interpreter** → elegir `ml/.venv/bin/python` (o `~/.venvs/neo-helper-ml/bin/python` en el caso de iCloud).
3. En los cuadernos, elegir el mismo intérprete como kernel.

## Dónde están los datos
Los datos, los pesos de los modelos y los vectores guardados **no** están en el repositorio. Están en la carpeta indicada por la variable de entorno `NEO_DATA_DIR`; si no está definida, en `~/neo-helper-data`.

| Subcarpeta | Contenido |
|------------|-----------|
| `raw/` | conjuntos de datos tal como se descargaron |
| `registry/` | registro de datos común (una fila por imagen) y particiones |
| `weights/` | pesos de los modelos base |
| `embeddings/` | vectores guardados, un archivo por modelo y conjunto de datos |
| `mlruns/` | experimentos registrados con MLflow |
| `predictions/` | probabilidades de las cabezas en validación (paquete P4d); no se comparten, como los vectores |
| `finetuning/` | pruebas y pesos del ajuste fino (paquete M3-P1); nunca se comparten, PanDerm es CC BY-NC-ND |

Los conjuntos de datos, las licencias y el formato del registro se describen en [data/README_es.md](data/README_es.md).

## Estructura
| Ruta | Contenido |
|------|-----------|
| `pyproject.toml` | dependencias y configuración de las herramientas |
| `uv.lock` | versiones exactas, generado por `uv` (no se edita a mano) |
| `neo/paths.py` | carpetas de datos |
| `neo/device.py` | elección del dispositivo: MPS, CUDA o CPU |
| `neo/check.py` | comprobación del entorno (`neo-check`) |
| `neo/data/` | catálogo de conjuntos de datos, descargas, registro de datos, búsqueda de duplicados, partición por lesión, conversores de HAM10000, DDI, DDI-2, Derm7pt, BCN20000 y de las colecciones ISIC, data card (`neo-data`) |
| `neo/concepts.py` | puntuaciones de conceptos con MONET (imágenes y palabras en el mismo espacio de vectores) |
| `neo/plots.py` | funciones para los gráficos, con un único estilo legible también para personas con daltonismo |
| `neo/backbones.py` | modelos base congelados (ResNet-50, ViT-B/16, DINOv2, PanDerm): carga, preparación de imágenes, vectores guardados una vez; Derm Foundation como modelo base externo, con los vectores calculados en `tf/` |
| `neo/panderm.py` | checkpoint de PanDerm traducido al ViT-L/16 de timm y cargado de forma estricta (el código de los autores no se copia: licencia ND) |
| `neo/heads.py` | cabeza lineal: estandarización + regresión logística, C elegido con validación cruzada por lesión |
| `neo/metrics.py` | métricas con intervalos de confianza (bootstrap por lesión) |
| `neo/baseline.py` | líneas base en validación, por subgrupo, registradas en MLflow (`neo-baseline`) |
| `neo/probes.py` | catálogo de cabezas (logística, MLP, kNN, SVM, boosting, cabeza de atención, TabPFN-2.5) y elección de sus ajustes |
| `neo/head_study.py` | comparación de las cabezas en validación, con bootstrap emparejado (`neo-heads`) |
| `neo/cpu_timing.py` | tiempos solo en procesador de los modelos base y las cabezas, para la RQ6 (`neo-timing`) |
| `neo/crop.py` | ¿ayuda recortar alrededor de la lesión? (`neo-crop`) |
| `neo/finetune.py` | ajuste fino del modelo base, últimos 4 bloques o LoRA, y elección de la tasa de aprendizaje y las épocas (`neo-finetune`) |
| `neo/final_models.py` | modelos finales con tres semillas, comparación y regla de elección (`neo-final`) |
| `neo/calibration.py` | probabilidades honestas, dos umbrales para tres respuestas, conjuntos de diagnósticos, imágenes insólitas (`neo-calibrate`) |
| `tf/` | entorno TensorFlow separado (`~/.venvs/neo-helper-tf`) y script que calcula los vectores de Derm Foundation (paquete P4c) |
| `results/` | tablas resumen de las líneas base y de los modelos finales (validación e ISIC 2018; nunca la prueba de HAM10000) |
| `notebooks/` | cuadernos de análisis, guardados sin resultados |
| `splits/` | particiones entrenamiento / validación / prueba publicadas (no se regeneran) |
| `tests/` | pruebas automáticas |

## Comandos útiles
| Propósito | Comando |
|-----------|---------|
| Ver los conjuntos de datos y lo que hay en disco | `uv run neo-data list` |
| Construir el registro de un conjunto de prueba externo (DDI, Derm7pt) | `uv run neo-data registry ddi` |
| Descargar las colecciones del ISIC Archive (prueba en seco sin `--yes`) | `uv run neo-data isic all` |
| Descargar BCN20000 (prueba en seco sin `--yes`) | `uv run neo-data download bcn20000` |
| Calcular los vectores de las imágenes con los modelos base | `uv run neo-data embed ham10000` |
| Entrenar y medir las líneas base en validación | `uv run neo-baseline ham10000` |
| Comparar las cabezas en validación | `uv run neo-heads ham10000` |
| Medir modelos base y cabezas solo en el procesador (RQ6) | `uv run neo-timing ham10000 --threads 2` |
| Medir los tiempos de las recetas de ajuste fino, sin guardar nada | `uv run neo-finetune timing` |
| Comparar los modelos finales y aplicar la regla de elección (minutos) | `uv run neo-final compare` |
| Calibración, umbrales y "no sé" (segundos) | `uv run neo-calibrate` |
| Calcular los vectores de Derm Foundation (TensorFlow, procesador, unas 9 horas) | `UV_PROJECT_ENVIRONMENT="$HOME/.venvs/neo-helper-tf" uv run --project tf python tf/embed_derm_foundation.py ham10000` |
| Ver las ejecuciones en MLflow | `uv run mlflow ui --backend-store-uri "sqlite:///$HOME/neo-helper-data/mlruns/mlflow.db"` |
| Añadir una biblioteca | `uv add nombre` |
| Añadir una herramienta de desarrollo | `uv add --dev nombre` |
| Comprobar el estilo del código | `uv run ruff check .` |
| Realinear el entorno con el archivo de bloqueo | `uv sync` |
