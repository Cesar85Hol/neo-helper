# ml/data — provenance and licences of the data

**English** · [Italiano](README_it.md) · [Español](README_es.md)

The data is **not** in the repository: it is in the `NEO_DATA_DIR` folder (default `~/neo-helper-data`), sub-folder `raw/<dataset>/`. This page records where each dataset comes from, under which licence, and how it is downloaded.

The code is in `ml/neo/data/`:

| File | Content |
|------|---------|
| `sources.py` | catalogue: address, size and MD5 checksum of every file |
| `download.py` | download with verification and safe zip extraction |
| `registry.py` | format of the common data registry and its checks |
| `ham10000.py` | converter from HAM10000 to the registry |
| `isic2018_test.py` | converter of the official ISIC 2018 test set |
| `cli.py` | the `neo-data` command |

## Commands
From the `ml/` folder:

| Purpose | Command |
|---------|---------|
| Show the catalogue and what is on disk | `uv run neo-data list` |
| **Dry run** of a download: shows files and sizes, downloads nothing | `uv run neo-data download ham10000` |
| Real download | `uv run neo-data download ham10000 --yes` |
| Other file groups | `uv run neo-data download ham10000 --groups segmentations --yes` |
| Extract the images and build the registry | `uv run neo-data registry ham10000` |
| Look for duplicate images | `uv run neo-data duplicates ham10000` |
| Create or check the split by lesion | `uv run neo-data split ham10000` |
| Download the MONET weights (dry run without `--yes`) | `uv run neo-data download monet --yes` |
| Score image artifacts | `uv run neo-data artifacts ham10000` |
| ISIC Archive collections: dry run, then download (P5b) | `uv run neo-data isic all` · `uv run neo-data isic hiba --yes` |
| BCN20000: dry run, then download and registry (P5c) | `uv run neo-data download bcn20000` · `uv run neo-data download bcn20000 --yes` · `uv run neo-data registry bcn20000` |
| Data card of every registry (P6) | `uv run neo-data datacard` |

A file already present with the right size and checksum is not downloaded again. A download that does not match the catalogue is rejected and deleted.

## Datasets

### HAM10000
- **What it is:** 10,015 dermoscopic images of 7,470 lesions, 7 classes (Tschandl, Rosendahl and Kittler, Scientific Data 2018).
- **Source:** Harvard Dataverse, DOI [10.7910/DVN/DBW86T](https://doi.org/10.7910/DVN/DBW86T), version 4.0 of 2023-02-07.
- **Licence:** CC BY-NC 4.0 (read in the Dataverse terms of use on 11 November 2026).
- **How to download:** automatic, no registration.

| Group | File | Size |
|-------|------|------|
| `core` | `HAM10000_images_part_1.zip` | 1.37 GB |
| `core` | `HAM10000_images_part_2.zip` | 1.40 GB |
| `core` | `HAM10000_metadata.csv` | 0.7 MB |
| `segmentations` | `HAM10000_segmentations_lesion_tschandl.zip` | 10.8 MB |
| `isic2018_test` | `ISIC2018_Task3_Test_Images.zip` | 421 MB |
| `isic2018_test` | `ISIC2018_Task3_Test_GroundTruth.csv` | 0.1 MB |

The `isic2018_test` group is the official test set of the ISIC 2018 challenge (task 3), published with its labels in the same Dataverse. It has a registry of its own (`uv run neo-data registry isic2018_test`): 1,511 images of 1,222 lesions. Milestone 3 uses it to confirm the model choice, never for training.

### Chanda 2024 annotations
- **What it is:** dermoscopic criteria localised by dermatologists on HAM10000 images (melanomas and nevi), plus the reader-study data.
- **Source:** Figshare, DOI [10.6084/m9.figshare.23766477](https://doi.org/10.6084/m9.figshare.23766477), version 9 of 2025-07-14.
- **Licence:** CC BY 4.0.
- **How to download:** automatic.

| Group | File | Size |
|-------|------|------|
| `core` | `annotations_gt.zip`, `metadata_gt.csv`, `README.md` | 12.7 MB |
| `reader_study` | `metadata_phase1–3.csv`, `Source Data.zip`, `Datasets.zip` | 5.5 MB |

### BCN20000 (package P5c)
- **What it is:** dermoscopic images from the Hospital Clínic of Barcelona, 2010–2016, chosen to be hard (nails, mucosa, large or poorly pigmented lesions) (Hernández-Pérez et al., Scientific Data 2024).
- **Source:** Figshare, DOI [10.6084/m9.figshare.24140028](https://doi.org/10.6084/m9.figshare.24140028), version 1 of 2024-09-19.
- **Licence:** CC BY 4.0, read on the Figshare page on 2026-12-28 (the Figshare API leaves the licence empty). The same images on the ISIC Archive are CC BY-NC: download them from Figshare.
- **How to download:** automatic.

| Group | File | Size |
|-------|------|------|
| `core` | `BCN_20k_train.zip` (12,413 images with a diagnosis) | 6.37 GB |
| `core` | `bcn_20k_train.csv`, `bcn_20k_test.csv` | 1.4 MB |
| `test` | `BCN_20k_test.zip` (6,533 images, no public diagnosis) | 3.33 GB |

Only the `core` group is used: the test images have no diagnosis, so they cannot measure accuracy.

### MONET (model weights)
- **What it is:** CLIP ViT-L/14 trained on dermatology images and text (Kim et al., Nature Medicine 2024); used to score concepts.
- **Source:** Hugging Face `suinleelab/monet` (formerly `chanwkim/monet`), revision `1d1efd0` of 2024-04-11.
- **Licence:** CC BY-NC-SA 4.0 (GitHub repository); the model card excludes any deployed use.
- **Size and place:** 1.71 GB, in `weights/monet/`.

### Downloaded by hand (access with registration)
| Dataset | File in `raw/` | Licence | Constraints |
|---------|----------------|---------|-------------|
| **DDI** (Stanford) | `ddi/ddidiversedermatologyimages.zip` (226 MB) | Stanford Research Use Agreement | Personal non-commercial research only; nothing of the dataset (images included) may be published or shared, nor the download link; no derivative works; no attempt to re-identify anyone; every user registers individually; Stanford may ask for every copy to be deleted. Agreement read in full on 2026-12-26 |
| **DDI-2** (Stanford) | `ddi2/DDI2_ Diverse Dermatology Images- 2_files.zip` (658 MB) and the two CSV files | Stanford DDI-2 Research Use Agreement | Same terms as DDI (personal non-commercial research, nothing published or shared, no derivative works, no re-identification). Agreement read in full on 2026-12-31 |
| **Derm7pt** | `derm7pt/release_v0.zip` (152 MB) | CC BY-NC-ND 4.0 | Academic, non-commercial use only; images not redistributed; Dr. Giuseppe Argenziano keeps all rights |

Converters since package P5a: `neo-data registry ddi` and `neo-data registry derm7pt`. Both are **external test sets**: they are never used to train or tune. DDI images never appear in documents or dashboards (only numbers), because the agreement forbids publishing any part of the dataset.

Package P5d adds `neo-data registry ddi2`: DDI-2 is an external test set with the same rules as DDI (no image in documents or dashboards). The converter checks every image against the MD5 in the file list of DDI-2.

### ISIC Archive collections (package P5b)
Downloaded with `neo-data isic <key>` from the public ISIC Archive API, one JPEG per image. Each collection is pinned in `neo/data/isic.py` (number of images, total size, digest of the image list, read on 2026-12-27): the command stops if the live collection changed. Every image is checked by the MD5 of the server and by its size without the licence blocks (XMP and IPTC, about 3.2 kB) that ISIC adds to the served files.

| Key | Collection (ISIC id) | Images | Size | Licence | Notes |
|-----|----------------------|--------|------|---------|-------|
| `hiba` | HIBA Skin Lesions, Buenos Aires (175) | 1,635 | 545 MB | CC BY | DOI 10.34970/559884; collection 176 has the same images, 251 (DOI 10.34970/587329) a subset of 1,616 |
| `pad_ufes_20` | PAD-UFES-20, Brazil (406) | 2,298 | 230 MB | CC BY | smartphone photos; data descriptor 10.1016/j.dib.2020.106221 |
| `bald` | BALD, acral lesions (410) | 666 | 12 MB | CC BY-NC | no lesion or patient ID; extra metadata at github.com/kittler/BALD |
| `chile_sk` | Clonal seborrheic keratoses, Chile (534) | 150 | 36 MB | CC BY | all with histology |
| `derm12345` | DERM12345, Türkiye (399) | 12,345 | 1.86 GB | CC BY | Sci Data 2024; patient ID, no lesion ID |
| `mskcc_skin_tone` | MSKCC Skin Tone Labeling (413) | 4,879 | 5.85 GB | CC BY | 64 patients, all benign without a diagnosis: for skin tone only |

Each collection gets its own registry: `neo-data registry hiba` (and so on). They are **external test sets**, like DDI and Derm7pt.

## The data registry
One CSV file per dataset in `registry/`, one row per image, **the same columns for all**. Everything that follows (EDA, splits, embeddings, evaluation by subgroup) reads only the registry.

| Column | Meaning |
|--------|---------|
| `uid` | unique identifier: `<source>/<image_id>` |
| `source` | dataset, for example `ham10000` |
| `image_id` | identifier given by the authors |
| `file` | image path, relative to `NEO_DATA_DIR` |
| `modality` | `dermoscopic`, `clinical` or `smartphone` |
| `diagnosis` | label in the common vocabulary (below) |
| `diagnosis_original` | label as written in the source |
| `malignant` | true or false, derived from `diagnosis`; empty for `other` |
| `label_source` | `histology`, `follow_up`, `consensus`, `confocal`, `single_expert`, `unknown` |
| `lesion_id`, `patient_id` | same lesion, same patient |
| `centre`, `country` | acquisition centre and country |
| `age`, `sex`, `site` | age, sex, anatomical site |
| `fitzpatrick`, `fitzpatrick_method` | phototype 1–6 (or a group such as `3-4` when the source gives groups) and how it was established |
| `ethnicity_self_reported` | self-reported ethnicity, never inferred |
| `artifacts` | artifacts found by the audit (ink, ruler…) |
| `license`, `license_url`, `source_doi` | licence and source **per image** |

**Diagnosis vocabulary**: the 7 classes of HAM10000, `akiec`, `bcc`, `bkl`, `df`, `mel`, `nv`, `vasc`; since package P5a also `scc` (invasive squamous cell carcinoma and keratoacanthoma; in situ stays in `akiec`), `other_malignant`, `other_benign` and `other` (malignancy not stated by the source). The exact source label is always in `diagnosis_original`.

**Malignant for the malignancy score:** `mel`, `bcc`, `akiec`, `scc`, `other_malignant`. `akiec` (actinic keratoses and intraepithelial carcinoma) is counted as malignant, as in Tschandl 2020 (decided on 2026-11-17).

**Missing in HAM10000:** patient identifier, phototype, ethnicity. The columns stay empty.

**DDI** (656 clinical photos, all with histology): phototype in three groups (`1-2`, `3-4`, `5-6`); no patient, lesion, age, sex or site in the public metadata, so each image counts as its own lesion. **Derm7pt** (1,011 cases, 2,013 images): one clinical and one dermoscopic image per case, with the case as lesion (9 cases have only the dermoscopic one); `label_source` is `histology` for excised lesions, `follow_up` or `unknown` otherwise; the seven-point criteria are in `registry/derm7pt_criteria.csv`.

**ISIC collections**: the label comes from the deepest level of the ISIC diagnosis hierarchy (`diagnosis_3`, else `diagnosis_2`, else only benign or malignant → `other_benign` / `other_malignant`). Actinic keratoses are "indeterminate" for ISIC and malignant for us (`akiec`), so the counts of malignant images differ. `lesion_id` and `patient_id` come from ISIC when given; without a lesion ID each image counts as its own lesion. The split stays by lesion (decided on 2026-12-27). `modality` is `smartphone` for PAD-UFES-20.

**BCN20000** (12,413 images, 3,576 lesions): the 8 classes map directly to the common labels (`AK` → `akiec`, `SCC` → `scc`). The paper says every malignancy was confirmed by histology, so `label_source` is `histology` for MEL, BCC and SCC and `unknown` for the rest. Whether `SCC` includes in situ carcinoma is not stated.

**DDI-2** (665 clinical photos of 550 self-identified Asian patients, all with histology): labels from `diagnosis_general`; squamous cell carcinoma in situ goes to `akiec`, invasive to `scc`; actinic keratosis goes to `akiec` although DDI-2 calls it benign. The patient ID is kept, each photo counts as its own lesion. Fitzpatrick type as given (`3`, or `3-4` when two types are written); `ethnicity_self_reported` is the self-described background, or `Asian` when there is none.

## Data card (package P6)

`neo-data datacard` counts, from the registries, what every dataset contains: images, lesions, patients, modality, diagnoses and how they are confirmed, Fitzpatrick phototypes and how they were assessed, sex, age, body sites, centres, countries, licences and DOIs. Values the source does not give are counted as `unknown`, never guessed. It writes `registry/data_card.json` (one full card per registry) and `registry/data_card.csv` (overview) in `NEO_DATA_DIR`; no image is read. The commented card is in [`docs/25_data_card_M2.md`](../../docs/25_data_card_M2.md) (Italian), and the M2 dashboard shows an example in its Data tab.
