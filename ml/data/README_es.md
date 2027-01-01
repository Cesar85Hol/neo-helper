# ml/data — procedencia y licencias de los datos

[English](README.md) · [Italiano](README_it.md) · **Español**

Los datos **no** están en el repositorio: están en la carpeta `NEO_DATA_DIR` (por defecto `~/neo-helper-data`), subcarpeta `raw/<dataset>/`. Aquí se anota de dónde viene cada conjunto de datos, con qué licencia y cómo se descarga.

El código está en `ml/neo/data/`:

| Archivo | Contenido |
|---------|-----------|
| `sources.py` | catálogo: dirección, tamaño y suma de verificación MD5 de cada archivo |
| `download.py` | descarga con verificación y extracción segura de los zip |
| `registry.py` | formato del registro de datos común y sus controles |
| `ham10000.py` | conversor de HAM10000 al registro |
| `isic2018_test.py` | conversor del conjunto de prueba oficial ISIC 2018 |
| `cli.py` | comando `neo-data` |

## Comandos
Desde la carpeta `ml/`:

| Propósito | Comando |
|-----------|---------|
| Ver el catálogo y lo que hay en disco | `uv run neo-data list` |
| **Ensayo** de descarga: muestra archivos y tamaños, no descarga nada | `uv run neo-data download ham10000` |
| Descarga real | `uv run neo-data download ham10000 --yes` |
| Otros grupos de archivos | `uv run neo-data download ham10000 --groups segmentations --yes` |
| Extraer las imágenes y construir el registro | `uv run neo-data registry ham10000` |
| Buscar imágenes duplicadas | `uv run neo-data duplicates ham10000` |
| Crear o comprobar la partición por lesión | `uv run neo-data split ham10000` |
| Descargar los pesos de MONET (ensayo sin `--yes`) | `uv run neo-data download monet --yes` |
| Puntuar los artefactos de las imágenes | `uv run neo-data artifacts ham10000` |
| Colecciones del ISIC Archive: prueba en seco, luego descarga (P5b) | `uv run neo-data isic all` · `uv run neo-data isic hiba --yes` |
| BCN20000: prueba en seco, luego descarga y registro (P5c) | `uv run neo-data download bcn20000` · `uv run neo-data download bcn20000 --yes` · `uv run neo-data registry bcn20000` |
| Data card de todos los registros (P6) | `uv run neo-data datacard` |

Un archivo ya presente con el tamaño y la suma de verificación correctos no se vuelve a descargar. Una descarga que no coincide con el catálogo se rechaza y se borra.

## Conjuntos de datos

### HAM10000
- **Qué es:** 10.015 imágenes dermatoscópicas de 7.470 lesiones, 7 clases (Tschandl, Rosendahl y Kittler, Scientific Data 2018).
- **Fuente:** Harvard Dataverse, DOI [10.7910/DVN/DBW86T](https://doi.org/10.7910/DVN/DBW86T), versión 4.0 del 2023-02-07.
- **Licencia:** CC BY-NC 4.0 (leída en las condiciones de uso del Dataverse el 11 de noviembre de 2026).
- **Cómo se descarga:** automático, sin registro.

| Grupo | Archivo | Tamaño |
|-------|---------|--------|
| `core` | `HAM10000_images_part_1.zip` | 1,37 GB |
| `core` | `HAM10000_images_part_2.zip` | 1,40 GB |
| `core` | `HAM10000_metadata.csv` | 0,7 MB |
| `segmentations` | `HAM10000_segmentations_lesion_tschandl.zip` | 10,8 MB |
| `isic2018_test` | `ISIC2018_Task3_Test_Images.zip` | 421 MB |
| `isic2018_test` | `ISIC2018_Task3_Test_GroundTruth.csv` | 0,1 MB |

El grupo `isic2018_test` es el conjunto de prueba oficial del desafío ISIC 2018 (tarea 3), publicado con sus etiquetas en el mismo Dataverse. Tiene su propio registro (`uv run neo-data registry isic2018_test`): 1.511 imágenes de 1.222 lesiones. En el Hito 3 sirve para confirmar la elección del modelo, nunca para entrenar.

### Anotaciones de Chanda 2024
- **Qué es:** criterios dermatoscópicos localizados por dermatólogos en imágenes de HAM10000 (melanomas y nevos), más los datos del estudio con lectores.
- **Fuente:** Figshare, DOI [10.6084/m9.figshare.23766477](https://doi.org/10.6084/m9.figshare.23766477), versión 9 del 2025-07-14.
- **Licencia:** CC BY 4.0.
- **Cómo se descarga:** automático.

| Grupo | Archivo | Tamaño |
|-------|---------|--------|
| `core` | `annotations_gt.zip`, `metadata_gt.csv`, `README.md` | 12,7 MB |
| `reader_study` | `metadata_phase1–3.csv`, `Source Data.zip`, `Datasets.zip` | 5,5 MB |

### BCN20000 (paquete P5c)
- **Qué es:** imágenes dermatoscópicas del Hospital Clínic de Barcelona, 2010–2016, elegidas a propósito difíciles (uñas, mucosas, lesiones grandes o poco pigmentadas) (Hernández-Pérez et al., Scientific Data 2024).
- **Fuente:** Figshare, DOI [10.6084/m9.figshare.24140028](https://doi.org/10.6084/m9.figshare.24140028), versión 1 del 2024-09-19.
- **Licencia:** CC BY 4.0, leída en la página de Figshare el 2026-12-28 (la API de Figshare deja vacía la licencia). Las mismas imágenes en el ISIC Archive son CC BY-NC: hay que descargarlas de Figshare.
- **Cómo descargarlo:** automático.

| Grupo | Archivo | Tamaño |
|-------|---------|--------|
| `core` | `BCN_20k_train.zip` (12.413 imágenes con diagnóstico) | 6,37 GB |
| `core` | `bcn_20k_train.csv`, `bcn_20k_test.csv` | 1,4 MB |
| `test` | `BCN_20k_test.zip` (6.533 imágenes, sin diagnóstico público) | 3,33 GB |

Solo se usa el grupo `core`: las imágenes de prueba no tienen diagnóstico, así que no sirven para medir la exactitud.

### MONET (pesos del modelo)
- **Qué es:** CLIP ViT-L/14 entrenado con imágenes y textos de dermatología (Kim et al., Nature Medicine 2024); sirve para puntuar conceptos.
- **Fuente:** Hugging Face `suinleelab/monet` (antes `chanwkim/monet`), revisión `1d1efd0` del 11 de abril de 2024.
- **Licencia:** CC BY-NC-SA 4.0 (repositorio GitHub); la ficha del modelo excluye cualquier uso en producción.
- **Tamaño y lugar:** 1,71 GB, en `weights/monet/`.

### Descargados a mano (acceso con registro)
| Conjunto | Archivo en `raw/` | Licencia | Restricciones |
|----------|-------------------|----------|---------------|
| **DDI** (Stanford) | `ddi/ddidiversedermatologyimages.zip` (226 MB) | Stanford Research Use Agreement | Solo investigación personal no comercial; no se puede publicar ni compartir nada del dataset (imágenes incluidas), ni el enlace de descarga; prohibidas las obras derivadas; prohibido intentar reidentificar a las personas; cada usuario se registra por su cuenta; Stanford puede pedir que se borre toda copia. Acuerdo leído completo el 2026-12-26 |
| **DDI-2** (Stanford) | `ddi2/DDI2_ Diverse Dermatology Images- 2_files.zip` (658 MB) y los dos archivos CSV | Stanford DDI-2 Research Use Agreement | Mismas condiciones que DDI (investigación personal no comercial, nada publicado ni compartido, sin obras derivadas, sin reidentificación). Acuerdo leído completo el 2026-12-31 |
| **Derm7pt** | `derm7pt/release_v0.zip` (152 MB) | CC BY-NC-ND 4.0 | Solo uso académico no comercial; imágenes no redistribuidas; todos los derechos quedan al Dr. Giuseppe Argenziano |

Conversores desde el paquete P5a: `neo-data registry ddi` y `neo-data registry derm7pt`. Los dos son **conjuntos de prueba externos**: nunca se usan para entrenar ni ajustar. Las imágenes de DDI nunca aparecen en documentos ni dashboards (solo números), porque el acuerdo prohíbe publicar cualquier parte del dataset.

El paquete P5d añade `neo-data registry ddi2`: DDI-2 es un conjunto de prueba externo con las mismas reglas que DDI (ninguna imagen en documentos ni dashboards). El conversor comprueba cada imagen con el MD5 de la lista de archivos de DDI-2.

### Colecciones del ISIC Archive (paquete P5b)
Descargadas con `neo-data isic <clave>` desde la API pública del ISIC Archive, un JPEG por imagen. Cada colección está fijada en `neo/data/isic.py` (número de imágenes, tamaño total, huella de la lista de imágenes, leídos el 2026-12-27): el comando se detiene si la colección cambió. Cada imagen se controla con el MD5 del servidor y con su tamaño sin los bloques de licencia (XMP e IPTC, unos 3,2 kB) que el ISIC añade a los archivos servidos.

| Clave | Colección (id ISIC) | Imágenes | Tamaño | Licencia | Notas |
|-------|---------------------|----------|--------|----------|-------|
| `hiba` | HIBA Skin Lesions, Buenos Aires (175) | 1.635 | 545 MB | CC BY | DOI 10.34970/559884; la colección 176 tiene las mismas imágenes, la 251 (DOI 10.34970/587329) un subconjunto de 1.616 |
| `pad_ufes_20` | PAD-UFES-20, Brasil (406) | 2.298 | 230 MB | CC BY | fotos de smartphone; descriptor de datos 10.1016/j.dib.2020.106221 |
| `bald` | BALD, lesiones acrales (410) | 666 | 12 MB | CC BY-NC | sin ID de lesión ni de paciente; metadatos extra en github.com/kittler/BALD |
| `chile_sk` | Queratosis seborreicas clonales, Chile (534) | 150 | 36 MB | CC BY | todas con histología |
| `derm12345` | DERM12345, Turquía (399) | 12.345 | 1,86 GB | CC BY | Sci Data 2024; ID de paciente, sin ID de lesión |
| `mskcc_skin_tone` | MSKCC Skin Tone Labeling (413) | 4.879 | 5,85 GB | CC BY | 64 pacientes, todas benignas sin diagnóstico: solo para el fototipo |

Cada colección tiene su propio registro: `neo-data registry hiba` (y así sucesivamente). Son **conjuntos de prueba externos**, como DDI y Derm7pt.

## El registro de datos
Un archivo CSV por conjunto de datos en `registry/`, una fila por imagen, **las mismas columnas para todos**. Todo lo que viene después (EDA, particiones, vectores, evaluación por subgrupo) lee solo el registro.

| Columna | Significado |
|---------|-------------|
| `uid` | identificador único: `<source>/<image_id>` |
| `source` | conjunto de datos, por ejemplo `ham10000` |
| `image_id` | identificador dado por los autores |
| `file` | ruta de la imagen, relativa a `NEO_DATA_DIR` |
| `modality` | `dermoscopic`, `clinical` o `smartphone` |
| `diagnosis` | etiqueta en el vocabulario común (abajo) |
| `diagnosis_original` | etiqueta tal como aparece en la fuente |
| `malignant` | verdadero o falso, derivado de `diagnosis`; vacío para `other` |
| `label_source` | `histology`, `follow_up`, `consensus`, `confocal`, `single_expert`, `unknown` |
| `lesion_id`, `patient_id` | misma lesión, mismo paciente |
| `centre`, `country` | centro de adquisición y país |
| `age`, `sex`, `site` | edad, sexo, localización anatómica |
| `fitzpatrick`, `fitzpatrick_method` | fototipo 1–6 (o un grupo como `3-4` cuando la fuente da grupos) y cómo se estableció |
| `ethnicity_self_reported` | etnia declarada, nunca deducida |
| `artifacts` | artefactos encontrados por el control (tinta, regla…) |
| `license`, `license_url`, `source_doi` | licencia y fuente **por imagen** |

**Vocabulario de diagnósticos**: las 7 clases de HAM10000, `akiec`, `bcc`, `bkl`, `df`, `mel`, `nv`, `vasc`; desde el paquete P5a también `scc` (carcinoma escamoso invasivo y queratoacantoma; el in situ queda en `akiec`), `other_malignant`, `other_benign` y `other` (malignidad no indicada por la fuente). La etiqueta exacta de la fuente está siempre en `diagnosis_original`.

**Malignas para la puntuación de malignidad:** `mel`, `bcc`, `akiec`, `scc`, `other_malignant`. `akiec` (queratosis actínicas y carcinoma intraepitelial) se cuenta como maligna, como en Tschandl 2020 (decidido el 2026-11-17).

**Lo que falta en HAM10000:** identificador del paciente, fototipo, etnia. Las columnas quedan vacías.

**DDI** (656 fotos clínicas, todas con histología): fototipo en tres grupos (`1-2`, `3-4`, `5-6`); en los metadatos públicos faltan paciente, lesión, edad, sexo y sitio, así que cada imagen cuenta como una lesión propia. **Derm7pt** (1.011 casos, 2.013 imágenes): una imagen clínica y una dermatoscópica por caso, con el caso como lesión (9 casos tienen solo la dermatoscópica); `label_source` es `histology` para las lesiones extirpadas, si no `follow_up` o `unknown`; los criterios de la lista de 7 puntos están en `registry/derm7pt_criteria.csv`.

**Colecciones ISIC**: la etiqueta viene del nivel más profundo de la jerarquía diagnóstica ISIC (`diagnosis_3`, si no `diagnosis_2`, si no solo benigno o maligno → `other_benign` / `other_malignant`). Las queratosis actínicas son "indeterminadas" para el ISIC y malignas para nosotros (`akiec`), por eso los recuentos de imágenes malignas difieren. `lesion_id` y `patient_id` vienen del ISIC cuando existen; sin ID de lesión cada imagen cuenta como una lesión. La partición sigue siendo por lesión (decidido el 2026-12-27). `modality` es `smartphone` para PAD-UFES-20.

**BCN20000** (12.413 imágenes, 3.576 lesiones): las 8 clases pasan directamente a las etiquetas comunes (`AK` → `akiec`, `SCC` → `scc`). El artículo dice que todo tumor maligno está confirmado por histología, así que `label_source` es `histology` para MEL, BCC y SCC y `unknown` para las demás. No se dice si `SCC` incluye el carcinoma in situ.

**DDI-2** (665 fotos clínicas de 550 pacientes que se declaran asiáticos, todas con histología): etiquetas de `diagnosis_general`; el carcinoma espinocelular in situ va a `akiec`, el invasivo a `scc`; la queratosis actínica va a `akiec` aunque DDI-2 la llama benigna. Se conserva el ID del paciente, cada foto cuenta como una lesión propia. Fototipo tal como está escrito (`3`, o `3-4` cuando hay dos); `ethnicity_self_reported` es el origen descrito por el paciente, o `Asian` cuando falta.

## Data card (paquete P6)

`neo-data datacard` cuenta, desde los registros, qué contiene cada conjunto: imágenes, lesiones, pacientes, modalidad, diagnósticos y cómo se confirman, fototipos de Fitzpatrick y cómo se evaluaron, sexo, edad, localizaciones, centros, países, licencias y DOI. Los valores que la fuente no da se cuentan como `unknown`, nunca se adivinan. Escribe `registry/data_card.json` (una ficha completa por registro) y `registry/data_card.csv` (resumen) en `NEO_DATA_DIR`; no lee ninguna imagen. La ficha comentada está en [`docs/25_data_card_M2.md`](../../docs/25_data_card_M2.md) (en italiano), y el tablero de la M2 muestra un ejemplo en su pestaña Datos.
