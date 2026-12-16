# 18 — Milestone 2, pacchetto 4d: oltre la testa lineare (risultati)

> Riassunto del pacchetto P4d, chiuso il 16 dicembre 2026. Il piano è in [17_piano_P4d_teste.md](17_piano_P4d_teste.md). Tutti i numeri sono sulla **validazione** di HAM10000 (1.509 immagini). Il test non è mai stato letto.
> Codice: `ml/neo/probes.py` (le teste), `ml/neo/head_study.py` (il comando `neo-heads`), più piccole aggiunte a `backbones.py`, `metrics.py` e `data/cli.py`. Tabelle: `ml/results/heads_ham10000_*.csv`.

## In una frase
Sopra gli stessi backbone congelati abbiamo provato **nove teste** in tre livelli. Per PanDerm la testa conta poco finché legge solo il token di classe. Una **testa ad attenzione regolarizzata**, che legge tutti i tasselli, porta l'accuratezza bilanciata da 0,785 a **0,828**: è il miglior risultato finora, ma va confermato su dati mai toccati.

## Le regole, uguali per tutte le teste
1. **Stessi dati** di P4a e P4b: 7.005 immagini di addestramento e 1.509 di validazione, divise per lesione.
2. **Impostazioni scelte solo dentro l'addestramento**, con 5 fold per lesione. La misura da minimizzare è la **log-loss bilanciata**: la log-loss di ogni classe, poi la media con peso uguale per tutte. Premia sia la risposta giusta sia le probabilità oneste.
3. **Stesso budget** per tutte: al massimo 24 combinazioni di impostazioni.
4. **Confronto appaiato:** due teste si confrontano sulle stesse immagini. Le lesioni si rimescolano insieme 1.000 volte (bootstrap appaiato per lesione). Per ogni differenza riportiamo l'intervallo al 95% e la **quota di rimescolamenti in cui la prima testa è avanti**.
5. **Si riportano tutte le teste**, non solo la migliore.

## Le teste

| Testa | Cosa fa | Pesi imparati (PanDerm) |
|---|---|---|
| `logistic` | Regressione logistica, classi pesate (la testa di P4a e P4b) | 7.175 |
| `logistic_la` | Regressione logistica + *logit adjustment*: corregge lo squilibrio spostando i punteggi, invece di pesare le classi | 7.175 |
| `mlp` | Piccola rete con uno strato nascosto, dropout forte, 3 semi mediati | 4,2 milioni |
| `knn` | I casi più simili votano (coseno, voti pesati) | nessuno |
| `prototypes` | Un "caso medio" per classe | 7.168 |
| `svm_rbf` | Confine curvo tra le classi | circa 20.000 |
| `boosting` | Molti piccoli alberi in fila | circa 2.400 |
| `attentive` | Testa ad attenzione su tutti i tasselli (Efficient Probing, Psomas 2026) | 1,1 milioni |
| `attentive_reg` | La stessa, regolarizzata: più dropout, durata dell'addestramento scelta, 3 semi mediati | 1,1 milioni |

## Livello 1 — Teste diverse sul token di classe

| Backbone | logistic | logistic_la | mlp | svm_rbf | knn | boosting | prototypes |
|---|---|---|---|---|---|---|---|
| PanDerm | 0,782 | 0,785 | **0,790** | 0,691 | 0,667 | 0,731 | 0,564 |
| DINOv2 | 0,682 | **0,713** | 0,706 | 0,631 | 0,585 | 0,569 | 0,485 |
| ViT-B/16 | 0,671 | **0,692** | 0,677 | 0,614 | 0,597 | 0,520 | 0,468 |
| ResNet-50 | 0,616 | 0,622 | **0,632** | 0,551 | 0,495 | 0,556 | 0,368 |

*Accuratezza bilanciata, validazione.*

- **Logistica, logit adjustment e MLP sono alla pari.** MLP contro logistica su PanDerm: +0,008 [−0,018; +0,040]. Una rete con 4 milioni di pesi non batte una regressione con 7.000.
- **Il logit adjustment aiuta i backbone generalisti** (DINOv2 +0,03, ViT-B +0,02) e ha **le probabilità più oneste** di tutte: la log-loss bilanciata in validazione incrociata più bassa per ogni backbone.
- **La SVM ha la migliore AUC di malignità** su PanDerm, 0,938 (+0,011 [+0,001; +0,022] sulla logistica), ma un'accuratezza bilanciata più bassa.
- **kNN, prototipi e boosting sono nettamente sotto.**
- **PanDerm batte DINOv2 con tutte e sette le teste.**

## Livello 2 — Token di classe + media dei tasselli

| Testa | PanDerm | DINOv2 | ViT-B |
|---|---|---|---|
| logistic | 0,782 → 0,790 | 0,682 → **0,721** | 0,671 → 0,662 |
| logistic_la | 0,785 → **0,797** | 0,713 → 0,722 | 0,692 → 0,704 |
| mlp | 0,790 → 0,788 | 0,706 → **0,729** | 0,677 → 0,691 |
| svm_rbf | 0,691 → 0,707 | 0,631 → 0,656 | 0,614 → 0,634 |

*Accuratezza bilanciata, prima solo token di classe → poi token di classe + media.*

- **DINOv2 guadagna:** con la logistica +0,040 [−0,001; +0,092], avanti nel 97% dei rimescolamenti. È il modo in cui gli autori di DINOv2 leggono il loro modello.
- **PanDerm non guadagna:** differenze tra −0,002 e +0,016, intervalli a cavallo dello zero. La media pesa allo stesso modo pelle sana, bordi e lesione: non basta.

## Livello 3 — La testa ad attenzione su tutti i tasselli

### Come funziona
Ogni immagine, per PanDerm, è fatta di 197 vettori: il token di classe e 196 tasselli di 16 × 16 pixel. Per DINOv2 sono 257.
- La testa impara alcune **"domande"** (16, per esempio). Ogni domanda dà un peso a ogni tassello: in pratica decide **dove guardare**.
- La media pesata dei tasselli passa per una piccola proiezione, poi per un classificatore lineare.
- Non ci sono altre proiezioni: per questo il metodo si chiama *Efficient Probing*.
- Tutti i tasselli, circa 4 GB in mezza precisione, stanno nella memoria della GPU del Mac. Un'epoca su 7.000 immagini dura 1,5 secondi.

### Primo giro
La griglia: 4, 16 o 64 domande × 3 tassi di apprendimento × 10 o 30 epoche.

| | PanDerm | DINOv2 |
|---|---|---|
| Accuratezza bilanciata | 0,795 | **0,766** |
| AUC di malignità | **0,939** | 0,919 |

- **DINOv2 fa un salto:** +0,085 [+0,030; +0,142] sulla logistica (99,8%), +0,045 su token di classe + media (99,7%).
- **PanDerm cambia poco** in accuratezza bilanciata. Guadagna invece un **+0,010/+0,014 di AUC di malignità**, avanti nel 96–99,9%.
- **Lezione:** conta soprattutto *quanto* si allena (tasso di apprendimento × epoche), non il numero di domande. Allenando di più, la log-loss sale da 0,63 a 1,2: con 1,1 milioni di pesi su 7.000 immagini la testa va in **sovradattamento**.

### Secondo giro (`attentive_reg`)
Le modifiche, scelte guardando le tabelle di validazione incrociata del primo giro:
- 16 domande fisse;
- vettore d'uscita pieno (1.024) o ridotto a 128;
- dropout 0,3 o 0,6;
- 15, 30 o 60 epoche al tasso migliore;
- nel modello finale, 3 semi mediati.

| | PanDerm | DINOv2 |
|---|---|---|
| Accuratezza bilanciata | **0,828** [0,789; 0,865] | 0,748 |
| AUC di malignità | 0,934 | 0,920 |
| Impostazioni scelte | vettore pieno, dropout 0,6, 30 epoche | vettore da 128, dropout 0,3, 60 epoche |

**PanDerm, confronti appaiati sull'accuratezza bilanciata:**

| Contro | Differenza | Avanti nel |
|---|---|---|
| logistic_la, token di classe | +0,043 [+0,007; +0,078] | 98,9% |
| mlp, token di classe | +0,038 [+0,005; +0,068] | 98,6% |
| logistic, token di classe | +0,046 [+0,003; +0,089] | 98,1% |
| teste su token di classe + media | da +0,031 a +0,040, intervalli che toccano lo zero | 96–97% |
| primo giro | +0,033 [+0,005; +0,066] | 99,1% |

- Sull'AUC di malignità il secondo giro perde un po' rispetto al primo: −0,005 [−0,009; −0,001].
- **PanDerm contro DINOv2**, entrambi con `attentive_reg`: accuratezza bilanciata +0,080 [+0,028; +0,136] (99,6%), AUC di malignità +0,014.

## Cosa abbiamo imparato
1. **Per PanDerm il token di classe porta quasi tutto**, finché la testa lo legge da solo: cambiare testa sul vettore non serve. Questo smentisce in parte l'attesa del piano, che seguiva Psomas: i modelli pre-addestrati a ricostruire parti nascoste dovevano guadagnare molto dai tasselli. PanDerm guadagna **solo con una testa ad attenzione ben regolarizzata**, e circa 4 punti, non 10–17.
2. **DINOv2 era sottovalutato dalla sola regressione logistica.** Letto bene (testa ad attenzione), sale da 0,68 a 0,77 e si avvicina a PanDerm. Per RQ1 il vantaggio "di dominio" di PanDerm è reale, ma più piccolo di quanto mostrasse P4b, e dipende dalla testa.
3. **Le probabilità più oneste restano quelle della logistica con logit adjustment** (log-loss bilanciata 0,578 su token di classe + media, contro 0,638 della testa ad attenzione). Prima di usare la testa ad attenzione per il "non so" di M3 servirà una calibrazione.
4. **Costo:** la logistica si addestra in 2 secondi, la testa ad attenzione regolarizzata in 2 minuti (DINOv2: 8). In previsione sono millisecondi contro mezzo secondo per 1.509 immagini. Per un centro con poche risorse la logistica resta la scelta pratica.
5. **Una mappa in più:** la testa ad attenzione dice su ogni immagine quali tasselli ha guardato. È materiale pronto per le spiegazioni di M3.4.

## Limiti, detti chiaramente
- **Il rischio di "aver guardato troppe volte" ⚠️.** Il secondo giro è stato progettato dopo aver visto anche i risultati di validazione del primo. La scelta delle impostazioni è avvenuta solo dentro l'addestramento, ma la decisione di *fare* un secondo giro no. Il guadagno di +0,04 di PanDerm è quindi un'**ipotesi forte, non una conferma**: va verificato sul test finale o su un dataset esterno.
- **Impostazioni al bordo della griglia:**
  - la SVM sceglie sempre il gamma più piccolo provato;
  - il boosting sceglie gli alberi più piccoli;
  - DINOv2 con `attentive_reg` sceglie 60 epoche, il massimo provato.

  Non abbiamo allargato oltre. Un gamma più piccolo rende la SVM quasi lineare, e il boosting resta molto sotto le altre teste.
- **Il sottogruppo "solo istologia"** ha pochi casi per alcune classi. I confronti appaiati lì sono instabili: non li usiamo per conclusioni.
- **Niente ritagli casuali** per la testa ad attenzione: i tasselli sono calcolati una volta sola, sull'immagine centrale. L'articolo usa ritagli diversi a ogni epoca, e il guadagno potrebbe essere un po' maggiore.
- **Gli "ultimi 4 blocchi"** del livello 2 e **TabPFN-2.5** non sono stati provati. Per TabPFN serve prima leggere la licenza e avere il permesso per il download.
- La GPU del Mac non garantisce risultati identici al bit tra due esecuzioni: le differenze attese sono minime.

## Cosa portiamo avanti
- **Per le misure di riferimento di M2:** PanDerm con `logistic_la` sul token di classe, semplice, onesta nelle probabilità e veloce. Accanto, PanDerm con `attentive_reg` come **candidata** da confermare.
- **Per M3:** la testa ad attenzione con calibrazione, e le sue mappe per le spiegazioni.
- **P4c (Derm Foundation)** troverà già pronte tutte le teste, comandi compresi.

## Guida al codice, nell'ordine della pull request
1. **`ml/neo/probes.py`** — il catalogo delle teste.
   - Ogni testa è un classificatore con `fit` e `predict_proba`, così lo stesso codice le sceglie e le misura tutte.
   - `tune` sceglie le impostazioni con 5 fold per lesione sulla log-loss bilanciata, stampando l'avanzamento dopo ogni fold, poi riaddestra sul tutto.
   - `TokenSet` tiene i tasselli una volta sola sulla GPU e li seleziona senza copiarli.
   - `AttentiveProbe` è la testa ad attenzione.
2. **`ml/neo/head_study.py`** — il comando `neo-heads`.
   - Per ogni backbone e testa: sceglie, addestra, misura con i sottogruppi, salva le probabilità di validazione nella cartella dati.
   - Poi fa tutti i confronti appaiati che contano.
   - Con `--features cls`, `clsmean` o `tokens` si sceglie il livello.
3. **`ml/neo/metrics.py`** — `paired_difference`, il bootstrap appaiato.
4. **`ml/neo/backbones.py` e `ml/neo/data/cli.py`** — `neo-data tokens`: token di classe + media, e su richiesta tutti i tasselli in mezza precisione. In più la riga di avanzamento con la percentuale.
5. **Test:** `ml/tests/test_probes.py`, 26 test, e 3 test nuovi in `test_backbones.py`.

## Comandi per rifare tutto
Da qualsiasi cartella:

```bash
UV_PROJECT_ENVIRONMENT="$HOME/.venvs/neo-helper-ml" uv run --project "$HOME/Documents/FAMIGLIA/2026/MyProjects/Neo helper/ml" neo-heads ham10000
```

```bash
UV_PROJECT_ENVIRONMENT="$HOME/.venvs/neo-helper-ml" uv run --project "$HOME/Documents/FAMIGLIA/2026/MyProjects/Neo helper/ml" neo-data tokens ham10000 --backbones panderm_large,dinov2_vitl14 --keep-tokens
```

```bash
UV_PROJECT_ENVIRONMENT="$HOME/.venvs/neo-helper-ml" uv run --project "$HOME/Documents/FAMIGLIA/2026/MyProjects/Neo helper/ml" neo-heads ham10000 --features tokens --backbones panderm_large,dinov2_vitl14
```

I tempi sul Mac: il livello 1 richiede alcune ore per tutte le teste e tutti i backbone (la SVM e la MLP sono le più lente), il livello 2 circa 2 ore e mezza, il livello 3 da 1,5 a 2 ore per giro.

## Parole nuove
- **Log-loss bilanciata:** quanto il modello è "sorpreso" dalla risposta giusta, media con peso uguale per ogni classe. Più bassa è meglio.
- **Sovradattamento (*overfitting*):** il modello impara a memoria le immagini di addestramento invece delle regole generali.
- **Dropout:** durante l'addestramento si spengono a caso alcuni numeri, così il modello non si appoggia troppo su pochi.
- **Semi mediati:** si addestra lo stesso modello più volte, partendo da punti diversi, e si fa la media delle probabilità.
- **Efficient Probing:** una testa ad attenzione leggera, con "domande" imparate direttamente nello spazio dei tasselli.
