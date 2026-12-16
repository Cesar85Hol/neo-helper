# 17 — Milestone 2, pacchetto 4d: oltre la testa lineare (piano)

> Piano del pacchetto P4d, scritto il 14 dicembre 2026 dopo la domanda di Cesar: "c'è un'indagine su teste più complesse e adatte?". Prima di questo pacchetto la risposta era: solo in M3.1, con il fine-tuning. Mancava il gradino intermedio, cioè teste più ricche sopra i backbone **ancora congelati**. Questo documento dice cosa sappiamo oggi dalla letteratura, cosa proveremo, con quali regole, e cosa resta da decidere.
> Le schede di lettura sono in `docs/papers/`: [Psomas 2026](papers/2026_psomas_efficient-probing.md) e [Yuceyalcin 2026](papers/2026_yuceyalcin_derm-fm-benchmark.md).

## In una frase
Proveremo, sugli stessi dati e con le stesse regole di P4a e P4b, una serie di teste più ricche della regressione logistica: alcune lavorano sul vettore già salvato, altre leggono anche i tasselli dell'immagine. Lo scopo è sapere quanto del risultato dipende dal backbone e quanto dal modo di leggerlo, prima di passare al fine-tuning.

## Perché è importante, non solo "per avere un numero più alto"
1. **Il confronto tra backbone potrebbe essere sbilanciato.** PanDerm è stato pre-addestrato a indovinare i pezzi nascosti delle immagini (*masked image modelling*). Per questi modelli l'informazione è sparsa nei tasselli, e una testa lineare sul solo token di classe li **sottovaluta**. DINOv2 invece concentra quasi tutto nel token di classe. Su ImageNet una testa che legge i tasselli fa guadagnare ai modelli MIM da 2 a 17 punti, a DINOv2 meno di uno (Psomas 2026). Quindi la domanda di RQ1, "quanto rende PanDerm rispetto a DINOv2?", ha una risposta giusta solo se ogni backbone viene letto bene.
2. **Le lesioni piccole.** Un lavoro sulle radiografie del torace (arXiv 2606.11606) mostra che il token di classe può "perdere" i segnali piccoli, che invece restano nei tasselli. In dermoscopia i dettagli fini, come la rete pigmentaria o i punti, contano.
3. **Prima del fine-tuning.** M3.1 confronterà il backbone congelato con quello riaddestrato. Per sapere quanto vale davvero il fine-tuning, il congelato deve essere letto al meglio.
4. **Per la tesi.** Un benchmark recente sulla dermatologia (Yuceyalcin 2026) raccomanda di provare "una serie di teste" per separare la qualità del backbone dai limiti della testa. Ma riporta solo la testa migliore e non dice come l'ha scelta: possiamo farlo meglio.

## Cosa dice la letteratura oggi, in breve

| Tipo di testa | Cosa sappiamo | Fonte |
|---|---|---|
| Lineare sul token di classe | Il riferimento standard (*linear probe*). Sottovaluta i modelli MIM | Psomas 2026 |
| MLP (piccola rete a 1–2 strati) | Quasi sempre la migliore su 10 foundation model in dermoscopia, seguita da XGBoost | Yuceyalcin 2026 ⚠️ (numeri per testa non letti) |
| kNN | Sotto la lineare per i modelli MIM e con vettori grandi; in un piccolo studio sulle unghie con PanDerm invece molto sopra (0,71 contro 0,43) | Psomas 2026; Yuceyalcin 2026; poster AI in Dermatology Summit 2026 ⚠️ |
| SVM, random forest, XGBoost | Alberi e SVM di solito sotto MLP su vettori densi | Yuceyalcin 2026 ⚠️ |
| Token di classe + media dei tasselli | È il modo di leggere DINOv2 nel suo articolo, anche con gli ultimi 4 blocchi | Oquab 2023, DINOv2 ⚠️ da ricontrollare |
| Testa ad attenzione sui tasselli (*attentive probing*, EP) | Grande guadagno per i modelli MIM (PanDerm), piccolo per DINOv2; pochi pesi in più | Psomas 2026 (ICLR 2026) |
| TabPFN-2.5 (un "foundation model per tabelle") | Classifica senza addestramento, fino a 50.000 righe, 2.000 colonne e **10 classi** (a noi ne servono 7) | Prior Labs, arXiv 2511.08667 ⚠️ licenza da verificare |
| Correzione dello squilibrio tra classi | Oltre ai pesi per classe: *logit adjustment* | Menon 2021, ICLR ⚠️ |

## Cosa proveremo
Il lavoro è diviso in tre livelli, dal più economico al più costoso.

### Livello 1 — Teste diverse sul vettore già salvato
Nessun calcolo nuovo dei backbone: i vettori dei quattro backbone sono già su disco.

| Testa | Cosa cambia rispetto alla lineare | Iperparametri da scegliere |
|---|---|---|
| Regressione logistica | Il riferimento di P4a e P4b, invariato | C |
| Regressione logistica + logit adjustment | Corregge lo squilibrio spostando le soglie invece di pesare le classi | C, forza della correzione |
| **MLP** | Una piccola rete con uno strato nascosto: può imparare combinazioni non lineari | Larghezza, dropout, regolarizzazione, epoche |
| **kNN** | Guarda i casi più simili; distanza coseno, voti pesati | k, temperatura |
| Prototipi (media per classe) | Il kNN più semplice: un "caso medio" per classe | Nessuno |
| SVM con kernel RBF | Un confine curvo tra le classi | C, gamma |
| Gradient boosting (alberi) | Molti piccoli alberi in fila | Profondità, numero di alberi |
| TabPFN-2.5 (facoltativo) | Nessun addestramento: un modello già addestrato su milioni di tabelle sintetiche | Nessuno; serve scaricarlo (vedi decisioni) |

### Livello 2 — Un vettore più ricco dallo stesso backbone
Si ricalcola ogni backbone una volta, salvando di più del solo token di classe:
- **token di classe + media dei tasselli** (2 × 1.024 numeri);
- facoltativo: la stessa cosa dagli **ultimi 4 blocchi**, non solo dall'ultimo.

Poi si rimettono sopra le teste migliori del livello 1.

### Livello 3 — Una testa che legge tutti i tasselli
Una **testa ad attenzione** in stile EP (Psomas 2026): poche "domande" imparate che scelgono quali tasselli guardare, poi una testa lineare. Per PanDerm e DINOv2.
- Serve salvare tutti i tasselli di ogni immagine: 197 vettori per PanDerm, 257 per DINOv2. In mezza precisione sono circa **4 GB per PanDerm e 5 GB per DINOv2** (vedi decisioni).
- Si addestra con PyTorch sulla GPU del Mac. Senza i ritagli casuali usati nell'articolo, perché i tasselli sono salvati una volta sola: il guadagno potrebbe essere un po' minore.
- Un bonus per M3.4: l'attenzione della testa mostra **quali tasselli ha guardato**. È una mappa di dove il modello ha guardato, da confrontare con la lesione.

## Le regole, uguali per tutte le teste
1. **Stessi dati e stessa divisione** di P4a e P4b: addestramento e validazione, il test non si tocca.
2. **Iperparametri scelti solo dentro l'addestramento**, con 5 fold per lesione, ottimizzando la stessa misura (log-loss bilanciata o accuratezza bilanciata, da fissare prima). Stesso "budget" di tentativi per ogni testa, così nessuna è favorita.
3. **La scelta della testa migliore si fa sulla validazione**, e lo si dice. Si riportano **tutte** le teste, non solo la migliore.
4. **Confronto appaiato:** le differenze tra due teste si misurano sulle stesse immagini rimescolate insieme (bootstrap appaiato per lesione), con il loro intervallo. È il punto aperto di P4b.
5. **Stesse misure** di prima: accuratezza bilanciata, AUC maligno/benigno, specificità a 90 e 95% di sensibilità, sottogruppi (centri, bordo nero, sola istologia).
6. **Seme fisso** e, per le teste con risultato variabile (MLP, testa ad attenzione), più semi con la media.
7. **Costo:** tempo di addestramento e di previsione per ogni testa, e numero di pesi addestrati. Serve a RQ6 (centri con poche risorse).

## Le domande a cui risponderemo
1. Una testa non lineare batte la regressione logistica? Di quanto, e per quale backbone?
2. PanDerm, letto con una testa ad attenzione sui tasselli, guadagna più di DINOv2, come prevede la letteratura sui modelli MIM?
3. Il divario tra il risultato complessivo e quello sulle sole diagnosi istologiche si riduce con teste più ricche, o resta (cioè dipende dai dati, non dalla testa)?
4. Quanto costa ogni testa, in tempo e pesi?
5. Quale testa portiamo avanti in M3 (calibrazione, "non so", spiegazioni)?

## Ordine di lavoro
1. **P4d-1:** livello 1 sui quattro backbone, più il bootstrap appaiato. Nessun download, nessun calcolo pesante.
2. **P4d-2:** livello 2 (ricalcolo dei vettori con la media dei tasselli).
3. **P4d-3:** livello 3, la testa ad attenzione per PanDerm e DINOv2.
4. **Chiusura:** riassunto, dashboard, schede del codice, Word nuovo, pull request.

Poi P4c, Derm Foundation, troverà già pronte tutte le teste. Il fine-tuning resta in M3.1.

## Cosa resta da decidere
1. **Spazio su disco per i tasselli** (livello 3): circa 9 GB in tutto in `~/neo-helper-data`, per PanDerm e DINOv2.
2. **TabPFN-2.5:** è un download di qualche centinaio di MB da Hugging Face, con una licenza propria da leggere prima ⚠️. Proposta: lo proviamo solo se la licenza permette l'uso di ricerca, e solo con il tuo permesso per il download.
3. **Misura per scegliere gli iperparametri:** proposta la log-loss bilanciata, più stabile dell'accuratezza bilanciata con pochi casi per classe.

## Parole nuove
- **Attentive probing:** una testa che impara a quali tasselli dare attenzione, invece di usare solo il token di classe.
- **Masked image modelling (MIM):** pre-addestramento in cui il modello indovina le parti nascoste di un'immagine.
- **MLP:** *multi-layer perceptron*, una piccola rete con uno o due strati nascosti.
- **kNN:** *k nearest neighbours*, classificare guardando i k casi più simili.
- **Logit adjustment:** correggere lo squilibrio tra classi spostando i punteggi del modello di una quantità che dipende da quanto è frequente ogni classe.
- **Bootstrap appaiato:** rimescolare le stesse lesioni per due modelli insieme, per misurare la differenza tra loro.
