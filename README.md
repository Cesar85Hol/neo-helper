# Neo Helper

**English** · [Italiano](README_it.md) · [Español](README_es.md)

> Clinical decision support system (CDSS) for the analysis of images of nevi and skin lesions.
> Web + mobile, orchestrated multi-agent architecture, with tools exposed through MCP.
> Study and research project, open source. **It is not a medical device** and does not replace the physician.

## Personal goals of the project
1. Go deeper into **medical image analysis** (classification, segmentation, explainability, calibration).
2. Learn to design **pools of agents** with an **orchestrator** that coordinates specialised agents.
3. Use **MCP (Model Context Protocol)** to expose models and instruments as reusable tools.
4. Build an end-to-end product: model → API → web interface → mobile app.
5. Check whether the state of the art also works on **Latin American and Asian** skin, and make Neo Helper **usable by research centres with few resources**, in particular in Latin America (RQ6).

## Code
| Folder | Content |
|--------|---------|
| [ml/](ml/README.md) | Machine-learning code: environment, datasets, data registry, baselines (Milestone 2 onwards) |
| [ml/data/](ml/data/README.md) | Provenance and licences of the datasets; the common data registry |
| [tools/](tools/) | Helper scripts for the documentation (Word files, audio episodes) |

## Documentation
The research documentation in `docs/` is written in Italian.

| File | Content |
|------|---------|
| [docs/00_roadmap.md](docs/00_roadmap.md) | Work plan in the style of a master's thesis: phases, deliverables, milestones |
| [docs/01_stato_dell_arte.md](docs/01_stato_dell_arte.md) | Literature: key papers, research questions, gaps |
| [docs/02_risorse.md](docs/02_risorse.md) | Datasets, pre-trained models, libraries, UI and mobile tools |
| [docs/03_architettura.md](docs/03_architettura.md) | Architecture of the system and of the agent pool / MCP |
| [docs/04_etica_regolatorio.md](docs/04_etica_regolatorio.md) | Disclaimer, privacy, bias, MDR / AI Act |
| [docs/05_scelte_e_pipeline.md](docs/05_scelte_e_pipeline.md) | Confirmed choices, licences, pipeline, ISIC 2019, new data, annotation |
| [docs/06_verifiche_M1.md](docs/06_verifiche_M1.md) | Check of references and licences (M1.9) |
| [docs/07_domande_di_ricerca.md](docs/07_domande_di_ricerca.md) | Research questions RQ1–RQ6 and original contribution |
| [docs/08_revisione_M1.md](docs/08_revisione_M1.md) | Final review of Milestone 1 |
| [docs/09_pelli_non_chiare.md](docs/09_pelli_non_chiare.md) | Datasets and studies on non-light skin (RQ6) |
| [docs/10_dashboard_M1.md](docs/10_dashboard_M1.md) | **Dashboard: how we left Milestone 1** (choices, RQs, steps) |
| [docs/11_eda_ham10000.md](docs/11_eda_ham10000.md) | Exploratory analysis of HAM10000 and the split by lesion |
| [docs/12_riassunto_M2_parte1.md](docs/12_riassunto_M2_parte1.md) | Milestone 2, first part: what was done (environment, data, EDA) |
| [docs/13_dashboard_M2.md](docs/13_dashboard_M2.md) | Milestone 2 dashboard: data, code and tests linked |
| [docs/14_schede_codice_M2.md](docs/14_schede_codice_M2.md) | Code cards of milestone 2: one plain-language card per code file (Italian, also as Word for NotebookLM) |
| [docs/15_riassunto_M2_P4.md](docs/15_riassunto_M2_P4.md) | Milestone 2, package 4: frozen-backbone baselines and their results (Italian, also as Word `M2_P4_baseline_congelate.docx`) |
| [docs/16_panderm_in_timm.md](docs/16_panderm_in_timm.md) | Package 4b in depth: how the PanDerm weights were put into a timm model, and what the licence allows (Italian, also as Word `M2_P4b_panderm_in_timm.docx`) |
| [docs/17_piano_P4d_teste.md](docs/17_piano_P4d_teste.md) | Package 4d plan: richer heads than logistic regression on the frozen backbones, from the current literature (Italian, also as Word `M2_P4d_piano_teste.docx`) |
| [docs/26_chiusura_M2.md](docs/26_chiusura_M2.md) | **How we left Milestone 2**: what was built, results, decisions (Italian) |
| [docs/27_piano_M3_P1.md](docs/27_piano_M3_P1.md) | Milestone 3, package 1: plan, selection rule written before the results, all the numbers (Italian) |
| [docs/28_riassunto_M3_P1.md](docs/28_riassunto_M3_P1.md) | Milestone 3, package 1: summary, with LoRA explained (Italian, also as Word `M3_P1_fine_tuning_e_LoRA.docx`) |
| [docs/29_dashboard_M3.md](docs/29_dashboard_M3.md) | Milestone 3 dashboard: what it shows and how it is updated (Italian) |
| [docs/30_schede_codice_M3.md](docs/30_schede_codice_M3.md) | Code cards of milestone 3 (Italian, also as Word) |
| [docs/31_piano_M3_P2.md](docs/31_piano_M3_P2.md) | Milestone 3, package 2: plan for calibration and "I don't know", written before the results (Italian) |
| [docs/32_riassunto_M3_P2.md](docs/32_riassunto_M3_P2.md) | Milestone 3, package 2: summary, the three answers and their results (Italian, also as Word `M3_P2_calibrazione_e_non_so.docx`) |
| [docs/dashboard/](docs/dashboard/) | Interactive dashboards in Italian, English and Spanish, one per milestone: `neo_helper_M1.html` and `neo_helper_M2.html` (as they were at closing), `neo_helper_M3.html` (in progress: final model, LoRA explained, thresholds and "don't know", results, code) |
| [docs/annotazione/](docs/annotazione/) | Instructions for annotators (Italian, English, Spanish) |
| [docs/figures/](docs/figures/) | Decision storyboards |
| [docs/audio/](docs/audio/) | Scripts of the audio episodes |
| [docs/diario.md](docs/diario.md) | Project log: decisions taken, things to verify, notes |
| [docs/papers/](docs/papers/) | Reading notes on the papers |
| [docs/refs.bib](docs/refs.bib) | BibTeX bibliography |

## Licences
- Code: [MIT](LICENSE)
- Documentation (`docs/`): [CC BY 4.0](docs/LICENSE)
- Third-party datasets and models remain subject to their own licences (often CC BY-NC).

## Status
- [x] Phase 0 — Documentation set-up
- [x] Phase 1 — Literature review (**Milestone 1 closed on 2026-11-10**; summary in [docs/10_dashboard_M1.md](docs/10_dashboard_M1.md))
- [x] Phase 2 — Data and baselines (**Milestone 2 closed on 2026-12-31**; summary in [docs/26_chiusura_M2.md](docs/26_chiusura_M2.md))
- [ ] Phase 3 — Model and evaluation (in progress: done package 1, fine-tuning, the frozen model stays; and package 2, calibration and "I don't know")
- [ ] Phase 4 — Agents and MCP
- [ ] Phase 5 — Web app
- [ ] Phase 6 — Mobile app
- [ ] Phase 7 — Final evaluation and writing
