# Neo Helper

[English](README.md) · **Italiano** · [Español](README_es.md)

> Sistema di supporto alla decisione clinica (CDSS) per l'analisi di immagini di nevi e lesioni cutanee.
> Web + mobile, architettura multi-agente orchestrata, con tool esposti via MCP.
> Progetto di studio e ricerca, open source. **Non è un dispositivo medico** e non sostituisce il medico.

## Obiettivi personali del progetto
1. Approfondire l'**analisi di immagini mediche** (classificazione, segmentazione, explainability, calibrazione).
2. Imparare a progettare **pool di agenti** con un **orchestratore** che coordina agenti specializzati.
3. Usare **MCP (Model Context Protocol)** per esporre modelli e strumenti come tool riutilizzabili.
4. Costruire un prodotto end-to-end: modello → API → interfaccia web → app mobile.
5. Verificare se lo stato dell'arte funziona anche su pelli **latinoamericane e asiatiche**, e rendere Neo Helper **usabile da centri di ricerca con poche risorse**, in particolare in America Latina (RQ6).

## Codice
| Cartella | Contenuto |
|----------|-----------|
| [ml/](ml/README_it.md) | Codice di machine learning: ambiente, dataset, registro dati, baseline (dalla Milestone 2) |
| [ml/data/](ml/data/README_it.md) | Provenienza e licenze dei dataset; il registro dati comune |
| [tools/](tools/) | Script di supporto per la documentazione (file Word, episodi audio) |

## Documentazione
La documentazione di ricerca in `docs/` è scritta in italiano.

| File | Contenuto |
|------|-----------|
| [docs/00_roadmap.md](docs/00_roadmap.md) | Piano di lavoro "stile tesi magistrale": fasi, deliverable, milestone |
| [docs/01_stato_dell_arte.md](docs/01_stato_dell_arte.md) | Letteratura: paper chiave, domande di ricerca, gap |
| [docs/02_risorse.md](docs/02_risorse.md) | Dataset, modelli pre-addestrati, librerie, tool UI e mobile |
| [docs/03_architettura.md](docs/03_architettura.md) | Architettura del sistema e del pool di agenti / MCP |
| [docs/04_etica_regolatorio.md](docs/04_etica_regolatorio.md) | Disclaimer, privacy, bias, MDR / AI Act |
| [docs/05_scelte_e_pipeline.md](docs/05_scelte_e_pipeline.md) | Scelte confermate, licenze, pipeline, ISIC 2019, nuovi dati, annotazione |
| [docs/06_verifiche_M1.md](docs/06_verifiche_M1.md) | Verifica dei riferimenti e delle licenze (M1.9) |
| [docs/07_domande_di_ricerca.md](docs/07_domande_di_ricerca.md) | Domande di ricerca RQ1–RQ6 e contributo originale |
| [docs/08_revisione_M1.md](docs/08_revisione_M1.md) | Revisione finale della Milestone 1 |
| [docs/09_pelli_non_chiare.md](docs/09_pelli_non_chiare.md) | Dataset e studi su pelli non chiare (RQ6) |
| [docs/10_dashboard_M1.md](docs/10_dashboard_M1.md) | **Dashboard: come siamo usciti dalla Milestone 1** (scelte, RQ, passi) |
| [docs/11_eda_ham10000.md](docs/11_eda_ham10000.md) | Analisi esplorativa di HAM10000 e divisione per lesione |
| [docs/12_riassunto_M2_parte1.md](docs/12_riassunto_M2_parte1.md) | Milestone 2, prima parte: cosa è stato fatto (ambiente, dati, EDA) |
| [docs/13_dashboard_M2.md](docs/13_dashboard_M2.md) | Dashboard della M2: dati, codice e test collegati |
| [docs/14_schede_codice_M2.md](docs/14_schede_codice_M2.md) | Schede del codice della M2: una scheda in parole semplici per ogni file di codice (anche in Word per NotebookLM) |
| [docs/15_riassunto_M2_P4.md](docs/15_riassunto_M2_P4.md) | Milestone 2, pacchetto 4: baseline con backbone congelati e risultati (anche in Word `M2_P4_baseline_congelate.docx`) |
| [docs/16_panderm_in_timm.md](docs/16_panderm_in_timm.md) | Pacchetto 4b in dettaglio: come i pesi di PanDerm sono stati messi in un modello di timm, e cosa permette la licenza (anche in Word `M2_P4b_panderm_in_timm.docx`) |
| [docs/17_piano_P4d_teste.md](docs/17_piano_P4d_teste.md) | Piano del pacchetto 4d: teste più ricche della regressione logistica sui backbone congelati, dalla letteratura di oggi (anche in Word `M2_P4d_piano_teste.docx`) |
| [docs/26_chiusura_M2.md](docs/26_chiusura_M2.md) | **Come siamo usciti dalla Milestone 2**: cosa è stato costruito, risultati, decisioni |
| [docs/27_piano_M3_P1.md](docs/27_piano_M3_P1.md) | Milestone 3, pacchetto 1: piano, regola di scelta scritta prima dei risultati, tutti i numeri |
| [docs/28_riassunto_M3_P1.md](docs/28_riassunto_M3_P1.md) | Milestone 3, pacchetto 1: riassunto, con LoRA spiegato (anche in Word `M3_P1_fine_tuning_e_LoRA.docx`) |
| [docs/29_dashboard_M3.md](docs/29_dashboard_M3.md) | Dashboard della M3: cosa mostra e come si aggiorna |
| [docs/30_schede_codice_M3.md](docs/30_schede_codice_M3.md) | Schede del codice della M3 (anche in Word) |
| [docs/31_piano_M3_P2.md](docs/31_piano_M3_P2.md) | Milestone 3, pacchetto 2: piano di calibrazione e "non so", scritto prima dei risultati |
| [docs/32_riassunto_M3_P2.md](docs/32_riassunto_M3_P2.md) | Milestone 3, pacchetto 2: riassunto, le tre risposte e i risultati (anche in Word `M3_P2_calibrazione_e_non_so.docx`) |
| [docs/dashboard/](docs/dashboard/) | Dashboard interattive in italiano, inglese e spagnolo, una per milestone: `neo_helper_M1.html` e `neo_helper_M2.html` (come erano alla chiusura), `neo_helper_M3.html` (in corso: modello finale, LoRA spiegato, soglie e "non so", risultati, codice) |
| [docs/annotazione/](docs/annotazione/) | Istruzioni per chi annota (italiano, inglese, spagnolo) |
| [docs/figures/](docs/figures/) | Storyboard delle decisioni |
| [docs/audio/](docs/audio/) | Copioni degli episodi audio |
| [docs/diario.md](docs/diario.md) | Diario di bordo: decisioni prese, cose da verificare, note |
| [docs/papers/](docs/papers/) | Schede di lettura dei paper |
| [docs/refs.bib](docs/refs.bib) | Bibliografia BibTeX |

## Licenze
- Codice: [MIT](LICENSE)
- Documentazione (`docs/`): [CC BY 4.0](docs/LICENSE)
- Dataset e modelli di terze parti restano soggetti alle loro licenze (spesso CC BY-NC).

## Stato
- [x] Fase 0 — Impostazione della documentazione
- [x] Fase 1 — Revisione della letteratura (**Milestone 1 chiusa il 2026-11-10**; riepilogo in [docs/10_dashboard_M1.md](docs/10_dashboard_M1.md))
- [x] Fase 2 — Dati e baseline (**Milestone 2 chiusa il 2026-12-31**; riepilogo in [docs/26_chiusura_M2.md](docs/26_chiusura_M2.md))
- [ ] Fase 3 — Modello e valutazione (in corso: fatti il pacchetto 1, fine-tuning, resta il modello congelato; e il pacchetto 2, calibrazione e "non so")
- [ ] Fase 4 — Agenti e MCP
- [ ] Fase 5 — Web app
- [ ] Fase 6 — App mobile
- [ ] Fase 7 — Valutazione finale e scrittura
