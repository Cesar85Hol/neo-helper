# Milestone 2, pacchetto 5c — BCN20000 nel registro

*Riassunto del 28 dicembre 2026. Branch `m2-p5c-bcn20000`.*

## In due righe
**BCN20000**, il dataset dermoscopico dell'Hospital Clínic di Barcellona, è scaricato da Figshare ed entra nel registro comune: **12.413 immagini con diagnosi, 3.576 lesioni**. È il test esterno dermoscopico più importante: immagini scelte apposta difficili, che nella challenge ISIC 2019 avevano messo in crisi gli algoritmi. Come gli altri test esterni, non si usa mai per addestrare o tarare.

## Dove siamo nel pacchetto 5

| Passo | Cosa | Stato |
|-------|------|-------|
| P5a | DDI e Derm7pt | fatto il 26/12 |
| P5b | sei collezioni ISIC, con un nuovo programma di download | fatto il 28/12 |
| **P5c** | **BCN20000 da Figshare e i suoi duplicati contro gli altri dataset** | **fatto (questo documento)** |
| P5d | PH2 e la ricerca di un dataset asiatico | da fare |

## Il dataset
- **Cos'è:** immagini dermoscopiche raccolte tra il 2010 e il 2016 all'Hospital Clínic di Barcellona (Hernández-Pérez et al., *Scientific Data* 2024, DOI 10.1038/s41597-024-03387-w). Sono lesioni "dal vero": unghie, mucose, lesioni troppo grandi per il dermatoscopio, lesioni poco pigmentate.
- **Fonte:** Figshare, DOI 10.6084/m9.figshare.24140028, versione 1 del 19/09/2024. File, dimensioni e MD5 letti dall'API di Figshare il 28/12 e fissati nel catalogo.
- **Licenza:** **CC BY 4.0**. Oggi l'API di Figshare lascia vuoto il campo della licenza: l'ho letta sulla pagina pubblica, che dice CC BY 4.0, come avevamo verificato il 9/11. Le stesse immagini sull'archivio ISIC sono CC BY-NC: per avere la licenza aperta bisogna scaricarle da Figshare.

## Cosa abbiamo scaricato
Con il tuo permesso, solo il gruppo `core`, 6,37 GB:

| File | Dimensione | Scaricato |
|---|---|---|
| `BCN_20k_train.zip` | 6,37 GB | sì, MD5 giusto |
| `bcn_20k_train.csv` | 0,95 MB | sì, MD5 giusto |
| `bcn_20k_test.csv` | 0,45 MB | sì, MD5 giusto |
| `BCN_20k_test.zip` | 3,33 GB | no (gruppo `test`) |

Il CSV di test conferma quello che diceva il paper: le sue 6.533 immagini **non hanno nessuna diagnosi** (la colonna è vuota). Per misurare l'accuratezza non servono, quindi lo zip di test resta su Figshare. Si può aggiungere in seguito con `--groups core,test`, se in M3 servisse per il controllo fuori distribuzione.

## Le etichette
Le 8 classi di BCN20000 sono quelle della challenge ISIC 2019 e passano direttamente alle nostre:

| BCN20000 | Etichetta comune | Immagini |
|---|---|---|
| NV | `nv` | 4.206 |
| MEL | `mel` | 2.857 |
| BCC | `bcc` | 2.809 |
| BKL | `bkl` | 1.138 |
| AK | `akiec` | 737 |
| SCC | `scc` | 431 |
| DF | `df` | 124 |
| VASC | `vasc` | 111 |

- **Maligne per noi:** 6.834 immagini (melanomi, basocellulari, spinocellulari e cheratosi attiniche, come in HAM10000).
- **Da dove viene la diagnosi:** il paper dice che tutti i tumori maligni sono confermati dall'istologia; le lesioni benigne dall'istologia, dalla microscopia confocale, dal consenso di due esperti o dal follow-up, ma il CSV non dice quale. Quindi melanomi, basocellulari e spinocellulari (6.097 immagini) sono segnati "istologia", le altre classi "sconosciuta".
- ⚠️ **Spinocellulare:** il paper non dice se la classe SCC comprenda anche il carcinoma in situ. L'ho messa in `scc` (invasivo); se comprendesse il Bowen, in HAM10000 quella parte starebbe in `akiec`.
- ⚠️ **Cheratosi attinica:** in BCN20000 non è detto che sia confermata dall'istologia; resta "sconosciuta".

## Il registro

| Voce | Valore |
|---|---|
| Immagini | 12.413 |
| Lesioni | 3.576 (3.088 con più di un'immagine, fino a 31) |
| Lesioni con due diagnosi diverse | nessuna |
| Sede | tronco anteriore 5.086, testa e collo 3.223, arti inferiori 2.173, arti superiori 1.319, palmi e piante 380, orale e genitale 59, non indicata 173 |
| Sesso | uomini 6.499, donne 5.840, non indicato 74 |
| Età | mediana 60 anni; manca in 74 immagini |
| Paziente, fototipo | non dati |

Molte immagini per lesione: per un test esterno va bene, ma nelle metriche conviene contare **per lesione**, come per gli altri dataset.

## I vettori
Per BCN20000 ho calcolato i vettori dei quattro backbone PyTorch: 4 file nuovi in `NEO_DATA_DIR/embeddings`, fuori dal repository. Tempi sul Mac:

| Backbone | Vettore | Tempo |
|---|---|---|
| DINOv2 | 1.024 | 29 min |
| PanDerm | 1.024 | 23 min |
| ResNet-50 | 2.048 | 3 min |
| ViT-Base | 768 | 6 min |

In tutto circa un'ora. DINOv2 è stato più lento del solito perché nei primi minuti girava insieme al controllo dei duplicati.

### Derm Foundation su tutti i registri di P5 (29–30/12)
Su richiesta di Cesar ho calcolato anche i vettori di **Derm Foundation** (6.144 numeri a immagine), che prima esistevano solo per HAM10000. Li ho calcolati per tutti e nove i registri di P5, non solo per BCN20000. Su HAM10000 era stato il migliore con le teste "a distanza" (k-NN, prototipi), e senza i suoi vettori il confronto sui test esterni sarebbe stato incompleto.

Derm Foundation gira in TensorFlow e sul Mac usa solo il processore. Lo script `ml/tf/embed_derm_foundation.py` è lo stesso di P4c: ritaglia il quadrato centrale e lo manda al modello come PNG. Ho calcolato un registro dopo l'altro, dal più piccolo al più grande:

| Registro | Immagini | Tempo | Secondi a immagine |
|---|---|---|---|
| Chile SK | 150 | 3 min | 1,2 |
| DDI | 656 | 12 min | 1,1 |
| BALD | 666 | 13 min | 1,2 |
| HIBA | 1.635 | 51 min | 1,9 |
| Derm7pt | 2.013 | 75 min | 2,2 |
| PAD-UFES-20 | 2.298 | 79 min | 2,1 |
| MSKCC Skin Tone | 4.879 | 183 min | 2,2 |
| DERM12345 | 12.345 | 386 min | 1,9 |
| BCN20000 | 12.413 | 430 min | 2,1 |
| **Totale** | **37.055** | **circa 20 ore e mezza** | **2,0** |

Le immagini piccole vanno più veloci: su HAM10000 erano 3 secondi a immagine. Il primo tentativo su BCN20000 si è fermato al 3%, perché la shell del terminale si è riavviata insieme all'app. L'ho rilanciato staccato dal terminale (`nohup`), e lo script salta i registri che hanno già i vettori. Ora **tutti i registri di P5 hanno i vettori dei cinque backbone**.

## Duplicati
Ho cercato i quasi duplicati su tutti i dieci registri insieme (BCN20000, HAM10000, DDI, Derm7pt e le sei collezioni ISIC): 47.070 immagini, stesso metodo usato per HAM10000 (miniatura 32 × 32, soglia 3 livelli di grigio).

**Tra BCN20000 e gli altri dataset: nessuna coppia.** BCN20000 è stato usato nella challenge ISIC 2019, come HAM10000, ma le immagini dei due dataset non si sovrappongono. Resta un test esterno pulito.

**Dentro BCN20000: 155 coppie.**

| Tipo | Coppie | Cosa sono |
|---|---|---|
| Stessa lesione | 140 (37 file identici) | la stessa lesione fotografata più volte, o lo stesso file salvato due volte; nessuna con due diagnosi |
| Lesioni diverse, file identici | 10 | tre lesioni registrate due volte con due ID diversi; una di queste, in 2 coppie, ha **due diagnosi: melanoma e nevo** ⚠️ |
| Lesioni diverse, file non identici | 5 | falsi allarmi: lesioni diverse che il metodo avvicina per il bordo nero rotondo del dermatoscopio (le ho guardate) |

**La regola decisa il 28/12** vale anche qui: le 2 coppie con melanoma e nevo non si usano (fuori le 4 immagini), delle altre copie identiche si tiene una sola. Le coppie sono in `NEO_DATA_DIR/registry/bcn20000_duplicates.csv`.

## Cosa è cambiato nel codice
Il giro guidato completo sarà nella pull request. In breve:

1. **`neo/data/sources.py`:** BCN20000 entra nel catalogo, con i quattro file fissati (dimensione e MD5). Lo zip di test è nel gruppo `test`, che non si scarica di serie. Il download usa il comando di sempre, `neo-data download bcn20000`.
2. **`neo/data/bcn20000.py`** (nuovo): estrae lo zip e converte il CSV nel registro, con la tabella delle classi. Una classe sconosciuta o una diagnosi vuota ferma la conversione.
3. **`neo/data/cli.py`:** `neo-data registry bcn20000`; anche `embed`, `duplicates` e gli altri sottocomandi funzionano su BCN20000.
4. **`tests/test_bcn20000.py`** (nuovo): 5 test su un piccolo CSV finto, mai sulle immagini vere.

## I test

| Test (`test_bcn20000.py`) | Cosa controlla | Esito |
|---|---|---|
| `test_bcn20000_labels_follow_the_common_vocabulary` | le 8 classi diventano etichette comuni (AK in `akiec`, SCC in `scc`) e la malignità è coerente | superato |
| `test_bcn20000_converter_fills_the_registry_columns` | file, modalità dermoscopica, centro e paese, licenza, sesso; due immagini della stessa lesione hanno lo stesso ID | superato |
| `test_only_bcn20000_malignancies_count_as_histology` | solo MEL, BCC e SCC contano come istologia | superato |
| `test_bcn20000_stops_on_an_unknown_or_missing_class` | una classe sconosciuta o una diagnosi vuota ferma la conversione | superato |
| `test_bcn20000_downloads_only_the_labelled_part_by_default` | di serie si scaricano solo i CSV e lo zip con diagnosi; licenza CC BY 4.0 | superato |

## Cosa resta aperto
- ⚠️ **SCC in situ o invasivo:** non detto dal paper; per ora `scc`.
- **Duplicati da togliere in M3.5:** le 2 coppie melanoma–nevo (4 immagini) e una copia di ogni file identico.
- **Zip di test (3,33 GB):** non scaricato; solo se servisse in M3 per il controllo fuori distribuzione.

## Prossimo passo
**P5d:** PH2 e la ricerca di un dataset asiatico, con la prova a vuoto prima di ogni download.
