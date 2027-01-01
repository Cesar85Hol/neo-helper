# ml/data — provenienza e licenze dei dati

[English](README.md) · **Italiano** · [Español](README_es.md)

I dati **non** stanno nel repository: stanno nella cartella `NEO_DATA_DIR` (predefinita `~/neo-helper-data`), sottocartella `raw/<dataset>/`. Qui si annota da dove viene ogni dataset, con quale licenza, e come si scarica.

Il codice è in `ml/neo/data/`:

| File | Contenuto |
|------|-----------|
| `sources.py` | catalogo: per ogni file indirizzo, dimensione e checksum MD5 |
| `download.py` | download con verifica ed estrazione sicura degli zip |
| `registry.py` | formato del registro dati comune e controlli |
| `ham10000.py` | convertitore di HAM10000 verso il registro |
| `isic2018_test.py` | convertitore del test ufficiale ISIC 2018 |
| `cli.py` | comando `neo-data` |

## Comandi
Dalla cartella `ml/`:

| Scopo | Comando |
|-------|---------|
| Vedere il catalogo e cosa c'è su disco | `uv run neo-data list` |
| **Prova** di download: mostra file e dimensioni, non scarica | `uv run neo-data download ham10000` |
| Download vero | `uv run neo-data download ham10000 --yes` |
| Altri gruppi di file | `uv run neo-data download ham10000 --groups segmentations --yes` |
| Estrarre le immagini e costruire il registro | `uv run neo-data registry ham10000` |
| Cercare immagini duplicate | `uv run neo-data duplicates ham10000` |
| Creare o controllare la divisione per lesione | `uv run neo-data split ham10000` |
| Scaricare i pesi di MONET (prova senza `--yes`) | `uv run neo-data download monet --yes` |
| Dare un punteggio agli artefatti | `uv run neo-data artifacts ham10000` |
| Collezioni dell'ISIC Archive: prova a vuoto, poi download (P5b) | `uv run neo-data isic all` · `uv run neo-data isic hiba --yes` |
| BCN20000: prova a vuoto, poi download e registro (P5c) | `uv run neo-data download bcn20000` · `uv run neo-data download bcn20000 --yes` · `uv run neo-data registry bcn20000` |
| Data card di tutti i registri (P6) | `uv run neo-data datacard` |

Un file già presente con dimensione e checksum giusti non viene riscaricato. Un download che non corrisponde al catalogo viene rifiutato e cancellato.

## Dataset

### HAM10000
- **Cos'è:** 10.015 immagini dermoscopiche di 7.470 lesioni, 7 classi (Tschandl, Rosendahl e Kittler, Scientific Data 2018).
- **Fonte:** Harvard Dataverse, DOI [10.7910/DVN/DBW86T](https://doi.org/10.7910/DVN/DBW86T), versione 4.0 del 2023-02-07.
- **Licenza:** CC BY-NC 4.0 (letta nei termini d'uso del Dataverse l'11 novembre 2026).
- **Come si scarica:** automatico, senza registrazione.

| Gruppo | File | Dimensione |
|--------|------|-----------|
| `core` | `HAM10000_images_part_1.zip` | 1,37 GB |
| `core` | `HAM10000_images_part_2.zip` | 1,40 GB |
| `core` | `HAM10000_metadata.csv` | 0,7 MB |
| `segmentations` | `HAM10000_segmentations_lesion_tschandl.zip` | 10,8 MB |
| `isic2018_test` | `ISIC2018_Task3_Test_Images.zip` | 421 MB |
| `isic2018_test` | `ISIC2018_Task3_Test_GroundTruth.csv` | 0,1 MB |

Il gruppo `isic2018_test` è il test ufficiale della sfida ISIC 2018 (compito 3), pubblicato con le etichette nello stesso Dataverse. Ha un registro suo (`uv run neo-data registry isic2018_test`): 1.511 immagini di 1.222 lesioni. Nella Milestone 3 serve a confermare la scelta del modello, mai ad addestrare.

### Annotazioni di Chanda 2024
- **Cos'è:** criteri dermoscopici localizzati da dermatologi su immagini di HAM10000 (melanomi e nevi), più i dati dello studio con i lettori.
- **Fonte:** Figshare, DOI [10.6084/m9.figshare.23766477](https://doi.org/10.6084/m9.figshare.23766477), versione 9 del 2025-07-14.
- **Licenza:** CC BY 4.0.
- **Come si scarica:** automatico.

| Gruppo | File | Dimensione |
|--------|------|-----------|
| `core` | `annotations_gt.zip`, `metadata_gt.csv`, `README.md` | 12,7 MB |
| `reader_study` | `metadata_phase1–3.csv`, `Source Data.zip`, `Datasets.zip` | 5,5 MB |

### BCN20000 (pacchetto P5c)
- **Cos'è:** immagini dermoscopiche dell'Hospital Clínic di Barcellona, 2010–2016, scelte apposta difficili (unghie, mucose, lesioni grandi o poco pigmentate) (Hernández-Pérez et al., Scientific Data 2024).
- **Fonte:** Figshare, DOI [10.6084/m9.figshare.24140028](https://doi.org/10.6084/m9.figshare.24140028), versione 1 del 2024-09-19.
- **Licenza:** CC BY 4.0, letta sulla pagina di Figshare il 2026-12-28 (l'API di Figshare lascia vuota la licenza). Le stesse immagini sull'ISIC Archive sono CC BY-NC: vanno scaricate da Figshare.
- **Come scaricarlo:** automatico.

| Gruppo | File | Dimensione |
|--------|------|------------|
| `core` | `BCN_20k_train.zip` (12.413 immagini con diagnosi) | 6,37 GB |
| `core` | `bcn_20k_train.csv`, `bcn_20k_test.csv` | 1,4 MB |
| `test` | `BCN_20k_test.zip` (6.533 immagini, senza diagnosi pubblica) | 3,33 GB |

Si usa solo il gruppo `core`: le immagini di test non hanno diagnosi, quindi non servono a misurare l'accuratezza.

### MONET (pesi del modello)
- **Cos'è:** CLIP ViT-L/14 addestrato su immagini e testi di dermatologia (Kim et al., Nature Medicine 2024); serve a dare un punteggio ai concetti.
- **Fonte:** Hugging Face `suinleelab/monet` (prima `chanwkim/monet`), revisione `1d1efd0` dell'11 aprile 2024.
- **Licenza:** CC BY-NC-SA 4.0 (repository GitHub); la scheda del modello esclude qualsiasi uso in produzione.
- **Dimensione e posto:** 1,71 GB, in `weights/monet/`.

### Scaricati a mano (accesso con registrazione)
| Dataset | File in `raw/` | Licenza | Vincoli |
|---------|----------------|---------|---------|
| **DDI** (Stanford) | `ddi/ddidiversedermatologyimages.zip` (226 MB) | Stanford Research Use Agreement | Solo ricerca personale non commerciale; non si può pubblicare né condividere nulla del dataset (immagini comprese), né il link di download; vietati i lavori derivati; vietato tentare di reidentificare le persone; ogni utente si registra da sé; Stanford può chiedere di cancellare ogni copia. Accordo letto per intero il 2026-12-26 |
| **DDI-2** (Stanford) | `ddi2/DDI2_ Diverse Dermatology Images- 2_files.zip` (658 MB) e i due file CSV | Stanford DDI-2 Research Use Agreement | Stesse condizioni di DDI (ricerca personale non commerciale, niente pubblicato o condiviso, niente lavori derivati, niente reidentificazione). Accordo letto per intero il 2026-12-31 |
| **Derm7pt** | `derm7pt/release_v0.zip` (152 MB) | CC BY-NC-ND 4.0 | Solo uso accademico non commerciale; immagini non ridistribuite; tutti i diritti restano al dott. Giuseppe Argenziano |

Convertitori dal pacchetto P5a: `neo-data registry ddi` e `neo-data registry derm7pt`. Sono entrambi **test set esterni**: non si usano mai per addestrare o tarare. Le immagini di DDI non compaiono mai in documenti o dashboard (solo numeri), perché l'accordo vieta di pubblicare qualsiasi parte del dataset.

Il pacchetto P5d aggiunge `neo-data registry ddi2`: DDI-2 è un test set esterno con le stesse regole di DDI (nessuna immagine in documenti o dashboard). Il convertitore controlla ogni immagine con l'MD5 della lista dei file di DDI-2.

### Collezioni dell'ISIC Archive (pacchetto P5b)
Scaricate con `neo-data isic <chiave>` dall'API pubblica dell'ISIC Archive, un JPEG per immagine. Ogni collezione è fissata in `neo/data/isic.py` (numero di immagini, dimensione totale, impronta dell'elenco delle immagini, letti il 2026-12-27): il comando si ferma se la collezione è cambiata. Ogni immagine è controllata con l'MD5 del server e con la dimensione senza i blocchi di licenza (XMP e IPTC, circa 3,2 kB) che l'ISIC aggiunge ai file serviti.

| Chiave | Collezione (id ISIC) | Immagini | Dimensione | Licenza | Note |
|--------|----------------------|----------|------------|---------|------|
| `hiba` | HIBA Skin Lesions, Buenos Aires (175) | 1.635 | 545 MB | CC BY | DOI 10.34970/559884; la collezione 176 ha le stesse immagini, la 251 (DOI 10.34970/587329) un sottoinsieme di 1.616 |
| `pad_ufes_20` | PAD-UFES-20, Brasile (406) | 2.298 | 230 MB | CC BY | foto da smartphone; descrittore dei dati 10.1016/j.dib.2020.106221 |
| `bald` | BALD, lesioni acrali (410) | 666 | 12 MB | CC BY-NC | senza ID di lesione o paziente; metadati in più su github.com/kittler/BALD |
| `chile_sk` | Cheratosi seborroiche clonali, Cile (534) | 150 | 36 MB | CC BY | tutte con istologia |
| `derm12345` | DERM12345, Turchia (399) | 12.345 | 1,86 GB | CC BY | Sci Data 2024; ID paziente, senza ID lesione |
| `mskcc_skin_tone` | MSKCC Skin Tone Labeling (413) | 4.879 | 5,85 GB | CC BY | 64 pazienti, tutte benigne senza diagnosi: solo per il fototipo |

Ogni collezione ha il suo registro: `neo-data registry hiba` (e così via). Sono **test set esterni**, come DDI e Derm7pt.

## Il registro dati
Un file CSV per dataset in `registry/`, una riga per immagine, **le stesse colonne per tutti**. Tutto ciò che viene dopo (EDA, divisioni, vettori, valutazione per sottogruppo) legge solo il registro.

| Colonna | Significato |
|---------|-------------|
| `uid` | identificativo unico: `<source>/<image_id>` |
| `source` | dataset, per esempio `ham10000` |
| `image_id` | identificativo dato dagli autori |
| `file` | percorso dell'immagine, relativo a `NEO_DATA_DIR` |
| `modality` | `dermoscopic`, `clinical` o `smartphone` |
| `diagnosis` | etichetta nel vocabolario comune (sotto) |
| `diagnosis_original` | etichetta come scritta nella fonte |
| `malignant` | vero o falso, derivato da `diagnosis`; vuoto per `other` |
| `label_source` | `histology`, `follow_up`, `consensus`, `confocal`, `single_expert`, `unknown` |
| `lesion_id`, `patient_id` | stessa lesione, stesso paziente |
| `centre`, `country` | centro di acquisizione e paese |
| `age`, `sex`, `site` | età, sesso, sede anatomica |
| `fitzpatrick`, `fitzpatrick_method` | fototipo 1–6 (o un gruppo come `3-4` quando la fonte dà gruppi) e come è stato stabilito |
| `ethnicity_self_reported` | etnia dichiarata, mai dedotta |
| `artifacts` | artefatti trovati dal controllo (penna, righello…) |
| `license`, `license_url`, `source_doi` | licenza e fonte **per immagine** |

**Vocabolario delle diagnosi**: le 7 classi di HAM10000, `akiec`, `bcc`, `bkl`, `df`, `mel`, `nv`, `vasc`; dal pacchetto P5a anche `scc` (carcinoma squamocellulare invasivo e cheratoacantoma; quello in situ resta in `akiec`), `other_malignant`, `other_benign` e `other` (malignità non indicata dalla fonte). L'etichetta esatta della fonte è sempre in `diagnosis_original`.

**Maligne per il punteggio di malignità:** `mel`, `bcc`, `akiec`, `scc`, `other_malignant`. `akiec` (cheratosi attiniche e carcinoma intraepiteliale) è contata come maligna, come in Tschandl 2020 (deciso il 2026-11-17).

**Cosa manca in HAM10000:** identificativo del paziente, fototipo, etnia. Le colonne restano vuote.

**DDI** (656 foto cliniche, tutte con istologia): fototipo in tre gruppi (`1-2`, `3-4`, `5-6`); nei metadati pubblici mancano paziente, lesione, età, sesso e sede, quindi ogni immagine conta come una lesione a sé. **Derm7pt** (1.011 casi, 2.013 immagini): un'immagine clinica e una dermoscopica per caso, con il caso come lesione (9 casi hanno solo la dermoscopica); `label_source` è `histology` per le lesioni asportate, altrimenti `follow_up` o `unknown`; i criteri della lista a 7 punti sono in `registry/derm7pt_criteria.csv`.

**Collezioni ISIC**: l'etichetta viene dal livello più profondo della gerarchia diagnostica ISIC (`diagnosis_3`, altrimenti `diagnosis_2`, altrimenti solo benigno o maligno → `other_benign` / `other_malignant`). Le cheratosi attiniche sono "indeterminate" per l'ISIC e maligne per noi (`akiec`), quindi i conteggi delle immagini maligne differiscono. `lesion_id` e `patient_id` vengono dall'ISIC quando ci sono; senza ID di lesione ogni immagine conta come una lesione. La divisione resta per lesione (deciso il 2026-12-27). `modality` è `smartphone` per PAD-UFES-20.

**BCN20000** (12.413 immagini, 3.576 lesioni): le 8 classi passano direttamente alle etichette comuni (`AK` → `akiec`, `SCC` → `scc`). Il paper dice che ogni tumore maligno è confermato dall'istologia, quindi `label_source` è `histology` per MEL, BCC e SCC e `unknown` per le altre. Non è detto se `SCC` comprenda il carcinoma in situ.

**DDI-2** (665 foto cliniche di 550 pazienti che si dichiarano asiatici, tutte con istologia): etichette da `diagnosis_general`; il carcinoma spinocellulare in situ va in `akiec`, l'invasivo in `scc`; la cheratosi attinica va in `akiec` anche se DDI-2 la chiama benigna. Si tiene l'ID del paziente, ogni foto conta come una lesione a sé. Fototipo come scritto (`3`, o `3-4` quando ne sono scritti due); `ethnicity_self_reported` è l'origine descritta dal paziente, o `Asian` quando manca.

## Data card (pacchetto P6)

`neo-data datacard` conta, dai registri, che cosa contiene ogni dataset: immagini, lesioni, pazienti, modalità, diagnosi e come sono confermate, fototipi di Fitzpatrick e come sono stati valutati, sesso, età, sedi, centri, paesi, licenze e DOI. I valori che la fonte non dà sono contati come `unknown`, mai indovinati. Scrive `registry/data_card.json` (una scheda completa per registro) e `registry/data_card.csv` (riassunto) in `NEO_DATA_DIR`; non legge nessuna immagine. La scheda commentata è in [`docs/25_data_card_M2.md`](../../docs/25_data_card_M2.md), e la dashboard della M2 ne mostra un esempio nella scheda Dati.
