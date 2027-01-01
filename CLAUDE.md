# Neo Helper — project conventions

## Language rule
- **Code is always in English**: scripts, source files, identifiers, comments, docstrings, CLI help and log/output messages, config files. Anyone should be able to read the code and understand what to do.
- **Git and GitHub are in English too**: commit messages, branch names, and the title and text of every issue and pull request.
- **Issue titles start with a milestone prefix** `M<milestone>.<n>_`, e.g. `M1.2_Write notes on ...` = 2nd issue of milestone M1. Number new issues after the last one in the same milestone.
- **Commit subjects start with the milestone**, then the package if there is one, then the issues the commit closes, then a colon and the description:
  - `M1-P3 #6 #7: Add notes on explainability and agents/MCP` = milestone M1, literature package 3, closes issues #6 and #7;
  - `M1-P3: Update MONET note from full text` = same package, no issue closed;
  - `M2: Add HAM10000 download script` = milestones without packages.
  
  In the body, write `Closes #6, closes #7` so GitHub closes the issues on push. Never reword commits that are already pushed.
- **Documentation and audio stay in Italian**: everything in `docs/` (roadmap, literature notes in `docs/papers/`, audio scripts in `docs/audio/`, diary), generated Word files and MP3 episodes.
- **README files are in three languages** (since 2026-11-14): `README.md` is English, `README_it.md` Italian, `README_es.md` Spanish, in the repository root, in `ml/` and in `ml/data/`. Each starts with the language switch line. When one changes, update all three in the same commit.
- Text that is *content* produced by a script (e.g. Word document titles, ID3 tags of Italian episodes) may stay in Italian; the code around it is English.

## Repository layout
- `docs/` — research documentation (Italian). `docs/diario.md` is the project log: update it at the end of each work session.
- `docs/papers/` — one literature note per paper; `docs/refs.bib` — BibTeX.
- `docs/audio/` — spoken-style scripts for the audio episodes.
- `docs/figures/` — figures: the SVG is the source, the PNG is rendered from it with headless Chrome (2x scale). The decision storyboards (`storyboard_0N_*.svg`) are in English.
- `docs/dashboard/` — interactive dashboards: one self-contained HTML file per milestone (no external dependencies), code in English, visible texts in Italian, English and Spanish with a language switch. Each has a Markdown summary in `docs/` (e.g. `docs/10_dashboard_M1.md`).
- `tools/` — helper scripts (`build_word.sh`, `build_audio.py`, `build_dashboard_m2.py`, `build_dashboard_m3.py`). Each milestone has its own dashboard: during milestone 3 run `build_dashboard_m3.py`; those of M1 and M2 are closed and stay as they are. `build_dashboard_m2.py` collects the facts of the M2 dashboard (modules, functions, imports, test results, data on disk, commits) from the project; run it with the ML environment after every work package. Module and test descriptions in the dashboard are hand-written in three languages: add them when a module or test is new (the dashboard flags missing ones).
- `ml/` — machine-learning code (package `neo`, tests in `ml/tests/`), managed with `uv`. Datasets, weights and embeddings live outside the repository, in `NEO_DATA_DIR` (default `~/neo-helper-data`).
- `outputs/` — generated files, not tracked by git. MP3s go to `~/Music/Neo Helper` (Spotify local files).

## Literature workflow
1. Find papers with the PubMed / alphaXiv MCP connectors; always record the DOI.
2. Write the note in `docs/papers/`; mark unverified facts with ⚠️ and say whether the full text or only the abstract was read.
3. `tools/build_word.sh` → Word files; write the spoken script in `docs/audio/`; `.venv/bin/python tools/build_audio.py` → MP3s.

## ML environment and tests
- The repository is inside an iCloud-synced folder, which breaks a virtual environment kept in `ml/.venv`. The ML environment is in `~/.venvs/neo-helper-ml`; run commands from any folder as `UV_PROJECT_ENVIRONMENT="$HOME/.venvs/neo-helper-ml" uv run --project ml <command>`. Never create `ml/.venv`. The root `.venv` (Python 3.10) is only for the documentation tools.
- Give the user commands that work from any folder (the app terminal starts in the repository root).
- When reporting test results, be explicit: list which tests ran, what each one checks and how it ended (a table per test file), not only the total.
- Downloads: show the dry run (files, real sizes) and wait for the user's permission before `--yes`.

## How Cesar follows the code (decided 2026-11-28)
Three tools together, for every work package from M2-P4 on:
1. **Dashboard** — regenerate the dashboard of the current milestone (M3: `docs/dashboard/neo_helper_M3.html` with `tools/build_dashboard_m3.py`) at the end of the package; write the three-language descriptions of new modules and tests.
2. **One pull request per package** — work on a branch (e.g. `m2-p4-baselines`), never commit package work directly to `main`. The PR body (English) has a guided tour: which files to read, in which order, and why; add short inline review comments on the key lines. Cesar reviews and merges; never merge it yourself.
3. **Code cards** — update `docs/14_schede_codice_M2.md` (for milestone 3, `docs/30_schede_codice_M3.md`) (Italian, spoken style, one card per module) and rebuild the Word with `tools/build_word.sh`, for NotebookLM.

## Word files per package (decided 2026-12-01)
- From M2-P4 on, every package has its own Word summary with only that package's progress, named `M<milestone>_P<package>_<topic>.docx` (e.g. `outputs/milestone2/M2_P4_baseline_congelate.docx`), so files sort in order and are not confused. Its source is one Markdown summary in `docs/` (e.g. `docs/15_riassunto_M2_P4.md`), added to `tools/build_word.sh`. Update the same file while the package goes on (P4a, P4b, ...).
- **Never overwrite a Word file Cesar already has (decided 2026-12-14).** Every package step (P4b, P4c, ...) and every in-depth guide gets a **new** Word file with its own Markdown source, e.g. `M2_P4b_panderm_in_timm.docx` from `docs/16_panderm_in_timm.md`. Build only the new file with `tools/build_word.sh <file.docx>`; running the script without arguments rebuilds everything.
