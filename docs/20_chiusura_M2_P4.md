# 20 — Milestone 2, chiusura del pacchetto 4: baseline congelate

> Riassunto finale del pacchetto P4 (issue #14), chiuso il 22 dicembre 2026. Mette insieme P4a, P4b, P4d e P4c, e aggiunge la misura dei tempi su sola CPU per la RQ6. I dettagli sono nei riassunti di ogni passo: [15](15_riassunto_M2_P4.md) (P4a e P4b), [18](18_riassunto_M2_P4d.md) (P4d), [19](19_riassunto_M2_P4c.md) (P4c).
> Tutti i numeri di accuratezza sono sulla **validazione** di HAM10000 (1.509 immagini, 283 maligne). Il test non è mai stato letto: si userà una volta sola, alla fine.

## In una frase
Con i backbone congelati, **PanDerm è il migliore**, e il modo migliore di leggerlo è una **testa ad attenzione su tutti i tasselli** (0,828 di accuratezza bilanciata). Come **riferimento** per M3 scegliamo però PanDerm con la **logistica con logit adjustment** (0,785), perché ha le probabilità più oneste. Tutto gira anche **senza GPU**: un caso richiede circa un quarto di secondo su 2 thread del processore.

## Che cosa abbiamo fatto, in ordine
| Passo | Data | Cosa | Pull request |
|---|---|---|---|
| P4a | 30 novembre | Tre backbone liberi (ResNet-50, ViT-B/16, DINOv2) con una testa lineare | #38, #39 |
| P4b | 8 dicembre | PanDerm, tradotto nel formato di timm e controllato contro il codice degli autori | #40 |
| P4d | 14–16 dicembre | Nove teste in tre livelli, con confronti appaiati sulle stesse immagini | #41 |
| P4c | 20–22 dicembre | Derm Foundation (TensorFlow, ambiente separato) e TabPFN-2.5 | #42 |
| Chiusura | 22 dicembre | Tempi su sola CPU (RQ6), scelta del riferimento | questa |

## Il quadro finale

### I backbone, letti con la stessa testa (logistica con logit adjustment)
| Backbone | Accuratezza bilanciata | AUC maligno | Specificità a sensibilità 95% |
|---|---|---|---|
| ResNet-50 (ImageNet) | 0,622 [0,560; 0,680] | 0,868 | 0,432 |
| ViT-B/16 (ImageNet) | 0,692 [0,630; 0,750] | 0,914 | 0,591 |
| DINOv2 ViT-L/14 | 0,713 [0,654; 0,771] | 0,911 | 0,618 |
| Derm Foundation | 0,755 [0,702; 0,803] | 0,910 | 0,620 |
| **PanDerm ViT-L/16** | **0,785** [0,739; 0,835] | **0,929** | **0,713** |

PanDerm è avanti su tutti gli altri backbone con quasi tutte le teste (confronti appaiati in P4d e P4c).

### Le teste, su PanDerm
| Livello | Testa migliore | Accuratezza bilanciata | AUC maligno |
|---|---|---|---|
| 1 — token di classe | logistic_la / mlp / tabpfn | 0,785–0,790 | 0,925–0,929 |
| 2 — classe + media dei tasselli | logistic_la | 0,797 | 0,929 |
| 3 — tutti i tasselli | **attentive_reg** | **0,828** [0,789; 0,865] | 0,934 |

Cosa abbiamo imparato:
1. **Il backbone conta più della testa**, finché si legge un solo vettore per immagine: con PanDerm sette teste diverse stanno tra 0,78 e 0,79.
2. **Il guadagno vero viene dal leggere tutti i tasselli** con una testa ad attenzione: +0,043 sulla logistica, avanti nel 98,9% dei rimescolamenti.
3. **Una testa più complessa non è sempre meglio.** MLP con 4 milioni di pesi, SVM, boosting e TabPFN non battono una regressione logistica con 7.000 pesi.
4. **Un modello "della pelle" aiuta anche se non ha visto dermoscopia.** Derm Foundation, addestrato su foto cliniche, batte DINOv2. Con le teste "a distanza" (kNN, prototipi) batte perfino PanDerm.

## Il riferimento per M3
- **Riferimento: PanDerm + logistica con logit adjustment.** Classifica quasi come la testa migliore del suo livello, ma ha **le probabilità più oneste**: la log-loss bilanciata in validazione incrociata più bassa (0,598). In M3 servono probabilità affidabili per la calibrazione, per il "non so" e per gli insiemi conformal.
- **Candidata: PanDerm + testa ad attenzione regolarizzata.** Classifica meglio (0,828), ma le sue probabilità sono meno oneste (0,638), e il secondo giro è stato deciso dopo aver visto la validazione. In M3.1 va confermata su dati mai toccati e confrontata con il fine-tuning.
- **Restano documentati ma fuori dal percorso principale:** Derm Foundation (licenza diversa, 3–5 punti sotto PanDerm) e TabPFN-2.5 (alla pari con la logistica, licenza non commerciale). TabPFN potrà tornare utile quando affiancheremo dati clinici in tabella.

## RQ6: funziona senza GPU?
La RQ6 chiede se un centro di ricerca con un computer normale, per esempio in America Latina, può usare il progetto. Il comando nuovo `neo-timing` misura tutto **sul solo processore**. Lo abbiamo provato due volte:
- con **4 thread**, il valore che PyTorch sceglie da solo su questo Mac (i 4 core veloci dell'M4);
- con **2 thread**, per imitare un portatile modesto.

### Quanto ci mette un backbone
| Backbone | Un caso alla volta, 4 thread | Un caso alla volta, 2 thread | Per immagine a gruppi di 32, 2 thread |
|---|---|---|---|
| ResNet-50 | 0,02 s | 0,02 s | 0,12 s ⚠️ |
| ViT-B/16 | 0,04 s | 0,05 s | 0,03 s |
| DINOv2 ViT-L/14 | 0,16 s | 0,31 s | 0,23 s |
| **PanDerm ViT-L/16** | **0,13 s** | **0,25 s** | 0,18 s |
| Derm Foundation (TensorFlow) | — | — | circa 3,1 s (tutti i thread, con il Mac occupato anche da TabPFN) |

⚠️ La ResNet-50 sul processore è **più lenta a gruppi grandi** che un'immagine alla volta. L'ho ricontrollato senza leggere le immagini: circa 115 millesimi per immagine a gruppi di 32, 19 a gruppi di 8. Non è un errore di misura, ma un limite del calcolo delle convoluzioni sul processore con gruppi grandi. Sulla CPU conviene usare gruppi piccoli.

### Quanto ci mette una testa (PanDerm, 7.005 immagini di addestramento)
| Testa | Addestramento, 4 thread | Addestramento, 2 thread | Predizione per immagine |
|---|---|---|---|
| logistica con logit adjustment | 1,0 s | 1,9 s | meno di 0,0001 s |
| attentive_reg (30 epoche, 3 reti) | circa 2 min e mezzo* | circa 4 min e mezzo* | 0,001 s* |

\* Estrapolato da un addestramento breve (2 epoche, una rete): 3,5 s con 4 thread e 5,7 s con 2 thread.

### Cosa significa
- **Un caso costa circa un quarto di secondo** con PanDerm e la testa di riferimento, anche su 2 thread. Quasi tutto il tempo è del backbone; la testa è istantanea.
- **Calcolare i vettori di un dataset intero** come HAM10000 (10.015 immagini) richiede circa **30 minuti** con PanDerm su 2 thread. Si fa una volta sola.
- **Addestrare le teste** richiede da qualche secondo a qualche minuto: si può fare su un portatile.
- **Derm Foundation è l'eccezione:** circa 3 secondi per immagine e quasi 9 ore per HAM10000. È un altro motivo per tenerlo fuori dal percorso principale.
- ⚠️ **Limite della misura:** l'M4 è un processore molto veloce, con unità dedicate al calcolo matriciale. Un PC economico con un processore Intel o AMD di qualche anno fa sarà più lento, forse di diverse volte. Va rimisurato su un computer di quel tipo, se ne troveremo uno (M5, pacchetto per i centri con poche risorse).

## Licenze
| Modello | Licenza | Cosa comporta |
|---|---|---|
| PanDerm | CC BY-NC-ND 4.0 | ricerca non commerciale; i pesi non si ridistribuiscono, nemmeno modificati |
| Derm Foundation | termini HAI-DEF | ricerca; niente decisioni sanitarie automatiche |
| TabPFN-2.5 | v1.1 non commerciale | solo ricerca, anche per i risultati |
| DINOv2, ViT-B, ResNet-50 | Apache 2.0 | liberi: sono il **percorso con licenza libera** di M3.1 (DINOv2 il migliore, 0,713) |

## Limiti di P4
1. **Solo validazione e un solo dataset.** I numeri vanno confermati sul test di HAM10000 e sui dataset esterni (P5 e M3.5).
2. **Il secondo giro della testa ad attenzione** è stato deciso dopo aver visto la validazione.
3. **Impostazioni al bordo della griglia, non allargate** (deciso con Cesar il 22/12): SVM e boosting su tutti i backbone, passo della MLP su Derm Foundation, epoche di DINOv2 con la testa ad attenzione. Nessuna di queste teste è vicina alle migliori.
4. **Possibili sovrapposizioni con i dati di pre-addestramento** ⚠️: per PanDerm non dichiarate; per Derm Foundation un dataset australiano. Nessun vantaggio sospetto sul centro australiano (rosendahl).
5. **Il centro vidir_molemax** ha solo 3 lesioni maligne in validazione: le sue metriche di malignità non si interpretano.
6. **Tempi misurati su un solo computer**, molto veloce.

## Cosa passa a P5 e a M3
- **P5 (test esterni):** preparare i dataset esterni e salvare i loro vettori con PanDerm e DINOv2; cercare i duplicati tra dataset.
- **M3.1:** fine-tuning (ultimi blocchi o LoRA) contro PanDerm congelato con la testa ad attenzione; percorso con licenza libera su DINOv2.
- **M3.3:** calibrazione e "non so" partendo dal riferimento (PanDerm + logistica con logit adjustment).
- **Ricerca di casi simili:** provare la vicinanza "per diagnosi" di Derm Foundation.
