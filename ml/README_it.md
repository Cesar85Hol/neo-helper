# ml/ — codice di machine learning di Neo Helper

[English](README.md) · **Italiano** · [Español](README_es.md)

Qui vive il codice della Milestone 2 in poi: dati, baseline con backbone congelati, valutazione.

## Cosa serve
- macOS, Linux o Windows; Python 3.12 (lo scarica `uv` da solo).
- [`uv`](https://docs.astral.sh/uv/): sul Mac `brew install uv`.
- Nessuna GPU obbligatoria: tutto funziona anche **solo su CPU**, più lentamente.

## Primo avvio
Dalla cartella `ml/`:

```bash
uv sync
```

Crea l'ambiente `ml/.venv` con le versioni esatte scritte in `uv.lock`.

```bash
uv run neo-check
```

Stampa versioni, dispositivi disponibili e cartella dei dati, poi fa una prova con 10 immagini finte.
Per provare il percorso solo CPU: `uv run neo-check --device cpu`.

```bash
uv run pytest
```

Esegue i test. Ogni test è elencato per nome con il suo esito (`PASSED`, `FAILED` o `SKIPPED`), seguito da una riga di riepilogo.

## Cosa controllano i test
| File | Cosa controlla |
|------|----------------|
| `tests/test_environment.py` | cartella dei dati da `NEO_DATA_DIR`; scelta del dispositivo (MPS, CUDA, CPU) ed errori per dispositivi sconosciuti o assenti; vettori di immagini finte su ogni dispositivo; stessi vettori su CPU e GPU |
| `tests/test_data.py` | voci del catalogo complete; download con checksum, salto se il file c'è già, rifiuto dei file corrotti; estrazione sicura degli zip; la prova di download non scarica nulla; conversione di HAM10000; controlli del registro |
| `tests/test_external_datasets.py` | conversione di DDI e Derm7pt: etichette nel vocabolario comune, malignità come nella fonte, gruppi di fototipo, una riga per immagine con il caso come lesione, criteri a 7 punti allineati, tabelle accessorie saltate quando si caricano tutti i registri |
| `tests/test_isic.py` | collezioni ISIC: etichette dalla gerarchia diagnostica, colonne del registro, ID di lesione e paziente, modalità smartphone, differenze di malignità, manifesto fissato e host delle immagini controllato, si riscaricano solo le immagini incomplete, blocchi di licenza esclusi dalla dimensione |
| `tests/test_bcn20000.py` | conversione di BCN20000: etichette nel vocabolario comune, colonne del registro e ID di lesione, istologia solo per i tumori maligni, arresto su una classe sconosciuta, di serie si scarica solo la parte con diagnosi |
| `tests/test_datacard.py` | data card (P6): conteggi di un registro, valori mancanti contati come `unknown` (mai indovinati), sedi rare raggruppate, un registro alla volta, tabella riassuntiva, file JSON e CSV scritti |
| `tests/test_ddi2.py` | conversione di DDI-2: etichette nel vocabolario comune (SCC in situ e cheratosi attinica in `akiec`), file trovato per ogni ID di foto, colonne del registro e ID dei pazienti, arresto su un valore di malignità sconosciuto, controllo degli MD5 |
| `tests/test_split_and_duplicates.py` | nessuna lesione in due parti; frazioni 70/15/15; proporzioni delle classi mantenute; stesso seme, stessa divisione; fughe e immagini mancanti rilevate; una divisione pubblicata non si sovrascrive; duplicati trovati e classificati; grafici disegnati e salvati |
| `tests/test_concepts.py` | punteggio alto quando l'immagine corrisponde alle parole, basso quando non corrisponde; media su termini e modelli di frase; punteggi tra 0 e 1; messaggio chiaro se mancano i pesi; vettori salvati riusati solo per le stesse immagini |
| `tests/test_artifacts.py` | bordo nero: assente in un'immagine a pieno campo, presente con campo rotondo, minore con apertura più larga, non scatta per una lesione scura al centro |
| `tests/test_backbones.py` | ogni backbone ha pesi fissati e verificati; dimensione del vettore e numero di parametri; tasselli e blocchi dei vision transformer; quattro stadi di ResNet-50; backbone congelati; immagini preparate come quadrato 224 × 224; messaggio chiaro se mancano i pesi; pesi veri caricati; un vettore per immagine nell'ordine giusto; vettori salvati riusati solo per le stesse immagini |
| `tests/test_baseline.py` | punteggio di malignità, specificità a sensibilità fissata e AUC parziale su esempi calcolati a mano; il bootstrap estrae lesioni intere ed è riproducibile; la testa lineare impara classi separabili; la validazione incrociata non divide mai una lesione; la parte di test non viene mai usata; tutti i sottogruppi presenti; prove registrate in MLflow |
| `tests/test_cpu_timing.py` | tempi su processore: impostazioni delle teste lette dalla tabella, backbone misurati a gruppi e un caso alla volta, testa ad attenzione estrapolata a tutte le epoche e le reti |
| `tests/test_panderm.py` | traduzione di PanDerm su un ViT piccolo: stessi pesi, bias dell'attenzione q-zeri-v, il caricamento si ferma se un peso manca o ha la forma sbagliata, posizioni seno-coseno, posizioni del checkpoint vero |
| `tests/test_finetune.py` | fine-tuning: prima di addestrare il modello è uguale a quello congelato; un passo cambia solo i pesi scelti; il quinto tenuto da parte non divide mai una lesione; ordine delle immagini mantenuto; punto di partenza e ogni epoca registrati; fermarsi prima non cambia la discesa prevista |
| `tests/test_final_models.py` | la regola di scelta (un modello vince solo se supera ogni controllo, un confronto mancante ferma tutto); impostazioni uguali alle migliori della ricerca; i pesi salvati ricostruiscono lo stesso modello; previsioni di altre immagini rifiutate |
| `tests/test_calibration.py` | calibrazione e "non so": frequenze di addestramento rimesse esattamente; la temperatura corregge l'eccesso di sicurezza; soglia ed errore di calibrazione uguali ai conti a mano; una lesione conta una volta; su casi nuovi simulati gli errori restano in media entro il 5% promesso; le tre risposte; insiemi di diagnosi; immagini insolite; i tre criteri di riuscita |
| `tests/test_crop.py` | ritaglio sulla lesione: quadrato, contiene la lesione, resta dentro l'immagine; quadrato centrale con una maschera vuota; arresto se manca una maschera |
| `tests/test_isic2018_test.py` | test di ISIC 2018: registro valido e separato, etichetta senza immagine esclusa, arresto su una classe sconosciuta, noto a `neo-data` |

I test non usano mai la rete né i dataset veri: lavorano su piccoli file finti in una cartella temporanea.

## Se il progetto è in una cartella sincronizzata con iCloud
Su macOS, iCloud segna come "nascosti" alcuni file dentro `ml/.venv`, e Python 3.12 li ignora: il risultato è l'errore `ModuleNotFoundError: No module named 'neo'`. Un collegamento simbolico non basta: iCloud lo rinomina.

La soluzione vera è tenere il progetto **fuori** dalle cartelle sincronizzate. In alternativa, si dice a `uv` di mettere l'ambiente altrove, in ogni terminale prima degli altri comandi:

```bash
export UV_PROJECT_ENVIRONMENT="$HOME/.venvs/neo-helper-ml"
```

Poi `uv sync` e gli altri comandi funzionano come sopra. Da qualunque cartella del repository, in una riga sola:

```bash
UV_PROJECT_ENVIRONMENT="$HOME/.venvs/neo-helper-ml" uv run --project ml pytest ml/tests
```

## In VS Code
1. Aprire la cartella del progetto.
2. `Cmd+Shift+P` → **Python: Select Interpreter** → scegliere `ml/.venv/bin/python` (oppure `~/.venvs/neo-helper-ml/bin/python` nel caso di iCloud).
3. Nei notebook, scegliere lo stesso interprete come kernel.

## Dove stanno i dati
Dati, pesi dei modelli e vettori salvati **non** stanno nel repository. Stanno nella cartella indicata dalla variabile d'ambiente `NEO_DATA_DIR`; se non è impostata, in `~/neo-helper-data`.

| Sottocartella | Contenuto |
|---------------|-----------|
| `raw/` | dataset come scaricati |
| `registry/` | registro dati comune (una riga per immagine) e divisioni |
| `weights/` | pesi dei backbone |
| `embeddings/` | vettori salvati, un file per backbone e dataset |
| `mlruns/` | esperimenti tracciati con MLflow |
| `predictions/` | probabilità delle teste sulla validazione (pacchetto P4d); non si condividono, come i vettori |
| `finetuning/` | prove e pesi del fine-tuning (pacchetto M3-P1); mai condivisi, PanDerm è CC BY-NC-ND |

Dataset, licenze e formato del registro sono descritti in [data/README_it.md](data/README_it.md).

## Struttura
| Percorso | Contenuto |
|----------|-----------|
| `pyproject.toml` | dipendenze e configurazione degli strumenti |
| `uv.lock` | versioni esatte, generato da `uv` (non si modifica a mano) |
| `neo/paths.py` | cartelle dei dati |
| `neo/device.py` | scelta del dispositivo: MPS, CUDA o CPU |
| `neo/check.py` | controllo dell'ambiente (`neo-check`) |
| `neo/data/` | catalogo dei dataset, download, registro dati, ricerca dei duplicati, divisione per lesione, convertitori di HAM10000, DDI, DDI-2, Derm7pt, BCN20000 e delle collezioni ISIC, data card (`neo-data`) |
| `neo/concepts.py` | punteggi dei concetti con MONET (immagini e parole nello stesso spazio di vettori) |
| `neo/plots.py` | funzioni per i grafici, con un unico stile leggibile anche da chi è daltonico |
| `neo/backbones.py` | backbone congelati (ResNet-50, ViT-B/16, DINOv2, PanDerm): caricamento, preparazione delle immagini, vettori salvati una volta; Derm Foundation come backbone esterno, con i vettori calcolati in `tf/` |
| `neo/panderm.py` | checkpoint di PanDerm tradotto nel ViT-L/16 di timm e caricato in modo rigoroso (il codice degli autori non è copiato: licenza ND) |
| `neo/heads.py` | testa lineare: standardizzazione + regressione logistica, C scelto con validazione incrociata per lesione |
| `neo/metrics.py` | metriche con intervalli di confidenza (bootstrap per lesione) |
| `neo/baseline.py` | linee di base sulla validazione, per sottogruppo, registrate in MLflow (`neo-baseline`) |
| `neo/probes.py` | catalogo delle teste (logistica, MLP, kNN, SVM, boosting, testa ad attenzione, TabPFN-2.5) e scelta delle loro impostazioni |
| `neo/head_study.py` | confronto delle teste sulla validazione, con bootstrap appaiato (`neo-heads`) |
| `neo/cpu_timing.py` | tempi su solo processore dei backbone e delle teste, per la RQ6 (`neo-timing`) |
| `neo/crop.py` | ritagliare attorno alla lesione aiuta? (`neo-crop`) |
| `neo/finetune.py` | fine-tuning del backbone, ultimi 4 blocchi o LoRA, e scelta di passo ed epoche (`neo-finetune`) |
| `neo/final_models.py` | modelli finali con tre semi, confronto e regola di scelta (`neo-final`) |
| `neo/calibration.py` | probabilità oneste, due soglie per tre risposte, insiemi di diagnosi, immagini insolite (`neo-calibrate`) |
| `tf/` | ambiente TensorFlow separato (`~/.venvs/neo-helper-tf`) e script che calcola i vettori di Derm Foundation (pacchetto P4c) |
| `results/` | tabelle riassuntive delle linee di base e dei modelli finali (validazione e ISIC 2018; mai il test di HAM10000) |
| `notebooks/` | notebook di analisi, salvati senza risultati |
| `splits/` | divisioni training / validazione / test pubblicate (non si rigenerano) |
| `tests/` | test automatici |

## Comandi utili
| Scopo | Comando |
|-------|---------|
| Vedere i dataset e cosa c'è su disco | `uv run neo-data list` |
| Costruire il registro di un test set esterno (DDI, Derm7pt) | `uv run neo-data registry ddi` |
| Scaricare le collezioni dell'ISIC Archive (prova a vuoto senza `--yes`) | `uv run neo-data isic all` |
| Scaricare BCN20000 (prova a vuoto senza `--yes`) | `uv run neo-data download bcn20000` |
| Calcolare i vettori delle immagini con i backbone | `uv run neo-data embed ham10000` |
| Addestrare e misurare le linee di base sulla validazione | `uv run neo-baseline ham10000` |
| Confrontare le teste sulla validazione | `uv run neo-heads ham10000` |
| Misurare backbone e teste sul solo processore (RQ6) | `uv run neo-timing ham10000 --threads 2` |
| Misurare i tempi delle ricette di fine-tuning, senza salvare nulla | `uv run neo-finetune timing` |
| Confrontare i modelli finali e applicare la regola di scelta (minuti) | `uv run neo-final compare` |
| Calibrazione, soglie e "non so" (secondi) | `uv run neo-calibrate` |
| Calcolare i vettori di Derm Foundation (TensorFlow, processore, circa 9 ore) | `UV_PROJECT_ENVIRONMENT="$HOME/.venvs/neo-helper-tf" uv run --project tf python tf/embed_derm_foundation.py ham10000` |
| Guardare le prove in MLflow | `uv run mlflow ui --backend-store-uri "sqlite:///$HOME/neo-helper-data/mlruns/mlflow.db"` |
| Aggiungere una libreria | `uv add nome` |
| Aggiungere uno strumento di sviluppo | `uv add --dev nome` |
| Controllare lo stile | `uv run ruff check .` |
| Riallineare l'ambiente al file di blocco | `uv sync` |
