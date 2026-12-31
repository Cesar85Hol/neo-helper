# 26 — Come siamo usciti dalla Milestone 2

> **Milestone 2 (dati e baseline) chiusa il 2026-12-31 con il pacchetto P6** (issue #36). Questa pagina si legge in due minuti: dice cosa abbiamo costruito, cosa abbiamo imparato e cosa passa a M3. Per i dettagli si segue il link di ogni riga.
> Versione interattiva in italiano, inglese e spagnolo: [dashboard/neo_helper_M2.html](dashboard/neo_helper_M2.html). Come si legge la dashboard: [13_dashboard_M2.md](13_dashboard_M2.md).

## In una frase
Abbiamo **11 registri di immagini (47.735) con licenza e fonte per ogni immagine**, i **vettori di cinque backbone congelati** per tutti, una **divisione per lesione** di HAM10000 e una **baseline di riferimento**: PanDerm congelato con una logistica, 0,785 di accuratezza bilanciata in validazione. Tutto gira **anche senza GPU**, ed è controllato da **163 test**.

## I numeri della M2
| 11 | 47.735 | 5 | 163 | 11 | 19 |
|---|---|---|---|---|---|
| registri | immagini | backbone congelati | test superati | pull request unite | file Word |

## I pacchetti
| Pacchetto | Date | Cosa | Issue / PR | Dettagli |
|---|---|---|---|---|
| P1 | 11/11 | Ambiente Python con `uv`, percorso solo CPU | #11 | [ml/README_it.md](../ml/README_it.md) |
| P2 | 11–14/11 | Download di HAM10000 e annotazioni di Chanda; registro comune | #12 | [12](12_riassunto_M2_parte1.md) |
| P3 | 14–17/11 | EDA, duplicati, artefatti con MONET, divisione per lesione 70/15/15 | #13 | [11](11_eda_ham10000.md) |
| P4 | 30/11–22/12 | Baseline congelate: P4a backbone liberi, P4b PanDerm, P4d teste, P4c Derm Foundation e TabPFN, tempi su CPU | #14 · PR #38–#43 | [20](20_chiusura_M2_P4.md) |
| P5 | 26–31/12 | Test esterni: P5a DDI e Derm7pt, P5b sei collezioni ISIC, P5c BCN20000, P5d DDI-2; PH2 tolto | #12 · PR #44–#47 | [21](21_riassunto_M2_P5a.md), [22](22_riassunto_M2_P5b.md), [23](23_riassunto_M2_P5c.md), [24](24_riassunto_M2_P5d.md) |
| P6 | 31/12 | Data card, risorse verificate, roadmap, dashboard di uscita | #13, #36 | [25](25_data_card_M2.md), questa pagina |

## Cosa abbiamo costruito
| Pezzo | Cosa fa | Dove |
|---|---|---|
| Catalogo e download | Ogni download fa prima una **prova** (file e dimensioni vere), poi controlla l'impronta di ogni file | `neo-data download`, `neo-data isic` |
| **Registro comune** | Una riga per immagine, 23 colonne, uguali per tutti i dataset: diagnosi nel vocabolario comune, conferma, lesione, paziente, fototipo, sede, centro, **licenza e fonte** | `neo-data registry` |
| Duplicati | Miniature 32 × 32 + MD5: nessuna coppia tra registri diversi; regola per le coppie dentro un dataset | `neo-data duplicates` |
| Divisione | Per `lesion_id`, 70/15/15, pubblicata e controllata | `neo-data split` |
| Artefatti | Bordo nero e concetti di MONET su HAM10000 | `neo-data artifacts` |
| Vettori | DINOv2, PanDerm, ResNet-50, ViT-B/16 (PyTorch) e Derm Foundation (TensorFlow), salvati una volta sola | `neo-data embed`, `ml/tf/` |
| Baseline | Teste lineari e più ricche, intervalli bootstrap, confronti appaiati | `neo-baseline`, `neo-heads` |
| Tempi su CPU | Quanto costa un caso senza GPU (RQ6) | `neo-timing` |
| **Data card** | Chi e che cosa c'è in ogni registro, contato e non indovinato | `neo-data datacard` |

## Cosa abbiamo imparato
1. **PanDerm è il backbone migliore**, davanti a Derm Foundation, DINOv2 e ImageNet, con quasi tutte le teste. Il riferimento per M3 è PanDerm + logistica con logit adjustment (0,785; AUC maligno 0,929), perché ha le probabilità più oneste. La candidata è la testa ad attenzione su tutti i tasselli (0,828), da confermare in M3.1 ([20](20_chiusura_M2_P4.md)).
2. **Il backbone conta più della testa.** Sette teste diverse su PanDerm stanno tra 0,78 e 0,79; il salto vero viene dal leggere tutti i tasselli.
3. **Senza GPU si può:** circa 0,25 s per caso con PanDerm su 2 thread di un processore normale (RQ6).
4. **HAM10000 ha artefatti legati alla diagnosi.** Il bordo nero del dermatoscopio è più frequente nelle maligne; in M3 si controlla che il modello non lo usi come scorciatoia ([11](11_eda_ham10000.md)).
5. **I test esterni sono molto diversi tra loro.** Le maligne vanno dallo 0% al 79%, la modalità dalla dermoscopia allo smartphone, la conferma dal 100% istologico a quasi nulla. I risultati si danno per registro, mai mescolati ([25](25_data_card_M2.md)).
6. **I fototipi sono il punto debole.** Il training non ha fototipi; le pelli V–VI con diagnosi vera sono poco più di 200. Le stime per le pelli scure avranno intervalli larghi ([25 §4](25_data_card_M2.md)).

## Le decisioni della M2
| Data | Decisione |
|---|---|
| 2026-11-11 | Ogni download fa prima la prova; licenza e fonte per immagine nel registro |
| 2026-11-17 | `akiec` conta come maligna nel punteggio di malignità |
| 2026-11-28 | Si segue il codice con dashboard, una PR per pacchetto e schede del codice |
| 2026-12-14 | P4d prima di P4c: teste più ricche sugli stessi vettori, con confronti appaiati |
| 2026-12-22 | Riferimento per M3: PanDerm + logistica con logit adjustment |
| 2026-12-27 | La divisione resta per lesione, anche dove c'è l'ID del paziente |
| 2026-12-28 | Duplicati dentro un dataset: si tolgono le coppie con diagnosi in conflitto, delle altre si tiene una copia |
| 2026-12-31 | PH2 tolto: la fonte ufficiale non esiste più e le copie di terzi non si usano |

## Cosa passa a M3
- **Dati pronti:** 11 registri con vettori dei cinque backbone. Nessun calcolo lungo da rifare per iniziare.
- **Un riferimento chiaro** da battere con il fine-tuning (M3.1), e una candidata da confermare.
- **Il test di HAM10000 mai letto:** si usa una volta sola, alla fine.
- **Cose aperte:**
  - un test esterno con **maschere** per la segmentazione: il candidato è ISIC 2018 Task 1, al posto di PH2;
  - gli **artefatti** dei test esterni;
  - la **data card finale**, con i risultati per sottogruppo accanto ai numeri (M7.1).
