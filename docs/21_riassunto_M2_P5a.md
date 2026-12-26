# Milestone 2, pacchetto 5a — DDI e Derm7pt nel registro

*Riassunto del 26 dicembre 2026. Branch `m2-p5a-ddi-derm7pt`.*

## In due righe
I due dataset che Cesar aveva scaricato a mano, **DDI** e **Derm7pt**, ora sono nel registro comune, con le stesse colonne di HAM10000, la licenza per ogni immagine e i vettori dei backbone già calcolati. Sono i primi due **test set esterni**: non si usano mai per addestrare o tarare, solo per misurare in M3.5 quanto il modello regge fuori da HAM10000.

## Dove siamo nel pacchetto 5
Il pacchetto 5 prepara i dati esterni. È diviso in quattro passi:

| Passo | Cosa | Stato |
|-------|------|-------|
| **P5a** | DDI e Derm7pt, già sul Mac | **fatto (questo documento)** |
| P5b | collezioni dell'archivio ISIC: HIBA, PAD-UFES-20, BALD, MSKCC Skin Tone, Chilean SK, con un nuovo programma di download e la prova prima | da fare |
| P5c | BCN20000 da Figshare e i duplicati tra dataset diversi | da fare |
| P5d | PH2 e la ricerca di un dataset asiatico | da fare |

La valutazione vera sui dataset esterni resta in M3.5. Il pacchetto 5 prepara registri e vettori.

## Le licenze, lette per intero

### DDI: l'accordo di Stanford
Prima avevamo letto solo i primi sei punti. Il 26 dicembre l'ho letto tutto sulla pagina di Stanford AIMI. I punti che contano per noi:
- uso **solo per ricerca personale e non commerciale**;
- **non si può pubblicare, riprodurre né condividere nessuna parte** del dataset senza permesso scritto di Stanford, e neanche il link di download;
- niente lavori derivati, e non si tolgono le note di copyright;
- il dataset non è approvato dalla FDA: **nessun risultato può essere usato per curare pazienti**;
- è vietato tentare di **reidentificare** le persone, e un'eventuale reidentificazione va segnalata;
- se l'accordo viene violato, Stanford può chiedere di **cancellare tutte le copie**.

**Cosa ne segue per noi:**
- le immagini, i vettori e le predizioni restano solo nella cartella dati del Mac, mai in git;
- nella tesi e nelle dashboard di DDI compaiono **solo numeri**, mai immagini;
- ⚠️ l'accordo non dice nulla in modo esplicito su vettori e pesi. Li trattiamo come se fossero dati del dataset, quindi non li condividiamo. Se un giorno servisse pubblicare un esempio di immagine, bisognerà chiedere a Stanford.

### Derm7pt
Il file README dentro lo zip dice:
- licenza **CC BY-NC-ND 4.0**;
- immagini solo per ricerca accademica;
- immagini da non ridistribuire;
- tutti i diritti restano al dott. Giuseppe Argenziano.

Valgono le stesse regole pratiche di DDI.

## DDI nel registro
- **656 foto cliniche** di 570 pazienti, ambulatori di Stanford dal 2010 al 2020, **tutte con biopsia**.
- **Fototipo in tre gruppi**, stabilito da due dermatologi sulla cartella della visita. Nel registro diventa `1-2`, `3-4` o `5-6`, e il metodo è "di persona". L'etnia non c'è e non la deduciamo.
- **Cosa manca:** paziente, lesione, età, sesso e sede. Ogni immagine conta come una lesione a sé, anche se alcuni pazienti hanno più immagini. È un limite da dichiarare nella valutazione.

**Le etichette.** DDI ha 77 malattie diverse. Ognuna riceve un'etichetta comune:

| Etichetta comune | Esempi da DDI |
|---|---|
| `nv` | nevi melanocitici, displastici, blu, di Reed |
| `mel` | melanoma, in situ, acrale lentigginoso, nodulare |
| `bcc` | carcinoma basocellulare, nodulare, superficiale |
| `akiec` | cheratosi attinica e carcinoma squamocellulare in situ, come in HAM10000 |
| `scc` (nuova) | carcinoma squamocellulare invasivo e cheratoacantoma |
| `bkl` | cheratosi seborroica, lentigo solare, cheratosi lichenoide |
| `df` | dermatofibroma |
| `vasc` | angiomi, granuloma piogenico, ematoma |
| `other_malignant` (nuova) | micosi fungoide, sarcoma di Kaposi, metastasi, altri tumori rari |
| `other_benign` (nuova) | verruche, cisti, acrocordon, neurofibromi, lipomi e altre |

Il nome originale resta sempre nella colonna `diagnosis_original`. Così in M3.5 potremo anche scegliere un raggruppamento diverso.

**Quante sono, per fototipo:**

| | I-II | III-IV | V-VI | Totale |
|---|---|---|---|---|
| Immagini | 208 | 241 | 207 | 656 |
| Maligne (per noi) | 50 | 77 | 47 | 174 |
| di cui melanomi | 7 | 7 | 7 | 21 |
| di cui basocellulari | 14 | 35 | **0** | 49 |
| di cui "altre maligne" | 7 | 9 | 31 | 47 |
| Benigne fuori dalle 7 classi | 67 | 48 | 93 | 208 |

**Cosa colpisce:**
- nei fototipi V-VI **non c'è nessun basocellulare**;
- sempre nei fototipi V-VI, le maligne sono soprattutto malattie fuori dalle 7 classi di HAM10000, come la micosi fungoide e il Kaposi;
- un terzo di DDI (208 immagini) sono lesioni benigne che HAM10000 non ha mai visto.

Il modello allenato su HAM10000 sarà quindi messo alla prova non solo sulla pelle scura, ma anche su malattie nuove. Nella valutazione bisognerà separare i due effetti.

**La malignità: noi contro DDI.** In 5 immagini la nostra colonna "maligno" differisce da quella di DDI:
- 4 **cheratosi attiniche** sono maligne per noi, come in HAM10000 e Tschandl 2020, e benigne per DDI;
- 1 **nevo di Reed atipico** è maligno per DDI e benigno per noi.

In tutto, 174 maligne per noi contro le 171 di DDI. Per confrontarci con l'articolo di DDI in M3.5 useremo anche la loro colonna originale.

**Duplicati.** Dentro DDI ci sono 3 coppie di immagini quasi uguali, con la stessa diagnosi ma numeri diversi. Probabilmente sono la stessa lesione fotografata due volte. Sono segnate in `ddi_duplicates.csv`; per un test set non creano fughe di dati, ma in M3.5 le conteremo una volta sola.

## Derm7pt nel registro
- **1.011 casi** dell'atlante interattivo di dermoscopia di Argenziano. Ogni caso ha **un'immagine clinica e una dermoscopica**: in tutto 2.013 immagini.
- Le due immagini dello stesso caso hanno la **stessa lesione** nel registro. Così restano sempre insieme e si può confrontare il modello sulla clinica e sulla dermoscopica della stessa lesione.
- In **9 casi** la foto clinica mancava e al suo posto gli autori avevano rimesso la dermoscopica. Lì teniamo solo la riga dermoscopica, per non contare due volte la stessa immagine.

**Le etichette:**
- i sette tipi di nevo (Clark, Reed/Spitz, dermico, blu, congenito, combinato, recidivo) → `nv`;
- tutti i melanomi, per spessore e metastasi → `mel`;
- lentigo → `bkl`, come in HAM10000;
- melanosi → `other_benign`;
- gli 8 casi "miscellaneous" → `other`: la fonte non dice cosa sono, quindi la malignità resta vuota e saranno esclusi dalle metriche di malignità.

| Etichetta | Casi | con istologia | follow-up | sconosciuta |
|---|---|---|---|---|
| `nv` | 575 | 278 | 268 | 29 |
| `mel` | 252 | 252 | 0 | 0 |
| `bkl` | 69 | 17 | 8 | 44 |
| `bcc` | 42 | 42 | 0 | 0 |
| `vasc` | 29 | 3 | 6 | 20 |
| `df` | 20 | 3 | 2 | 15 |
| `other_benign` | 16 | 4 | 12 | 0 |
| `other` | 8 | 6 | 0 | 2 |
| **Totale** | **1.011** | **605** | **296** | **110** |

**Da dove viene la diagnosi.** Derm7pt non dice caso per caso se c'è l'istologia. Dice la **gestione**: asportata, seguita nel tempo, nessun altro esame. Noi abbiamo segnato le asportate come istologia ⚠️. È un'ipotesi ragionevole, ma non è scritta nei dati. Tutti i melanomi e i basocellulari sono asportati.

**I criteri a 7 punti.** Per ogni immagine abbiamo salvato in una tabella a parte (`derm7pt_criteria.csv`):
- il punteggio a 7 punti;
- il reticolo pigmentario, le strie, la pigmentazione, le strutture di regressione, i punti e i globuli, il velo blu-biancastro e le strutture vascolari;
- la difficoltà della diagnosi e l'elevazione.

Serviranno in M3, per controllare se le spiegazioni del modello indicano davvero i criteri che usa il dermatologo.

**Duplicati.** Nessuno dentro Derm7pt, e nessuno tra Derm7pt, DDI e HAM10000.

## Cosa è cambiato nel codice
Il giro guidato completo è nella pull request. In breve:

1. **`neo/data/registry.py`:**
   - il vocabolario ha quattro etichette nuove: `scc`, `other_malignant`, `other_benign` e `other`;
   - sono maligne anche `scc` e `other_malignant`;
   - il fototipo può essere un gruppo, come `3-4`;
   - **una correzione:** quando si caricano tutti i registri insieme, ora si saltano le tabelle accessorie della stessa cartella. Prima la tabella dei duplicati di HAM10000 sarebbe stata letta come un registro.
2. **`neo/data/ddi.py`** (nuovo): il convertitore di DDI, con la tabella delle 77 malattie e il controllo `malignancy_disagreements`.
3. **`neo/data/derm7pt.py`** (nuovo): il convertitore di Derm7pt, con due righe per caso e la tabella dei criteri.
4. **`neo/data/cli.py`:** `neo-data registry` ora accetta `ddi` e `derm7pt`. Anche `embed`, `duplicates` e gli altri sottocomandi funzionano sui due dataset nuovi.
5. **`tests/test_external_datasets.py`** (nuovo): 9 test su piccoli metadati finti, mai sui dati veri.

## I vettori
Per i due dataset ho calcolato i vettori di tutti e quattro i backbone PyTorch: PanDerm, DINOv2, ResNet-50 e ViT-Base. Sono salvati nella cartella `embeddings/` del Mac. Derm Foundation (TensorFlow, solo processore) richiederebbe qualche ora: lo calcoleremo solo se servirà in M3.5.

## I test
| Test (`test_external_datasets.py`) | Cosa controlla | Esito |
|---|---|---|
| `test_ddi_labels_follow_the_common_vocabulary` | le malattie di DDI diventano etichette comuni; quelle fuori tabella seguono la malignità di DDI; il nome originale resta | superato |
| `test_ddi_keeps_skin_tone_groups_and_biopsy_labels` | fototipo in gruppi, istologia per tutte, foto cliniche, una lesione per immagine | superato |
| `test_ddi_reports_where_our_malignancy_differs_from_theirs` | il controllo trova la cheratosi attinica maligna per noi e benigna per DDI | superato |
| `test_derm7pt_has_one_row_per_image_and_the_case_as_lesion` | due righe per caso, una sola quando manca la clinica; identificativi e percorsi giusti | superato |
| `test_derm7pt_labels_and_how_they_were_reached` | etichette e provenienza della diagnosi dalla gestione; malignità vuota per `other` | superato |
| `test_derm7pt_criteria_line_up_with_the_registry` | la tabella dei criteri ha le stesse righe del registro | superato |
| `test_every_source_label_has_a_common_label` | ogni etichetta usata dai convertitori esiste nel vocabolario | superato |
| `test_malignant_must_agree_with_the_new_labels` | il registro rifiuta un `other_malignant` segnato come benigno | superato |
| `test_loading_all_registries_skips_side_tables` | caricando tutti i registri, la tabella dei duplicati viene saltata | superato |

## Cosa resta aperto
- ⚠️ **Vettori e accordo di DDI:** l'accordo non parla di vettori calcolati. Li teniamo privati come le immagini.
- ⚠️ **Istologia in Derm7pt:** le lesioni asportate le abbiamo segnate come istologia per ipotesi.
- **DDI senza lesione e paziente:** il bootstrap per lesione in M3.5 su DDI sarà per immagine, quindi gli intervalli saranno un po' più stretti del vero.
- **Raggruppamento delle etichette:** la scelta di mettere il carcinoma in situ in `akiec` e la lentigo in `bkl` segue HAM10000. In M3.5 si può rivedere, perché il nome originale è conservato.

## Prossimo passo
**P5b:** le collezioni dell'archivio ISIC. Prima scrivo il programma di download, poi mostro a Cesar la prova con file e dimensioni vere e aspetto il permesso. In quel passo correggo anche il DOI di HIBA: l'archivio ISIC dà 10.34970/559884, diverso da quello scritto nei documenti.
