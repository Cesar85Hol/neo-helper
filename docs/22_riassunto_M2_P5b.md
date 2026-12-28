# Milestone 2, pacchetto 5b — sei collezioni dell'archivio ISIC nel registro

*Riassunto del 27–28 dicembre 2026. Branch `m2-p5b-isic-collections`.*

## In due righe
Sei collezioni dell'**ISIC Archive** sono scaricate e nel registro comune: in tutto **21.973 immagini, 8,54 GB**. Sono altri **test set esterni**, come DDI e Derm7pt: non si usano mai per addestrare o tarare. Portano popolazioni che HAM10000 non ha: Argentina, Brasile (foto da smartphone), lesioni acrali, Turchia e tutti e sei i fototipi.

## Dove siamo nel pacchetto 5

| Passo | Cosa | Stato |
|-------|------|-------|
| P5a | DDI e Derm7pt | fatto il 26/12 |
| **P5b** | **sei collezioni ISIC, con un nuovo programma di download** | **fatto (questo documento)** |
| P5c | BCN20000 da Figshare e i duplicati tra dataset diversi | da fare |
| P5d | PH2 e la ricerca di un dataset asiatico | da fare |

## Le sei collezioni

| Chiave | Collezione | Da dove | Immagini | Dimensione | Licenza |
|---|---|---|---|---|---|
| `hiba` | HIBA Skin Lesions | Hospital Italiano de Buenos Aires, Argentina | 1.635 | 545 MB | CC BY |
| `pad_ufes_20` | PAD-UFES-20 | Università Federale di Espírito Santo, Brasile | 2.298 | 230 MB | CC BY |
| `bald` | BALD, lesioni acrali | International Dermoscopy Society, più centri | 666 | 12 MB | CC BY-NC |
| `chile_sk` | Cheratosi seborroiche clonali | Pontificia Universidad Católica de Chile | 150 | 36 MB | CC BY |
| `derm12345` | DERM12345 | Turchia (Yilmaz et al., Sci Data 2024) | 12.345 | 1,86 GB | CC BY |
| `mskcc_skin_tone` | MSKCC Skin Tone Labeling | Memorial Sloan Kettering, USA | 4.879 | 5,85 GB | CC BY |

⚠️ L'API dell'ISIC scrive solo "CC-BY" o "CC-BY-NC", senza versione. Nel registro abbiamo messo la versione 4.0, che è quella usata di solito dall'archivio ISIC, ma non l'abbiamo letta scritta.

DERM12345 e MSKCC Skin Tone non erano nel piano iniziale: li hai aggiunti tu il 27 dicembre.

**Tre scoperte fatte guardando le collezioni:**
- **Il DOI di HIBA.** I due DOI sono entrambi giusti. L'ISIC ha tre collezioni con le stesse immagini di HIBA: la 175 e la 176 sono identiche (1.635 immagini), la 251 è un sottoinsieme di 1.616. Il DOI che avevamo nei documenti, 10.34970/587329, è quello della 251. Usiamo la 175, la più grande, con il suo DOI 10.34970/559884.
- **Le cheratosi cilene.** Esiste anche una seconda collezione cilena con 300 immagini, ma le 150 in più sono "immagini di controllo" prese da altri dataset, e 2 sono già in HAM10000. Teniamo solo le 150 cheratosi seborroiche, tutte con istologia.
- **MSKCC Skin Tone non ha diagnosi.** Sono 4.879 immagini di soli 64 pazienti, tutte benigne e senza tipo di lesione. Ogni immagine ha però un fototipo, e i sei fototipi sono quasi in parti uguali. Serve quindi per studiare il fototipo, non per misurare la classificazione.

## Il programma di download
Il nuovo comando è `neo-data isic`. Senza `--yes` fa solo la prova a vuoto: legge dall'ISIC le schede delle immagini e dice quante sono, quanto pesano e quanto spazio libero c'è.

**Perché un programma nuovo.** Per HAM10000 il catalogo elenca pochi file grandi, ognuno con il suo checksum. Una collezione ISIC invece è fatta di migliaia di file, uno per immagine. Per ogni collezione fissiamo nel codice tre cose lette il 27 dicembre:
- il numero di immagini;
- la loro dimensione totale;
- un'impronta dell'elenco delle immagini.

Se un giorno l'ISIC cambia una collezione, il comando se ne accorge e si ferma prima di scaricare. Così chiunque rifaccia il lavoro ha esattamente le stesse immagini. È importante soprattutto per PAD-UFES-20, l'unica collezione che l'ISIC non ha "bloccato".

**Una sorpresa al primo tentativo.** Il download si è fermato alla prima immagine: il file era 3.159 byte più grande di quanto dice la scheda. Da dicembre 2026 l'ISIC aggiunge a ogni JPEG due blocchi di testo con licenza e autori, e la scheda non li conta. Ora ogni immagine viene controllata in due modi:
1. **il trasferimento:** l'MD5 del file deve essere uguale a quello che manda il server;
2. **l'immagine:** la dimensione senza quei due blocchi deve essere uguale a quella della scheda, quindi è proprio l'immagine registrata.

Al secondo tentativo sono arrivate tutte le 21.973 immagini, tutte con la dimensione giusta.

## Le etichette
L'ISIC dà la diagnosi a livelli: prima benigno, maligno o indeterminato, poi la famiglia, poi il tipo preciso. **Decide il livello più profondo che conosciamo:**

| Diagnosi ISIC | Etichetta comune |
|---|---|
| nevo (anche displastico, giunzionale, composto, dermico), lentigo simplex | `nv` |
| melanoma, invasivo o in situ, anche lentigo maligna | `mel` |
| carcinoma basocellulare | `bcc` |
| carcinoma squamocellulare invasivo | `scc` |
| carcinoma squamocellulare in situ (Bowen), cheratosi attinica | `akiec`, come in HAM10000 |
| cheratosi seborroica, lentigo solare, lentigo "a macchia d'inchiostro", cheratosi lichenoide | `bkl` |
| dermatofibroma | `df` |
| emangioma, angiocheratoma, linfangioma, granuloma piogenico, spider | `vasc` |
| sarcoma di Kaposi, dermatofibrosarcoma, malattia di Paget | `other_malignant` |
| solo "benigno" o "benigno - altro" | `other_benign` |

Una diagnosi che non è in tabella **ferma la conversione**, invece di finire in silenzio in una classe sbagliata. Il percorso completo dell'ISIC, per esempio "Malignant > Malignant epidermal proliferations > Squamous cell carcinoma, NOS", resta nella colonna `diagnosis_original`.

**La malignità: noi contro l'ISIC.** L'unica differenza sono le cheratosi attiniche: per l'ISIC sono "indeterminate", per noi maligne, come in HAM10000. Sono 63 in HIBA, 730 in PAD-UFES-20 e 58 in DERM12345.

**Lentigo simplex in `nv`** ⚠️: è una lesione melanocitica benigna, quindi l'abbiamo messa con i nevi. Sono 25 immagini; è una scelta da confermare clinicamente.

## Le collezioni nel registro

| Collezione | Immagini | Lesioni | Pazienti | Maligne per noi | Con istologia | Modalità |
|---|---|---|---|---|---|---|
| HIBA | 1.635 | 1.257 | 628 | 827 | 1.050 | 1.280 dermoscopiche, 355 cliniche |
| PAD-UFES-20 | 2.298 | 1.891 | 1.373 | 1.819 | 1.342 | smartphone |
| BALD | 666 | 666 | — | 144 | — | dermoscopiche |
| Cile SK | 150 | 150 | — | 0 | 150 | dermoscopiche |
| DERM12345 | 12.345 | 12.345 | 1.627 | 1.225 | 1.167 | dermoscopiche |
| MSKCC Skin Tone | 4.879 | 1.257 | 64 | 0 | — | 3.678 dermoscopiche, 1.201 cliniche |

**Le etichette, collezione per collezione:**
- **HIBA:** 608 nevi, 344 basocellulari, 261 melanomi, 159 squamocellulari, 88 cheratosi benigne, 63 cheratosi attiniche, 61 dermatofibromi, 51 vascolari. Fototipi soprattutto II (1.100) e III (275).
- **PAD-UFES-20:** 845 basocellulari, 730 cheratosi attiniche, 244 nevi, 235 cheratosi benigne, 192 squamocellulari, 52 melanomi. Foto da smartphone di persone che non possono permettersi cure private. La diagnosi viene dall'istologia (1.342) o dal consenso di esperti (956). Ci sono anche 11 immagini di fototipo V-VI.
- **BALD:** 522 nevi e 144 melanomi acrali (96 invasivi, 48 in situ), senza ID di lesione o paziente. I metadati in più (i punteggi BRAAFF) sono su GitHub, non nell'ISIC.
- **Cile SK:** 150 cheratosi seborroiche clonali, tutte con istologia.
- **DERM12345:** 9.977 nevi, 681 cheratosi benigne, 423 basocellulari, 400 melanomi, 282 vascolari, 266 squamocellulari, 180 dermatofibromi, 95 cheratosi attiniche, 41 altre maligne. Solo 1.167 hanno l'istologia; sesso, età e fototipo non ci sono.
- **MSKCC Skin Tone:** tutte `other_benign`. Fototipi I-VI da 750 a 950 immagini ciascuno.

## Lesioni e pazienti
Come deciso il 27 dicembre, **la divisione resta per lesione**. Dove l'ISIC dà l'ID del paziente (HIBA, PAD-UFES-20, DERM12345, MSKCC) lo teniamo nella colonna `patient_id`, ma solo come informazione. Dove manca l'ID della lesione (BALD, Cile SK, DERM12345), ogni immagine conta come una lesione a sé.

In DERM12345 ci sono 12.345 immagini di 1.627 pazienti, ma nessun ID di lesione. Nella valutazione in M3.5 le immagini dello stesso paziente non saranno indipendenti: gli intervalli di confidenza per immagine saranno un po' più stretti del vero. Lì potremo usare il bootstrap per paziente.

## I vettori
Per le sei collezioni ho calcolato i vettori dei quattro backbone PyTorch: PanDerm, DINOv2, ResNet-50 e ViT-Base. Sono 24 file nuovi in `NEO_DATA_DIR/embeddings`, fuori dal repository. Tempi sul Mac, in secondi:

| Collezione | Immagini | DINOv2 | PanDerm | ResNet-50 | ViT-Base |
|---|---|---|---|---|---|
| Cheratosi cilene | 150 | 15 | 11 | 2 | 4 |
| BALD | 666 | 48 | 39 | 5 | 11 |
| HIBA | 1.635 | 119 | 91 | 18 | 31 |
| PAD-UFES-20 | 2.298 | 154 | 119 | 17 | 36 |
| DERM12345 | 12.345 | 832 | 641 | 108 | 210 |
| MSKCC Skin Tone | 4.879 | 512 | 551 | 146 | 268 |

In tutto circa 66 minuti. Per immagine MSKCC è la più lenta: le foto sono grandi (fino a 6000 × 4000) e probabilmente il tempo in più va nell'aprire e ridurre il file, non nella rete (non l'ho misurato a parte).

## Duplicati
Ho cercato i quasi duplicati su tutti i nove registri insieme (HAM10000, DDI, Derm7pt e le sei collezioni): 34.657 immagini, stesso metodo usato per HAM10000 (miniatura 32 × 32, soglia 3 livelli di grigio).

**Tra dataset diversi: nessuna coppia.** Neanche tra BALD e HAM10000, che era il controllo più importante. Quindi le collezioni ISIC possono fare da test esterno senza immagini già viste nell'addestramento.

**Dentro le collezioni:**

| Collezione | Coppie | Stesso paziente | Diagnosi diverse | Cosa sono |
|---|---|---|---|---|
| BALD | 0 | — | — | — |
| Cheratosi cilene | 0 | — | — | — |
| HIBA | 2 | no | 0 | la stessa foto, identica pixel per pixel, sotto due lesioni diverse |
| PAD-UFES-20 | 16 | 16 | 13 | la stessa foto, identica pixel per pixel, sotto due lesioni dello stesso paziente, quasi sempre con due diagnosi diverse (per esempio basocellulare e spinocellulare) |
| DERM12345 | 133 | 130 | 0 | quasi certamente la stessa lesione fotografata più volte: DERM12345 non dà l'ID della lesione, quindi per noi ogni immagine è una lesione |
| MSKCC Skin Tone | 25 | 7 | 0 | 5 nella stessa lesione; le altre sono quasi tutte falsi allarmi: foto di pelle sana senza lesione, tutte uguali per il metodo (le ho guardate) |

Tre cose da sapere:
- **Il controllo del checksum non basta per l'ISIC.** Nessuna coppia risulta "file identico", anche quando i pixel sono uguali: ogni file dell'ISIC porta nel blocco di licenza il proprio numero, quindi il checksum cambia sempre. Il confronto delle miniature invece le trova.
- **PAD-UFES-20 ha 13 foto con due etichette in conflitto.** Non so quale delle due sia giusta. **Decisione di Cesar (28/12, nella PR #45):** le 13 coppie con diagnosi diverse non si usano (fuori entrambe le immagini); delle altre 3 coppie si tiene una copia sola. La stessa regola, una copia sola, vale per HIBA (2 coppie) e DERM12345 (133 coppie). Potrebbe essere un errore nel caricamento sull'archivio ISIC, non nel dataset originale: non l'ho verificato.
- **DERM12345:** per un test esterno non serve dividere, quindi le coppie non creano fughe di dati; però le immagini della stessa lesione pesano due volte nelle metriche. Anche qui decideremo in M3.5.

Le coppie sono in `NEO_DATA_DIR/registry/<collezione>_duplicates.csv`, come per gli altri dataset.

## Cosa è cambiato nel codice
Il giro guidato completo sarà nella pull request. In breve:

1. **`neo/data/isic.py`** (nuovo):
   - le sei collezioni fissate, con numero, dimensione e impronta;
   - la lettura delle schede dall'API e il controllo con la versione fissata;
   - il download con 8 connessioni in parallelo, la percentuale ogni 5% e il doppio controllo delle immagini;
   - il convertitore per il registro, con la tabella delle diagnosi.
2. **`neo/data/cli.py`:**
   - il nuovo sottocomando `neo-data isic`;
   - `neo-data registry` accetta le sei chiavi, e così anche `embed`, `duplicates` e gli altri sottocomandi.
3. **`tests/test_isic.py`** (nuovo): 9 test su piccole schede finte, mai sulla rete o sulle immagini vere.

## I test

| Test (`test_isic.py`) | Cosa controlla | Esito |
|---|---|---|
| `test_isic_labels_use_the_deepest_known_diagnosis` | l'etichetta viene dal livello più profondo; una diagnosi sconosciuta ferma la conversione | superato |
| `test_isic_converter_fills_the_registry_columns` | modalità, malignità, fonte della diagnosi, fototipo, sesso, licenza per immagine, percorso del file | superato |
| `test_isic_keeps_lesion_and_patient_ids_and_falls_back_to_the_image` | ID di lesione e paziente tenuti; senza ID di lesione l'immagine conta come lesione | superato |
| `test_pad_ufes_images_are_smartphone_photos` | PAD-UFES-20: smartphone, diagnosi per consenso, Brasile | superato |
| `test_isic_reports_where_our_malignancy_differs_from_theirs` | trova la cheratosi attinica "indeterminata" per l'ISIC e maligna per noi | superato |
| `test_manifest_must_match_the_pin_and_the_image_host` | si ferma se la collezione è cambiata o se un'immagine viene da un altro server | superato |
| `test_only_images_with_the_wrong_size_are_downloaded_again` | riscarica solo le immagini mancanti o troncate | superato |
| `test_every_isic_collection_has_an_origin_and_a_registry_builder` | ogni collezione ha centro, paese, DOI e convertitore | superato |
| `test_licence_blocks_added_by_isic_are_not_counted_in_the_size` | i blocchi XMP e IPTC aggiunti dall'ISIC non contano nella dimensione | superato |

La suite intera: **148 test, tutti superati**.

## Cosa resta aperto
- ⚠️ **Versione delle licenze:** l'API scrive "CC-BY" senza versione; abbiamo messo 4.0.
- ⚠️ **Lentigo simplex in `nv`:** 25 immagini, da confermare.
- **DERM12345 senza lesione:** valutazione per paziente in M3.5.
- **PAD-UFES-20, duplicati (deciso il 28/12):** fuori le 13 coppie con due diagnosi, una copia sola delle altre 3; una copia sola anche per le coppie di HIBA e DERM12345. In MSKCC le coppie sono quasi tutte falsi allarmi: prima di togliere qualcosa si guardano. Da applicare quando PAD-UFES-20 fa da test (M3.5).
- **MSKCC Skin Tone:** utile per il fototipo e per l'incertezza su pelle sana o lesioni benigne, non per la classificazione.

## Prossimo passo
**P5c:** BCN20000 da Figshare, con la prova a vuoto prima del download, e poi i suoi duplicati contro i nove registri già controllati.
