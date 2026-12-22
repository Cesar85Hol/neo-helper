# 19 — Milestone 2, pacchetto 4c: Derm Foundation e TabPFN-2.5

> Riassunto del pacchetto P4c, chiuso il 22 dicembre 2026. Tutti i numeri sono sulla **validazione** di HAM10000 (1.509 immagini). Il test non è mai stato letto.
> Codice: `ml/tf/` (nuovo ambiente TensorFlow e script dei vettori di Derm Foundation), `ml/neo/backbones.py` (backbone "esterni"), `ml/neo/probes.py` (testa `tabpfn`), `ml/neo/data/sources.py` e `download.py` (catalogo e token di Hugging Face). Tabelle: `ml/results/heads_ham10000_*.csv`, le stesse di P4d.

## In una frase
Abbiamo aggiunto un quinto backbone, **Derm Foundation** di Google, e una testa nuova, **TabPFN-2.5**. Nessuno dei due batte quello che avevamo già. Derm Foundation resta 3–5 punti sotto PanDerm con le teste lineari, ma è **migliore di PanDerm con le teste "a distanza"** (k-NN, prototipi). TabPFN rende come una regressione logistica.

## Perché questi due
- **Derm Foundation** (Google, Health AI Developer Foundations) è l'unico altro modello di base pubblico per la dermatologia, oltre a PanDerm. È una rete convoluzionale grande (BiT-M ResNet101x3), addestrata prima su coppie immagine-testo dal web e poi, **con supervisione**, su foto cliniche di teledermatologia (Stati Uniti, Colombia), un dataset australiano di tumori cutanei e immagini pubbliche. PanDerm invece ha imparato **senza etichette**, da 2,1 milioni di immagini in 4 modalità. È quindi un confronto tra due modi diversi di imparare la pelle.
- **TabPFN-2.5** (Prior Labs, 2025) è un "modello di base per tabelle". Non si addestra sui nostri dati: riceve tutte le righe di addestramento come contesto e predice le nuove in un solo passaggio. Nei confronti su dati tabellari batte spesso il boosting ben regolato. La domanda era: una testa pre-addestrata così moderna fa meglio di una logistica?

## Come li abbiamo fatti girare

### Derm Foundation: un ambiente a parte
- Il modello è in **TensorFlow**, non in PyTorch come tutto il resto. Per non mescolare le due librerie c'è un **secondo ambiente**, `~/.venvs/neo-helper-tf` (TensorFlow 2.22, 1,4 GB), definito in `ml/tf/pyproject.toml`.
- Lo script `ml/tf/embed_derm_foundation.py` calcola i vettori e li salva in `embeddings/` **nello stesso formato** degli altri backbone. Così `neo-heads` li legge senza sapere da dove vengono. Nel codice `neo` Derm Foundation è un "backbone esterno": se i vettori mancano, il programma spiega quale comando lanciare.
- **Ingresso a 448 pixel**, non 224: è un'eccezione alla nostra regola, perché il modello è stato addestrato così. Studiando il grafo del modello abbiamo visto che **ridimensiona da solo a 448 × 448, deformando** le immagini non quadrate. Per restare fedeli al nostro protocollo lo script prima **ritaglia il quadrato centrale** (lato = lato corto), come per gli altri backbone, poi lo manda come PNG senza perdite.
- Ogni immagine diventa un vettore di **6.144 numeri** (PanDerm: 1.024).
- Sul Mac TensorFlow usa solo il processore: **8 ore e 41 minuti** per 10.015 immagini.

### TabPFN: una testa come le altre
- La testa `tabpfn` usa il file scaricato e verificato dal catalogo: non scarica nulla mentre gira.
- Ha solo due impostazioni da scegliere (bilanciare o no le probabilità sulle frequenze delle classi). La validazione incrociata ha scelto **sì** per entrambi i backbone.
- Legge al massimo **2.000 numeri per riga**. Va bene per PanDerm e DINOv2 (1.024), **non** per Derm Foundation (6.144) né ResNet-50 (2.048).
- Gira sulla GPU del Mac: circa 10 minuti per fold, 1 ora e 45 minuti per backbone.

### Le regole sono le stesse di P4d
Impostazioni scelte con 5 fold per lesione dentro l'addestramento, sulla log-loss bilanciata; al massimo 24 combinazioni; confronti appaiati sulle stesse immagini con 1.000 rimescolamenti per lesione.

## Risultati — Derm Foundation

| Testa | Derm Foundation | PanDerm | DINOv2 |
|---|---|---|---|
| logistic | 0,727 | 0,782 | 0,682 |
| logistic_la | **0,755** [0,702; 0,803] | 0,785 | 0,713 |
| mlp | 0,748 | **0,790** | 0,706 |
| svm_rbf | 0,620 | 0,691 | 0,631 |
| knn | 0,701 | 0,667 | 0,585 |
| boosting | 0,696 | 0,731 | 0,569 |
| prototypes | 0,641 | 0,564 | 0,485 |

*Accuratezza bilanciata, validazione, solo token di classe (livello 1).*

**Confronti appaiati PanDerm − Derm Foundation, stessa testa:**

| Testa | Accuratezza bilanciata | AUC maligno |
|---|---|---|
| logistic | +0,055 [+0,006; +0,100], PanDerm avanti nel 99% | +0,022 (99%) |
| logistic_la | +0,030 [−0,013; +0,075], 90% | +0,019 (98%) |
| mlp | +0,042 [+0,005; +0,079], 99% | +0,027 (100%) |
| knn | **−0,034** [−0,085; +0,013]: Derm Foundation avanti nel 92% | pari |
| prototypes | **−0,076** [−0,134; −0,024]: Derm Foundation avanti nel 99,7% | −0,034 |

Cosa leggiamo:
- **Con le teste che imparano un confine, PanDerm resta il migliore.** La differenza è di 3–5 punti di accuratezza bilanciata e circa 2 punti di AUC. Non è sorprendente: HAM10000 è dermoscopia, e Derm Foundation ha visto soprattutto foto cliniche.
- **Derm Foundation batte DINOv2** con quasi tutte le teste: un modello "della pelle" aiuta anche se ha visto un'altra modalità.
- **Con le teste "a distanza" vince Derm Foundation.** In k-NN e prototipi le immagini si confrontano solo per vicinanza, senza imparare un confine. Nello spazio di Derm Foundation le lesioni della stessa diagnosi sono più vicine tra loro. È coerente con il suo addestramento **supervisionato su diagnosi**. Per PanDerm, che ha imparato senza etichette, la vicinanza riflette di più l'aspetto generale dell'immagine. È un punto da ricordare se un giorno vorremo **cercare casi simili** in un archivio.
- **La SVM** ha l'AUC di malignità più alta (0,919) ma un'accuratezza bilanciata bassa (0,620), come già su PanDerm. Il suo valore migliore è **al bordo della griglia** (C = 100, gamma più piccola): il numero è probabilmente sottostimato.
- Anche **boosting** (profondità e iterazioni) e **MLP** (passo di apprendimento) hanno il valore migliore al bordo della griglia.

### ⚠️ Il dataset australiano: c'è sovrapposizione?
Derm Foundation è stato addestrato anche su "un dataset di tumori cutanei dall'Australia". Una parte di HAM10000 viene dall'ambulatorio di Cliff Rosendahl, in Australia. Se le stesse immagini fossero state nell'addestramento di Derm Foundation, i suoi numeri sarebbero **gonfiati** su quel centro. Non lo vediamo: sul centro Rosendahl (329 immagini) Derm Foundation ha il risultato **peggiore** dei tre backbone.

| Centro Rosendahl, logistic_la | Accuratezza bilanciata | AUC maligno |
|---|---|---|
| PanDerm | 0,724 | 0,862 |
| DINOv2 | 0,610 | 0,815 |
| Derm Foundation | 0,552 | 0,814 |

Non è una prova che le immagini non ci fossero, ma un vantaggio da memoria non si vede.

## Risultati — TabPFN-2.5

| Backbone | TabPFN | logistic | logistic_la | AUC maligno TabPFN |
|---|---|---|---|---|
| PanDerm | 0,790 [0,738; 0,833] | 0,782 | 0,785 | 0,928 |
| DINOv2 | 0,688 [0,632; 0,740] | 0,682 | 0,713 | 0,893 |

- **Contro la logistica: pari.** PanDerm +0,007 (TabPFN avanti nel 63% dei rimescolamenti), DINOv2 +0,006.
- **AUC di malignità un po' peggiore**, in modo chiaro su DINOv2: −0,018 [−0,032; −0,005].
- **Probabilità meno oneste**: log-loss bilanciata in validazione incrociata 0,714 su PanDerm, contro 0,598 di logistic_la.
- **Lettura:** TabPFN è nato per tabelle cliniche, con poche colonne ognuna con un significato. Qui riceve 1.024 numeri astratti, al limite di quello per cui è stato costruito. Fa bene quanto una logistica ben regolata **senza addestrare nulla**, ma non aggiunge informazione. Resta interessante per il futuro, quando affiancheremo all'immagine dati clinici (età, sede, anamnesi).

## Il quadro di P4 dopo P4c

| Livello | Migliore su PanDerm | Accuratezza bilanciata |
|---|---|---|
| 1 — token di classe | mlp / tabpfn / logistic_la | 0,785–0,790 |
| 2 — classe + media dei tasselli | logistic_la | 0,797 |
| 3 — tutti i tasselli | attentive_reg | **0,828** |
| Altro backbone: Derm Foundation | logistic_la | 0,755 |

La conclusione di P4d non cambia: **il backbone conta più della testa** finché si legge un solo vettore, e il guadagno vero arriva leggendo **tutti i tasselli** di PanDerm.

## Licenze
- **Derm Foundation**: termini Health AI Developer Foundations. Ricerca consentita; niente decisioni sanitarie automatiche; i pesi non si ridistribuiscono. I vettori calcolati sono "output" e si possono usare e pubblicare.
- **TabPFN-2.5**: licenza v1.1, **solo ricerca non commerciale**, anche per i risultati prodotti con il modello.
- Pesi, vettori e predizioni restano fuori da git, in `~/neo-helper-data`.

## Punti aperti
1. Griglie da allargare dove il migliore è al bordo: SVM (C, gamma), boosting (profondità, iterazioni), MLP su Derm Foundation (passo).
2. Derm Foundation con le **teste ad attenzione** non è possibile: dà un solo vettore, non dei tasselli.
3. TabPFN su Derm Foundation richiederebbe di ridurre i 6.144 numeri a meno di 2.000 (per esempio con PCA): non lo abbiamo fatto.
4. Il risultato di `attentive_reg` (0,828) va ancora confermato su dati mai toccati.
5. La vicinanza "per diagnosi" di Derm Foundation va verificata in un compito di ricerca di casi simili.
