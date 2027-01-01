# ml/ — machine-learning code of Neo Helper

**English** · [Italiano](README_it.md) · [Español](README_es.md)

The code from Milestone 2 onwards lives here: data, baselines with frozen backbones, evaluation.

## Requirements
- macOS, Linux or Windows; Python 3.12 (`uv` downloads it by itself).
- [`uv`](https://docs.astral.sh/uv/): on a Mac, `brew install uv`.
- No GPU required: everything also runs on **CPU only**, more slowly.

## First run
From the `ml/` folder:

```bash
uv sync
```

Creates the environment `ml/.venv` with the exact versions written in `uv.lock`.

```bash
uv run neo-check
```

Prints versions, available devices and the data folder, then runs a trial with 10 fake images.
To try the CPU-only path: `uv run neo-check --device cpu`.

```bash
uv run pytest
```

Runs the tests. Each test is listed by name with its result (`PASSED`, `FAILED` or `SKIPPED`), followed by a summary line.

## What the tests check
| File | What it checks |
|------|----------------|
| `tests/test_environment.py` | data folder from `NEO_DATA_DIR`; device choice (MPS, CUDA, CPU) and errors for unknown or unavailable devices; embeddings of fake images on every device; same embeddings on CPU and GPU |
| `tests/test_data.py` | catalogue entries complete; download with checksum, skip when already present, rejection of corrupted files; safe zip extraction; dry run downloads nothing; HAM10000 conversion; registry validation |
| `tests/test_external_datasets.py` | DDI and Derm7pt conversion: labels in the common vocabulary, malignancy as in the source, phototype groups, one row per image with the case as lesion, seven-point criteria lined up, side tables skipped when loading all registries |
| `tests/test_isic.py` | ISIC collections: labels from the diagnosis hierarchy, registry columns, lesion and patient IDs, smartphone modality, malignancy differences, manifest pinned and image host checked, only incomplete images downloaded again, licence blocks not counted in the size |
| `tests/test_bcn20000.py` | BCN20000 conversion: labels in the common vocabulary, registry columns and lesion IDs, histology only for malignancies, stop on an unknown class, only the labelled part downloaded by default |
| `tests/test_datacard.py` | data card (P6): counts of one registry, missing values counted as `unknown` (never guessed), rare body sites grouped, one registry at a time, overview table, JSON and CSV files written |
| `tests/test_ddi2.py` | DDI-2 conversion: labels in the common vocabulary (SCC in situ and actinic keratosis to `akiec`), image file found for every photo ID, registry columns and patient IDs, stop on an unknown malignancy value, MD5 check |
| `tests/test_split_and_duplicates.py` | no lesion in two parts; 70/15/15 fractions; class proportions kept; same seed gives the same split; leaks and missing images are detected; a published split is not overwritten; duplicates found and classified; charts drawn and saved |
| `tests/test_concepts.py` | concept score high when the image matches the words, low when it does not; averaging over terms and templates; scores between 0 and 1; clear message when the weights are missing; cached vectors reused only for the same images |
| `tests/test_artifacts.py` | dark corners: none on a full-frame picture, present with a round field of view, smaller with a wider opening, not triggered by a dark lesion in the centre |
| `tests/test_backbones.py` | every backbone has pinned, verified weights; vector size and number of parameters; patches and blocks of the vision transformers; four stages of ResNet-50; backbones frozen; images prepared as a 224 × 224 square; clear message when the weights are missing; real weights loaded; one vector per image in order; saved vectors reused only for the same images |
| `tests/test_baseline.py` | malignancy score, specificity at fixed sensitivity and partial AUC on hand-computed examples; bootstrap draws whole lesions and is reproducible; linear head learns separable classes; cross-validation never splits a lesion; the test part is never used; all subgroups reported; runs recorded in MLflow |
| `tests/test_cpu_timing.py` | processor timings: head settings read from the table, backbones timed in batches and one case at a time, attentive head extrapolated to all epochs and networks |
| `tests/test_panderm.py` | PanDerm translation on a small ViT: same weights back, attention bias q-zeros-v, loading stops on a missing or wrong-shaped weight, sine-cosine positions, real checkpoint positions |
| `tests/test_finetune.py` | fine-tuning: before training the model equals the frozen one; a step changes only the chosen weights; the held-out fifth never splits a lesion; image order kept; starting point and every epoch recorded; stopping early keeps the planned decay |
| `tests/test_final_models.py` | the selection rule (a model wins only when every check passes, a missing comparison stops it); settings equal to the best of the search; saved weights give back the same model; predictions of other images refused |
| `tests/test_calibration.py` | calibration and "don't know": training frequencies put back exactly; temperature corrects over-confidence; threshold and calibration error equal to hand computations; a lesion counts once; on new simulated cases the errors stay within the promised 5% on average; the three answers; sets of diagnoses; unusual images; the three success criteria |
| `tests/test_crop.py` | lesion crop: square, contains the lesion, stays inside the image; centred square for an empty mask; stop on a missing mask |
| `tests/test_isic2018_test.py` | ISIC 2018 test set: valid registry of its own, label without an image left out, stop on an unknown class, known to `neo-data` |

The tests never use the network or the real datasets: they work on small fake files in a temporary folder.

## If the project is in a folder synced with iCloud
On macOS, iCloud marks some files inside `ml/.venv` as "hidden", and Python 3.12 ignores them: the result is the error `ModuleNotFoundError: No module named 'neo'`. A symbolic link is not enough: iCloud renames it.

The real solution is to keep the project **outside** synced folders. Otherwise, tell `uv` to put the environment elsewhere, in every terminal before the other commands:

```bash
export UV_PROJECT_ENVIRONMENT="$HOME/.venvs/neo-helper-ml"
```

Then `uv sync` and the other commands work as above. From any folder of the repository, in one line:

```bash
UV_PROJECT_ENVIRONMENT="$HOME/.venvs/neo-helper-ml" uv run --project ml pytest ml/tests
```

## In VS Code
1. Open the project folder.
2. `Cmd+Shift+P` → **Python: Select Interpreter** → choose `ml/.venv/bin/python` (or `~/.venvs/neo-helper-ml/bin/python` in the iCloud case).
3. In notebooks, choose the same interpreter as kernel.

## Where the data lives
Data, model weights and cached embeddings are **not** in the repository. They are in the folder given by the `NEO_DATA_DIR` environment variable; if it is not set, in `~/neo-helper-data`.

| Sub-folder | Content |
|------------|---------|
| `raw/` | datasets as downloaded |
| `registry/` | common data registry (one row per image) and splits |
| `weights/` | backbone weights |
| `embeddings/` | cached embeddings, one file per backbone and dataset |
| `mlruns/` | experiments tracked with MLflow |
| `predictions/` | validation probabilities of the heads (package P4d); not shared, like the vectors |
| `finetuning/` | fine-tuning runs and weights (package M3-P1); never shared, PanDerm is CC BY-NC-ND |

Datasets, licences and the registry format are described in [data/README.md](data/README.md).

## Structure
| Path | Content |
|------|---------|
| `pyproject.toml` | dependencies and tool configuration |
| `uv.lock` | exact versions, generated by `uv` (not edited by hand) |
| `neo/paths.py` | data folders |
| `neo/device.py` | device choice: MPS, CUDA or CPU |
| `neo/check.py` | environment check (`neo-check`) |
| `neo/data/` | dataset catalogue, downloads, data registry, duplicate search, split by lesion, converters of HAM10000, DDI, DDI-2, Derm7pt, BCN20000 and the ISIC collections, data card (`neo-data`) |
| `neo/concepts.py` | MONET concept scores (image and text in the same vector space) |
| `neo/plots.py` | chart helpers with one colour-blind-safe style |
| `neo/backbones.py` | frozen backbones (ResNet-50, ViT-B/16, DINOv2, PanDerm): loading, image preparation, vectors saved once; Derm Foundation as an external backbone whose vectors come from `tf/` |
| `neo/panderm.py` | PanDerm checkpoint translated into timm's ViT-L/16 and loaded strictly (the authors' code is not copied: ND licence) |
| `neo/heads.py` | linear head: standardisation + logistic regression, C chosen by cross-validation by lesion |
| `neo/metrics.py` | metrics with confidence intervals (bootstrap by lesion) |
| `neo/baseline.py` | baselines on validation, by subgroup, recorded in MLflow (`neo-baseline`) |
| `neo/probes.py` | catalogue of heads (logistic, MLP, kNN, SVM, boosting, attentive probe, TabPFN-2.5) and the choice of their settings |
| `neo/head_study.py` | comparison of the heads on validation, with paired bootstrap (`neo-heads`) |
| `neo/cpu_timing.py` | processor-only timings of the backbones and heads, for RQ6 (`neo-timing`) |
| `neo/crop.py` | does cropping around the lesion help? (`neo-crop`) |
| `neo/finetune.py` | fine-tuning of the backbone, last 4 blocks or LoRA, and choice of learning rate and epochs (`neo-finetune`) |
| `neo/final_models.py` | final models with three seeds, comparison and selection rule (`neo-final`) |
| `neo/calibration.py` | honest probabilities, two thresholds for three answers, sets of diagnoses, unusual images (`neo-calibrate`) |
| `tf/` | separate TensorFlow environment (`~/.venvs/neo-helper-tf`) and the script that computes the Derm Foundation vectors (package P4c) |
| `results/` | summary tables of the baselines and final models (validation and ISIC 2018; never the HAM10000 test) |
| `notebooks/` | analysis notebooks, committed without outputs |
| `splits/` | published train / validation / test splits (never regenerated) |
| `tests/` | automatic tests |

## Useful commands
| Purpose | Command |
|---------|---------|
| Show the datasets and what is on disk | `uv run neo-data list` |
| Build the registry of an external test set (DDI, Derm7pt) | `uv run neo-data registry ddi` |
| Download ISIC Archive collections (dry run without `--yes`) | `uv run neo-data isic all` |
| Download BCN20000 (dry run without `--yes`) | `uv run neo-data download bcn20000` |
| Compute the image vectors of the backbones | `uv run neo-data embed ham10000` |
| Train and measure the baselines on validation | `uv run neo-baseline ham10000` |
| Compare the heads on validation | `uv run neo-heads ham10000` |
| Time backbones and heads on the processor only (RQ6) | `uv run neo-timing ham10000 --threads 2` |
| Time the fine-tuning recipes, nothing saved | `uv run neo-finetune timing` |
| Compare the final models and apply the selection rule (minutes) | `uv run neo-final compare` |
| Calibration, thresholds and "don't know" (seconds) | `uv run neo-calibrate` |
| Compute the Derm Foundation vectors (TensorFlow, CPU, about 9 hours) | `UV_PROJECT_ENVIRONMENT="$HOME/.venvs/neo-helper-tf" uv run --project tf python tf/embed_derm_foundation.py ham10000` |
| Look at the runs in MLflow | `uv run mlflow ui --backend-store-uri "sqlite:///$HOME/neo-helper-data/mlruns/mlflow.db"` |
| Add a library | `uv add name` |
| Add a development tool | `uv add --dev name` |
| Check the code style | `uv run ruff check .` |
| Re-align the environment with the lock file | `uv sync` |
