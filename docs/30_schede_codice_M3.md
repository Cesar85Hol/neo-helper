# 30 — Schede del codice della Milestone 3

> Una scheda in parole semplici per ogni file di codice nato nella Milestone 3. Le schede dei file precedenti sono in [14_schede_codice_M2.md](14_schede_codice_M2.md). Aggiornate al pacchetto P2, 2 gennaio 2027.

## Il quadro d'insieme
Il pacchetto P1 segue quattro passi:
1. `isic2018_test.py` prepara un secondo gruppo di immagini, per confermare la scelta.
2. `crop.py` prova se ritagliare la foto sulla lesione aiuta.
3. `finetune.py` sa riaddestrare il backbone e sceglie le impostazioni.
4. `final_models.py` addestra i modelli finali, li confronta e applica la regola.

Il pacchetto P2 aggiunge un file solo, `calibration.py`: non addestra nulla e decide come usare il modello scelto.

Nessuno di questi file legge il test di HAM10000 per valutare un modello.

## Pacchetto P1

### `neo/data/isic2018_test.py` — il test ufficiale ISIC 2018
- **A cosa serve:** porta nel registro comune le 1.511 immagini del test della gara ISIC 2018.
- **Come funziona:** le classi sono le stesse sette di HAM10000, quindi riusa quel convertitore e cambia solo origine e percorsi.
- **La particolarità:** il file delle etichette elenca un'immagine che nell'archivio non c'è. È l'unica esclusione ammessa; un'altra mancanza ferma tutto.
- **Test:** quattro. Registro valido, etichetta senza immagine esclusa, classe sconosciuta rifiutata, comando che conosce il registro.
- **Come provarlo:** `neo-data registry isic2018_test`.

### `neo/crop.py` — il comando `neo-crop`
- **A cosa serve:** confronta l'immagine intera con il ritaglio attorno alla lesione.
- **Come funziona:** `lesion_box` legge la maschera della lesione e disegna un quadrato con il 20% di pelle attorno. Poi si calcolano i vettori dei ritagli e si addestra la stessa testa del riferimento.
- **Cosa abbiamo scoperto:** un piccolo vantaggio, non abbastanza sicuro. Si riprova in P6.
- **Test:** quattro. Il quadrato contiene la lesione, resta dentro l'immagine, una maschera vuota dà il quadrato centrale, una maschera mancante ferma tutto.

### `neo/finetune.py` — il comando `neo-finetune`
- **A cosa serve:** riaddestra una parte del backbone, con due ricette: gli ultimi 4 blocchi oppure LoRA.
- **I pezzi principali:**
  - `LoRALinear` è LoRA in poche righe. Tiene ferma la matrice originale, `base`, e le somma la correzione di due matrici sottili, `down` e `up`. `up` parte da zero, quindi all'inizio non cambia nulla;
  - `apply_recipe` blocca tutti i pesi e poi libera, o aggiunge, solo quelli della ricetta;
  - `FineTunedClassifier` unisce backbone e testa. `start_from` copia nella testa la logistica già addestrata;
  - `training_transform` varia un po' le foto a ogni passata: ritagli, ribaltamenti, rotazioni, luce. Non tocca la tinta, perché il colore è un segno clinico;
  - `inner_split` tiene da parte un quinto dell'addestramento, senza dividere mai una lesione;
  - `fit` addestra e, dopo ogni epoca, misura l'errore sul quinto tenuto da parte.
- **I due comandi:** `timing` misura la velocità senza salvare nulla; `search` prova tre passi di apprendimento e può durare ore.
- **Se si interrompe:** le prove già finite sono salvate e non si rifanno.
- **Test:** nove. I più importanti: prima di addestrare il modello è identico a quello congelato, e un passo cambia solo i pesi previsti.

### `neo/final_models.py` — il comando `neo-final`
- **A cosa serve:** addestra i modelli finali e decide quale usare.
- **I tre comandi:**
  - `frozen` rifà i modelli congelati, per avere anche le previsioni su ISIC 2018;
  - `train` riaddestra con tre semi, cioè tre partenze casuali diverse;
  - `compare` misura tutto e applica la regola. Dura pochi minuti e non addestra nulla.
- **Il cuore è `decide`:** contiene la regola del piano, scritta nel codice prima di vedere i risultati. Se manca anche un solo confronto, si ferma.
- **Cosa salva:** solo i pesi cambiati, non tutto PanDerm. Pesi e previsioni restano nella cartella dei dati: la licenza non permette di condividerli. Nel progetto vanno solo le tabelle.
- **Test:** nove. I più importanti: il modello riaddestrato vince solo se supera tutti i controlli, e i pesi salvati ricostruiscono lo stesso modello.

## Pacchetto P2

### `neo/calibration.py` — il comando `neo-calibrate`
- **A cosa serve:** trasforma i punteggi del modello in tre risposte, controlla se le probabilità sono oneste e riconosce le foto insolite.
- **I pezzi principali:**
  - `natural_scores` rimette le frequenze vere delle diagnosi, che il modello toglie per riconoscere meglio le rare;
  - `fit_calibration` prova tre correzioni, dalla più semplice alla più ricca. `choose_version` accetta quella più ricca solo se migliora abbastanza;
  - `lower_threshold` è il cuore. Trova la soglia più alta che lascia sotto di sé al massimo la quota di errori decisa da noi. Conta ogni lesione una volta sola, e con troppo pochi casi non promette nulla;
  - `fit_thresholds` lo usa due volte: sulle maligne per la soglia bassa, sulle benigne per quella alta;
  - `fit_sets` lo usa per ogni diagnosi, e ricava l'elenco delle diagnosi possibili;
  - `distance_to_training` misura quanto una foto è lontana dai 16 casi di addestramento più simili;
  - `verdict` controlla i tre obiettivi del piano.
- **Chi vede cosa:** tutto si fissa sulla validazione, poi si controlla su ISIC 2018 senza cambiare nulla. Prima di iniziare, il comando verifica che il modello ridia le stesse previsioni di P1.
- **Cosa scrive:** cinque tabelle e un riassunto in `ml/results/`, con nome `calibration_*`. Solo numeri, nessuna immagine.
- **Quanto dura:** pochi secondi.
- **Test:** dodici. I più importanti: la soglia coincide con un conto fatto a mano, e su casi nuovi simulati gli errori restano in media entro il 5%.

## Strumenti

### `tools/build_dashboard_m3.py` — la dashboard della M3
- **A cosa serve:** raccoglie moduli, test, risultati e commit della M3 e li scrive nella pagina.
- **Perché è separato:** la dashboard della M2 è chiusa e resta com'era. Questo file ne riusa le funzioni.
- **Come sa che cosa è nuovo:** chiede a git quali file non c'erano alla fine della M2.

## Numeri a oggi
| Voce | Valore |
|---|---|
| Moduli nuovi | 5 |
| Test nuovi | 38 |
| Test in tutto | 201, tutti superati |
| Comandi nuovi | `neo-crop`, `neo-finetune`, `neo-final`, `neo-calibrate` |
