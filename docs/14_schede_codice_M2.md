# 14 — Schede del codice della Milestone 2

> Una scheda per ogni file di codice scritto finora (pacchetti P1–P3 e prima parte di P4), in italiano e in parole semplici, pensata per essere **ascoltata** con NotebookLM.
> Aggiornata al 16 dicembre 2026, con P4d: le teste più ricche (`probes`), il comando `neo-heads` (`head_study`), i tasselli dei vision transformer e il confronto appaiato. Il codice vero è in inglese, in `ml/neo/`; la mappa visiva di come i file si collegano è nella vista "Codice" della [dashboard della M2](dashboard/neo_helper_M2.html).

## Come leggere queste schede
Ogni scheda risponde alle stesse domande:
- **A cosa serve** il file;
- **cosa entra e cosa esce**;
- **le funzioni principali**, spiegate a parole;
- **con chi parla**, cioè quali altri file usa e da quali è usato;
- **quali test lo proteggono**;
- **come provarlo** da soli.

Qualche parola che torna spesso:
- **Modulo:** un file di codice Python. Per esempio `split.py` è il modulo della divisione.
- **Funzione:** un pezzo di codice con un nome, che riceve qualcosa e restituisce qualcosa. Per esempio `split_by_lesion` riceve il registro e restituisce la divisione.
- **Test:** un piccolo programma che controlla in automatico che una funzione faccia quello che deve. Se qualcuno rompe la funzione, il test fallisce e lo dice.
- **Commit:** una fotografia salvata del progetto, con una frase che dice cosa è cambiato.
- **Ramo e pull request:** un ramo è una copia del progetto su cui si lavora senza toccare la versione principale; la pull request è la richiesta di unire il ramo alla versione principale, che Cesar legge e approva.

## Il quadro d'insieme
Il codice è organizzato a strati, come una casa.

- **Le fondamenta** non dipendono da nessun altro file: dicono dove stanno i dati (`paths`), su quale processore si calcola (`device`), quali file scaricare (`sources`), come si divide il dataset (`split`), come si misura il bordo nero (`artifacts`), come si disegnano i grafici (`plots`).
- **Il piano di mezzo** usa le fondamenta: scaricare e verificare (`download`), il registro dati (`registry`), i duplicati (`duplicates`), i punteggi di MONET (`concepts`), il controllo dell'ambiente (`check`).
- **Accanto alla casa, da P4c,** c'è un piccolo ambiente separato per TensorFlow (`ml/tf/`): calcola i vettori di Derm Foundation e li lascia nella cartella dei dati, dove il resto del codice li trova.
- **Il piano alto** mette insieme i pezzi per un dataset preciso: `ham10000`.
- **Il tetto** sono i comandi: `neo-data` (`cli`) per i dati, `neo-baseline` (`baseline`) per le linee di base e `neo-heads` (`head_study`) per il confronto tra teste e `neo-timing` (`cpu_timing`) per i tempi su processore. Sono la porta d'ingresso. Quando si scrive `neo-data split ham10000`, è `cli` che chiama il modulo della divisione.

Il percorso dei dati è sempre lo stesso: **scaricare → costruire il registro → cercare i duplicati → dividere per lesione → controllare gli artefatti → guardare i dati nel notebook → calcolare i vettori → addestrare la testa e misurarla**.

---

## Fondamenta

### `neo/paths.py` — dove stanno i dati
- **A cosa serve:** dice a tutto il resto del codice dove si trovano dati, pesi dei modelli e vettori. Tutto sta in una cartella **fuori dal progetto**, così non finisce né su GitHub né su iCloud.
- **Entra / esce:** legge la variabile d'ambiente `NEO_DATA_DIR`; se non c'è, usa `~/neo-helper-data`. Restituisce i percorsi delle cinque sottocartelle: `raw` (dataset scaricati), `registry` (registro e risultati), `weights` (pesi), `embeddings` (vettori), `mlruns` (esperimenti).
- **Funzioni:** `data_dir` restituisce la cartella principale; `subdir` restituisce una sottocartella e, se richiesto, la crea. Se si chiede una sottocartella che non esiste nell'elenco, dà errore: così un errore di battitura non crea cartelle a caso.
- **Con chi parla:** quasi tutti i moduli lo usano.
- **Test:** quattro test in `test_environment.py` (cartella predefinita, cartella dalla variabile, creazione solo su richiesta, nome sconosciuto rifiutato).

### `neo/device.py` — dove si fanno i calcoli
- **A cosa serve:** sceglie il "motore" per i calcoli: la grafica del Mac (si chiama MPS), una scheda NVIDIA (CUDA) o il processore normale (CPU). Lo stesso codice deve girare sul Mac, su un computer in cloud e su un portatile senza grafica, come in un centro con poche risorse (RQ6).
- **Funzioni:** `available_devices` elenca i motori presenti, dal migliore; `select_device` restituisce quello richiesto, oppure il migliore se si chiede "auto".
- **Una scelta importante:** se si chiede un motore che non c'è, il codice **dà errore invece di ripiegare in silenzio** sulla CPU. Così non si scopre dopo ore che un calcolo è andato lento per sbaglio.
- **Test:** cinque test in `test_environment.py`, più quello che controlla che CPU e grafica diano gli stessi vettori.

### `neo/data/sources.py` — il catalogo
- **A cosa serve:** è l'elenco di tutto ciò che si può scaricare. Per ogni dataset o modello: titolo, licenza, DOI, versione e, per ogni file, indirizzo, dimensione e **impronta digitale** (il checksum).
- **Perché le impronte sono scritte qui:** sono state lette dagli archivi una volta e fissate. Un file scaricato è accettato solo se la sua impronta coincide: così tutti lavorano esattamente sugli stessi file.
- **Contenuto oggi:** HAM10000 (dal Dataverse di Harvard), annotazioni di Chanda (da Figshare), pesi di MONET e dei backbone di P4 (da Hugging Face, versione fissata). Da P4c anche **Derm Foundation** di Google (quattro file, 1,53 GB, in formato TensorFlow) e il file di **TabPFN-2.5** (43 MB). Da P5c anche **BCN20000** da Figshare (CC BY 4.0). I file sono divisi in gruppi: "core" è quello essenziale, gli altri (maschere, test ISIC 2018, studio con i lettori) si scaricano su richiesta.
- **Test:** `test_data.py` controlla che ogni voce sia completa e che senza opzioni si scarichi solo il gruppo essenziale.

### `neo/data/split.py` — la divisione per lesione
- **A cosa serve:** divide le lesioni in tre parti: 70% per addestrare, 15% per scegliere (validazione), 15% per l'esame finale (test). Tutte le immagini della stessa lesione stanno dalla stessa parte.
- **Funzioni:**
  - `split_by_lesion` fa la divisione, **stratificata** per diagnosi (ogni parte ha le stesse proporzioni di classi), con seme 2026, cioè sempre uguale;
  - `check` verifica le regole: ogni immagine una volta sola, nessuna lesione in due parti, tutte le classi in ogni parte;
  - `save` salva la divisione nel progetto e **rifiuta di sovrascriverne una già pubblicata**;
  - `load` la rilegge; `summary` fa la tabella dei conteggi.
- **Esce:** `ml/splits/ham10000_lesion_v1.csv`, l'unico file di dati salvato su GitHub.
- **Test:** nove test in `test_split_and_duplicates.py`, compreso uno che sposta a mano una lesione e verifica che il controllo se ne accorga.

### `neo/data/artifacts.py` — il bordo nero, misurato sui pixel
- **A cosa serve:** trova le immagini con il cerchio nero del dermatoscopio. Lo fa contando i pixel scuri nei quattro angoli dell'immagine: un pixel è "scuro" sotto 50 su 255, e l'immagine ha il bordo se gli angoli sono scuri per più del 5%.
- **Perché sui pixel e non con MONET:** MONET confondeva il bordo nero con le lesioni scure. Contare i pixel negli angoli invece non si confonde, perché la lesione sta al centro.
- **Funzioni:** `dark_corner_share` misura un'immagine; `dark_corner_shares` ne misura molte in parallelo.
- **Test:** cinque test in `test_artifacts.py`, su immagini disegnate apposta, tra cui una lesione nera al centro che non deve contare come bordo.

### `neo/plots.py` — i grafici
- **A cosa serve:** disegna i grafici dell'EDA tutti con lo stesso stile, con colori scelti e verificati perché si distinguano anche per chi è daltonico.
- **Funzioni:** `bar_counts` (barre di conteggi), `bar_shares` (barre di percentuali), `stacked_share` (barre impilate al 100%), `save` (salva in SVG e PNG).
- **Un dettaglio recente:** i file SVG ora si salvano senza data e con identificativi fissi. Prima, rieseguendo il notebook, i file risultavano "modificati" anche se il disegno era identico.
- **Test:** quattro test in `test_split_and_duplicates.py`, compreso quello che salva lo stesso grafico due volte e controlla che i file siano identici.

## Piano di mezzo

### `neo/data/download.py` — scaricare e verificare
- **A cosa serve:** scarica i file del catalogo e controlla che siano integri.
- **Come funziona, passo per passo:**
  1. se il file c'è già con la dimensione e l'impronta giuste, non lo riscarica;
  2. altrimenti lo scarica in un file temporaneo che finisce con `.part`;
  3. mentre scarica calcola l'impronta;
  4. solo se dimensione e impronta coincidono, rinomina il file con il nome vero; se no, lo cancella e dà errore.
  
  Così un download interrotto non sembra mai completo.
- **Tre tipi di impronta:** MD5 (Dataverse e Figshare), SHA-256 (pesi su Hugging Face) e impronta git (file piccoli su Hugging Face).
- **Modelli con accesso controllato (P4c):** alcuni modelli su Hugging Face si scaricano solo dopo aver accettato le condizioni, come Derm Foundation. Per questi il programma usa il **token** salvato sul Mac con `hf auth login`. Il token non passa mai dalla chat né dal codice. Viene mandato **solo** a huggingface.co, e non viene inoltrato se il server rimanda a un altro indirizzo.
- **Sotto-cartelle:** un modello TensorFlow tiene i pesi in una cartella `variables/`; il programma la crea da solo.
- **Estrazione sicura degli zip:** prima di estrarre controlla ogni percorso dentro lo zip; se uno provasse a scrivere fuori dalla cartella di destinazione, l'estrazione si ferma. È una protezione standard per file presi da internet.
- **Funzioni:** `download_file`, `is_complete`, `checksum_matches`, `extract_zip`, `free_space` (spazio libero sul disco), `human_size` (scrive "1,37 GB" invece di un numero lunghissimo).
- **Test:** otto test in `test_data.py`, tra cui un file corrotto che deve essere rifiutato, uno zip "malevolo" che deve essere bloccato e, da P4c, il download in una sotto-cartella e il token mandato solo a huggingface.co (anche un indirizzo truccato come `huggingface.co.example.com` non lo riceve).

### `neo/data/registry.py` — il registro dati
- **A cosa serve:** definisce il **registro**, la tabella comune a tutti i dataset: una riga per immagine e sempre le stesse 23 colonne. Tutto ciò che viene dopo legge solo il registro, quindi aggiungere un dataset vuol dire solo scrivere un convertitore.
- **Le colonne più importanti:** identificativo, file dell'immagine, modalità (dermoscopica, clinica, smartphone), diagnosi, se è maligna, da cosa viene la diagnosi (istologia, follow-up...), lesione, paziente, centro, paese, età, sesso, sede, fototipo e come è stato stabilito, etnia dichiarata, artefatti, e soprattutto **licenza e fonte per ogni immagine**.
- **Il vocabolario comune:** le 7 classi di HAM10000. Sono maligne `mel`, `bcc` e `akiec` (decisione del 17 novembre). Da P5a si aggiungono quattro etichette per i dataset esterni: `scc` (carcinoma squamocellulare invasivo e cheratoacantoma), `other_malignant`, `other_benign` e `other`, quando la fonte non dice se la lesione è maligna. Sono maligne anche `scc` e `other_malignant`. Il fototipo può essere un gruppo, come `3-4`, perché DDI lo dà così.
- **Una correzione (P5a):** `load` senza nome di dataset ora legge solo i registri veri e salta le tabelle accessorie della stessa cartella, come quella dei duplicati.
- **Funzioni:** `validate` controlla tutto e **elenca ogni problema trovato**, non solo il primo: colonne sbagliate, campi obbligatori vuoti, doppioni, diagnosi sconosciute, colonna "maligna" incoerente con la diagnosi, immagini mancanti su disco. `save` salva solo un registro valido; `load` rilegge uno o tutti i registri.
- **Test:** tre test in `test_data.py`.

### `neo/data/duplicates.py` — i duplicati
- **A cosa serve:** cerca immagini uguali o quasi. Se due immagini quasi identiche appartenessero a lesioni diverse, una potrebbe finire nell'addestramento e l'altra nel test: il modello verrebbe interrogato su qualcosa che ha già visto.
- **Come funziona:** ogni immagine diventa una miniatura a colori di 32 per 32 pixel; due immagini sono una coppia se le miniature differiscono, in media, di meno di 3 livelli su 255. In più confronta l'impronta dei file per trovare i doppioni esatti.
- **Una lezione:** il primo metodo, un'impronta più grossolana in bianco e nero, segnalava migliaia di coppie sbagliate, perché le dermoscopie si somigliano tutte. Lo abbiamo scartato.
- **Funzioni:** `find_pairs` trova le coppie; `summarise` le conta per tipo.
- **Test:** un test in `test_split_and_duplicates.py` con quattro immagini finte: una originale, una copia esatta, una risalvata con una minima differenza, una diversa.

### `neo/concepts.py` — i punteggi di MONET
- **A cosa serve:** usa MONET, un modello che mette immagini e frasi nello stesso spazio, per dare a ogni immagine un punteggio per un concetto descritto a parole, per esempio "peli" o "righello".
- **Come funziona il punteggio** (è la formula degli autori di MONET):
  1. confronta l'immagine con frasi che nominano il concetto, come "questa è un'immagine della pelle con un righello";
  2. la confronta anche con le stesse frasi senza il concetto, "questa è un'immagine della pelle";
  3. trasforma le due somiglianze in un numero tra 0 e 1 e fa la media su tre modi di formulare la frase.
- **Un risparmio di tempo:** i vettori delle immagini si calcolano una volta sola (11,5 minuti per HAM10000 sul Mac) e si salvano; le volte dopo si rileggono, ma solo se le immagini sono esattamente le stesse.
- **Il limite trovato:** sulle dermoscopie MONET funziona per i peli, non per penna, righello, adesivo, bordo nero e bolle, perché confonde il colore della lesione con l'artefatto.
- **Test:** sei test in `test_concepts.py`, su vettori costruiti a mano, senza caricare il modello vero.

### `neo/backbones.py` — i backbone congelati (P4)
- **A cosa serve:** carica i modelli già addestrati che trasformano un'immagine in un vettore di numeri: ResNet-50, ViT-B/16, DINOv2 ViT-L/14 e, da P4b, PanDerm ViT-L/16. Sono **congelati**: i loro pesi non cambiano mai. Dalle nostre immagini imparerà solo la "testa", un piccolo strato finale.
- **Da dove vengono i pesi:** sempre dai file scaricati e verificati con `neo-data download`, mai da una cartella automatica. Così si sa esattamente quale file è stato usato.
- **La stessa immagine per tutti:** il lato corto portato a 224 pixel e un ritaglio centrale di 224 per 224. Cambia solo la normalizzazione dei colori, perché ogni modello si aspetta i colori con cui è stato addestrato.
- **Due famiglie di modelli:**
  - **ResNet-50** è una rete convoluzionale: guarda l'immagine con piccoli filtri, in quattro stadi (3, 4, 6 e 3 blocchi), rimpicciolendola da 56 a 7 pixel per lato; alla fine fa una media e ottiene 2.048 numeri.
  - **ViT-B/16 e DINOv2** sono vision transformer: tagliano l'immagine in tasselli (196 di 16 pixel, o 256 di 14 pixel), li fanno "parlare" tra loro in 12 o 24 blocchi di attenzione, e riassumono tutto in un vettore di 768 o 1.024 numeri.
- **Funzioni:** `build` costruisce il modello senza classificatore e lo blocca; `preprocess` prepara l'immagine; `describe` restituisce i numeri dell'architettura (dimensione del vettore, blocchi, tasselli, parametri), che finiscono anche nella dashboard; `embed_images` trasforma un elenco di immagini in vettori, a gruppi di 32; `cached_vectors` calcola i vettori di tutto il registro una volta sola e li salva in `embeddings/`, accanto all'elenco delle immagini. La volta dopo li rilegge, ma solo se l'elenco è identico.
- **Due modi di caricare i pesi:** per i tre modelli liberi timm legge da solo il file `model.safetensors`. Per PanDerm il file è quello degli autori, con nomi diversi: lo traduce il modulo `panderm.py`, nella scheda qui sotto.
- **Quanto ci vuole:** sulla GPU del Mac, per 10.015 immagini, 75 secondi con ResNet-50, due minuti e mezzo con ViT-B/16, 11 minuti con DINOv2, 8 minuti e mezzo con PanDerm.
- **I tasselli (P4d):** per i vision transformer `embed_tokens` salva anche il token di classe insieme alla media dei tasselli (2 × 1.024 numeri), e su richiesta **tutti** i tasselli di ogni immagine in mezza precisione: 197 per PanDerm, 257 per DINOv2. Sono circa 4 e 5 GB. `cached_tokens` li calcola una volta sola, `load_tokens` li apre dal disco senza leggerli tutti in memoria. La ResNet non ha tasselli: se glieli si chiede, si ferma con un messaggio chiaro.
- **Backbone esterni (P4c):** Derm Foundation è un modello TensorFlow e non gira in questo ambiente. È registrato come **backbone esterno**: i suoi vettori li calcola uno script a parte (scheda `ml/tf/embed_derm_foundation.py`) e li salva nello stesso formato. Qui `cached_vectors` li legge come quelli degli altri; se mancano, si ferma e dice quale comando lanciare. `all_keys` elenca tutti i backbone, interni ed esterni, ed è quello che usa `neo-heads`.
- **L'avanzamento:** durante i calcoli lunghi stampa una riga come `[ 42%] 4200 / 10015 images, about 3 min left`.
- **Un dato che fa capire il metodo:** DINOv2 ha circa 303 milioni di pesi congelati, mentre la testa ne ha 7.175. Si addestra circa un peso ogni 42.000.
- **Test:** quindici test in `test_backbones.py`: dimensione dei vettori e numero di parametri, tasselli e blocchi, i quattro stadi della ResNet, il congelamento, il ritaglio a 224, il messaggio se mancano i pesi, che i pesi veri sostituiscano davvero quelli casuali, che i vettori escano nello stesso ordine delle immagini, e che quelli salvati si riusino solo per le stesse immagini. Con PanDerm i test diventano diciassette, perché due sono ripetuti per ogni backbone. P4d ne aggiunge tre: il token di classe salvato con la media è identico al vettore delle baseline, i tasselli si salvano e si riusano, e la ResNet rifiuta di dare tasselli. P4c ne aggiunge altri tre: un backbone esterno senza vettori spiega come ottenerli, i suoi vettori salvati si leggono come gli altri, e lo script di Derm Foundation ritaglia proprio il quadrato centrale.

### `neo/panderm.py` — tradurre PanDerm per timm (P4b)
- **A cosa serve:** PanDerm è un ViT-Large addestrato su più di 2 milioni di immagini di pelle. Gli autori pubblicano i pesi e il loro codice, ma il codice ha una licenza "senza modifiche" (CC BY-NC-ND): non possiamo copiarlo nel progetto. Allora prendiamo il ViT-L/16 di timm, che ha gli stessi strati con altri nomi, e ci versiamo dentro i pesi di PanDerm.
- **Le tre differenze da tradurre:**
  - **il bias dell'attenzione:** PanDerm ha un bias per le domande (q) e uno per i valori (v), nessuno per le chiavi; timm ne ha uno solo per tutti e tre. Si mettono in fila: q, poi zeri, poi v;
  - **la layer scale:** in ogni blocco PanDerm moltiplica le due uscite per dei fattori imparati, `gamma_1` e `gamma_2`; in timm si chiamano `ls1.gamma` e `ls2.gamma`, e vanno accesi con un'opzione;
  - **le posizioni dei tasselli:** PanDerm non le impara, le calcola con una formula di seni e coseni. Nel file ci sono già; se mancassero, il modulo le calcola allo stesso modo.
- **La regola più importante:** ogni peso del modello deve arrivare dal file. Se ne manca uno, o ha la forma sbagliata, il caricamento si ferma con un errore. Un peso lasciato a caso darebbe vettori sbagliati che sembrano normali. Il codice degli autori non fa questo controllo.
- **Cosa resta fuori:** 92 voci del file servono solo al pre-addestramento (il "decoder" che ricostruisce i pezzi nascosti dell'immagine). Il modulo le elenca e le lascia da parte, come fanno gli autori.
- **La prova che funziona:** abbiamo dato le stesse immagini al modello degli autori e al nostro. I vettori coincidono: la differenza più grande è 5 milionesimi, su numeri grandi circa 0,36. È solo arrotondamento.
- **Sicurezza:** il file `.pth` si apre in modalità "solo pesi", che non può eseguire codice. Gli autori non pubblicano un'impronta: quella nel catalogo è la nostra, presa il giorno del download. Garantisce che tutti usino lo stesso file, non che sia l'originale.
- **Test:** sette test in `test_panderm.py`, su un ViT piccolo scritto "alla PanDerm": i pesi tornano identici, il bias è q-zeri-v, se manca un peso o la forma è sbagliata si ferma, le posizioni hanno la forma giusta, quelle mancanti vengono calcolate, e nel file vero le posizioni sono proprio la formula.

### `neo/metrics.py` — le metriche (P4)
- **A cosa serve:** misura quanto è bravo un modello, con due domande. Prima: quale delle 7 diagnosi? Seconda: maligna o benigna?
- **Le misure, a parole:**
  - **accuratezza bilanciata:** per ogni diagnosi si guarda la percentuale di risposte giuste, poi si fa la media. Così i nevi, che sono due immagini su tre, non coprono le classi rare. Tirando a caso si otterrebbe un settimo, circa 0,14;
  - **AUC:** la probabilità che, prendendo a caso una lesione maligna e una benigna, il modello dia il punteggio più alto alla maligna. 0,5 è una moneta, 1 è perfetto;
  - **punteggio di malignità:** la somma delle probabilità delle tre classi maligne, cioè cheratosi attinica, carcinoma basocellulare e melanoma;
  - **specificità a sensibilità fissata:** se vogliamo trovare 95 tumori su 100, quanti benigni su 100 risparmiamo da un controllo inutile. È il numero più vicino all'uso clinico;
  - **AUC parziale:** l'area della curva solo nella zona in cui si trovano almeno 80 tumori su 100, come nella sfida ISIC 2024. Il massimo è 0,2.
- **Gli intervalli di confidenza:** ogni numero ha un intervallo al 95%, calcolato con il bootstrap: si rifà la misura mille volte su un campione rimescolato. Il rimescolamento estrae **lesioni intere**, perché due foto della stessa lesione non sono due prove indipendenti.
- **Funzioni:** `malignancy_score`, `specificity_at_sensitivity`, `partial_auc`, `point_metrics` (tutte le misure in una volta), `bootstrap` ed `evaluate` (le misure con i loro intervalli).
- **Il confronto appaiato (P4d):** `paired_difference` confronta due modelli sulle **stesse** immagini. A ogni rimescolamento estrae le stesse lesioni per tutti e due, e calcola la differenza. Restituisce la differenza, il suo intervallo e la quota di rimescolamenti in cui il primo modello è avanti. È più preciso che confrontare due intervalli separati, perché le immagini difficili sono difficili per entrambi.
- **Test:** sei test in `test_baseline.py`, su esempi calcolati a mano: per esempio un modello perfetto deve avere 1 dappertutto, e uno casuale un'AUC parziale di 0,02.

### `neo/heads.py` — la testa lineare (P4)
- **A cosa serve:** è la parte che impara. Riceve i vettori del backbone e impara a riconoscere le 7 diagnosi.
- **Com'è fatta:** due passaggi. Prima ogni numero del vettore viene **standardizzato**, cioè portato a media zero e dispersione uno, usando solo le immagini di addestramento. Poi una **regressione logistica**, il classificatore più semplice: un peso per ogni numero del vettore e per ogni classe. Le classi sono **bilanciate**: le rare, come i dermatofibromi, contano quanto i nevi.
- **La scelta di C:** C dice quanto lasciare liberi i pesi. Un C piccolo li tiene vicini a zero e il modello è più prudente. Si provano otto valori, da 0,0001 a 1, con una validazione incrociata a 5 parti **per lesione**, dentro il solo addestramento. La validazione resta intatta fino alla misura finale.
- **Una lezione imparata:** nella prima prova il valore scelto era il più piccolo della griglia, cioè sul bordo. Vuol dire che il migliore poteva stare fuori. Ora la griglia è più larga e il programma avvisa se la scelta cade di nuovo sul bordo.
- **Test:** due test: la testa impara classi ben separate, e nessuna lesione finisce in due parti della validazione incrociata.

### `neo/probes.py` — il catalogo delle teste (P4d)
- **A cosa serve:** sopra lo stesso vettore congelato si possono mettere teste diverse. Questo file le raccoglie tutte, ognuna con le impostazioni da provare.
- **Le teste:**
  - la regressione logistica di prima;
  - la logistica con *logit adjustment*, che sposta i punteggi a favore delle classi rare invece di pesarle;
  - una piccola rete (MLP) con uno strato nascosto e dropout forte;
  - il kNN, cioè i casi più simili che votano;
  - i prototipi, un caso medio per classe;
  - la SVM con un confine curvo;
  - il boosting di piccoli alberi;
  - la **testa ad attenzione**, in due versioni;
  - da P4c, **TabPFN-2.5**: un modello già addestrato su milioni di tabelle inventate. Non impara nulla dalle nostre immagini: riceve tutte le righe di addestramento come contesto e predice le nuove in un solo passaggio. Legge al massimo 2.000 numeri per riga e usa il file scaricato dal catalogo, senza mai andare su internet. Licenza solo per ricerca non commerciale.
- **Come si scelgono le impostazioni:** la funzione `tune` prova ogni combinazione con 5 fold per lesione, dentro il solo addestramento. Tiene quella con la **log-loss bilanciata** più bassa: una misura che premia la risposta giusta e le probabilità oneste, con peso uguale per ogni classe. Ogni testa ha lo stesso budget, al massimo 24 combinazioni. Dopo ogni fold chiama una funzione che stampa l'avanzamento. Alla fine riaddestra la testa scelta su tutto l'addestramento.
- **La testa ad attenzione:** non legge un solo vettore ma tutti i tasselli dell'immagine.
  - Impara alcune "domande", e ognuna dà un peso a ogni tassello: decide dove guardare.
  - La media pesata dei tasselli passa per una proiezione e poi per un classificatore lineare.
  - Il metodo viene da un articolo dell'ICLR 2026, *Efficient Probing*.
  - La versione regolarizzata usa più dropout, sceglie quante epoche allenarsi e alla fine fa la media di tre reti.
  - Può anche restituire le **mappe di attenzione**, cioè dove ha guardato su ogni immagine.
- **`TokenSet`:** i tasselli di tutte le immagini, circa 4 GB, stanno una volta sola nella memoria della GPU. Selezionare le immagini di un fold non copia niente: cambia solo l'elenco delle posizioni.
- **Con chi parla:** usa `heads` per le costanti comuni e `device` per la GPU; è usato da `head_study`.
- **Test:** ventisei test in `test_probes.py`, tutti su dati inventati:
  - ogni testa impara classi ben separate;
  - tutte hanno lo stesso budget;
  - la log-loss bilanciata su un esempio fatto a mano;
  - il kNN con un solo vicino;
  - il logit adjustment favorisce le classi rare;
  - la MLP e la testa ad attenzione danno lo stesso risultato con lo stesso seme;
  - la testa ad attenzione impara e guarda proprio il tassello che contiene l'informazione;
  - la versione ridotta ha meno pesi;
  - la selezione delle immagini non copia la memoria;
  - l'avanzamento viene riportato dopo ogni fold;
  - da P4c: TabPFN rifiuta vettori troppo lunghi, e le impostazioni sì/no si scrivono correttamente nella tabella (è l'errore che ha fermato il primo giro di TabPFN).

  Il test di TabPFN con il modello vero si salta se il file non è scaricato.

### `neo/check.py` — il controllo dell'ambiente
- **A cosa serve:** è il comando `neo-check`. Stampa le versioni dei programmi, i motori disponibili e la cartella dei dati, poi fa una prova: costruisce un piccolo modello e trasforma 10 immagini finte in vettori.
- **Perché serve:** in un minuto dice se l'ambiente funziona, su un computer nuovo o dopo un aggiornamento.
- **Test:** due test in `test_environment.py`.

## Piano alto e tetto

### `neo/data/ham10000.py` — il convertitore di HAM10000
- **A cosa serve:** prende HAM10000 come lo pubblicano gli autori e lo traduce nel formato del registro.
- **Cosa fa:** estrae le 10.015 immagini dai due zip, poi riempie le 23 colonne: per esempio "histo" diventa "istologia", e la raccolta "rosendahl" diventa paese Australia, le altre Austria. Le colonne che HAM10000 non ha (paziente, fototipo, etnia) restano vuote.
- **Funzioni:** `convert` fa la traduzione; `build_registry` fa tutto il percorso, dall'estrazione al salvataggio, passando per il controllo.
- **Test:** due test in `test_data.py`, tra cui uno che costruisce un piccolo HAM10000 finto e lo porta fino al file del registro.

### `neo/data/ddi.py` — il convertitore di DDI (P5a)
- **A cosa serve:** traduce DDI, il dataset di Stanford con 656 foto cliniche, tutte con biopsia e con tutti i fototipi, nel formato del registro.
- **Cosa fa:** ogni malattia di DDI riceve un'etichetta comune. Per esempio il carcinoma squamocellulare in situ va in `akiec`, come in HAM10000, quello invasivo e il cheratoacantoma in `scc`, i granulomi piogenici e gli angiomi in `vasc`. Le malattie fuori vocabolario, come la micosi fungoide o le verruche, vanno in `other_malignant` o `other_benign`, seguendo la colonna "maligno" scritta da DDI. Il nome originale resta sempre in `diagnosis_original`.
- **Il fototipo:** DDI lo dà in tre gruppi, I-II, III-IV e V-VI, stabiliti da due dermatologi sulla cartella della visita. Li teniamo come `1-2`, `3-4` e `5-6`. L'etnia non c'è e non la deduciamo.
- **Cosa manca:** paziente, lesione, età, sesso e sede. Ogni immagine conta come una lesione a sé, anche se 656 immagini vengono da 570 pazienti.
- **Un controllo:** `malignancy_disagreements` elenca dove la nostra malignità differisce da quella di DDI. Sono 5 immagini: 4 cheratosi attiniche, maligne per noi come in HAM10000 e benigne per DDI, e un nevo di Reed atipico, maligno per DDI.
- **La licenza:** l'accordo di Stanford, letto per intero il 26 dicembre, vieta di pubblicare qualsiasi parte del dataset. Le immagini restano solo sul Mac e nei documenti non compaiono mai.
- **Test:** tre test in `test_external_datasets.py`.

### `neo/data/derm7pt.py` — il convertitore di Derm7pt (P5a)
- **A cosa serve:** traduce Derm7pt, 1.011 casi dell'atlante di dermoscopia di Argenziano, nel formato del registro.
- **Cosa fa:** ogni caso ha due immagini, una clinica e una dermoscopica, quindi due righe con lo stesso caso come lesione. Così, quando si divide o si valuta per lesione, le due immagini restano sempre insieme. In 9 casi manca la foto clinica e al suo posto c'era di nuovo la dermoscopica: lì resta solo la riga dermoscopica. In tutto 2.013 immagini.
- **Le etichette:** i sette tipi di nevo vanno in `nv`, tutti i melanomi in `mel`, la lentigo in `bkl` come in HAM10000, la melanosi in `other_benign`. Gli 8 casi "miscellaneous" vanno in `other`, perché la fonte non dice cosa sono.
- **Da dove viene la diagnosi:** dalla colonna "gestione". Le lesioni asportate le segniamo come istologia, quelle seguite nel tempo come follow-up, le altre come sconosciuta. Che le asportate abbiano davvero l'istologia è una nostra ipotesi, non è scritto caso per caso.
- **I criteri a 7 punti:** reticolo pigmentario, strie, velo blu-biancastro e gli altri vanno in una tabella a parte, `derm7pt_criteria.csv`. Serviranno in M3 per controllare le spiegazioni del modello.
- **Test:** tre test in `test_external_datasets.py`.

### `neo/data/isic.py` — le collezioni dell'archivio ISIC (P5b)
- **A cosa serve:** scarica sei collezioni dell'ISIC Archive e le traduce nel formato del registro. Sono HIBA (Buenos Aires), PAD-UFES-20 (foto da smartphone, Brasile), BALD (lesioni acrali), le cheratosi seborroiche cilene, DERM12345 (Turchia) e MSKCC Skin Tone: in tutto 21.973 immagini, 8,54 GB.
- **Perché non sta nel catalogo:** ogni collezione è fatta di migliaia di file, uno per immagine. Invece di elencarli tutti, per ogni collezione fissiamo tre cose lette il 27 dicembre: quante immagini ci sono, quanto pesano in tutto e un'impronta dell'elenco. Se l'ISIC cambia la collezione, il comando se ne accorge e si ferma prima di scaricare.
- **Come controlla le immagini:** l'ISIC non dà un checksum. Facciamo due controlli. Il primo: l'MD5 dei byte deve essere uguale a quello che manda il server, così sappiamo che il trasferimento è andato bene. Il secondo: la dimensione deve essere quella scritta nella scheda dell'immagine. C'è stata una sorpresa: da dicembre l'ISIC aggiunge a ogni file circa 3 kB di dati sulla licenza, che la scheda non conta. La funzione `registered_size` toglie quei blocchi prima di confrontare.
- **Le etichette:** l'ISIC ha una diagnosi a livelli, da "benigno o maligno" fino al tipo preciso. Decide il livello più profondo che conosciamo: un nevo va in `nv`, il carcinoma squamocellulare in situ in `akiec`, il sarcoma di Kaposi in `other_malignant`. Se c'è solo "benigno" o "maligno", l'immagine va in `other_benign` o `other_malignant`. Una diagnosi mai vista ferma la conversione, invece di finire in silenzio in una classe sbagliata.
- **Lesioni e pazienti:** quando l'ISIC li dà, teniamo l'ID della lesione e quello del paziente. Se manca l'ID della lesione, ogni immagine conta come una lesione a sé. La divisione resta per lesione, come deciso il 27 dicembre.
- **Un controllo:** `malignancy_disagreements` elenca dove la nostra malignità differisce da quella dell'ISIC. Sono sempre le cheratosi attiniche: "indeterminate" per l'ISIC, maligne per noi come in HAM10000.
- **Test:** nove test in `test_isic.py`.

### `neo/data/bcn20000.py` — il convertitore di BCN20000 (P5c)
- **A cosa serve:** traduce BCN20000 nel formato del registro. Sono immagini dermoscopiche dell'Hospital Clínic di Barcellona, scelte apposta difficili: unghie, mucose, lesioni grandi o poco pigmentate.
- **Cosa si scarica:** solo la parte con la diagnosi, 12.413 immagini (6,37 GB). Le 6.533 immagini di test non hanno diagnosi pubblica, quindi per misurare l'accuratezza non servono: restano in un gruppo a parte, `test`, che non si scarica di serie. Il download passa dal catalogo, come HAM10000, e ogni file è controllato con il suo MD5.
- **La licenza:** la copia su Figshare è CC BY 4.0, mentre le stesse immagini sull'archivio ISIC sono CC BY-NC. Per questo la scarichiamo da Figshare. L'API di Figshare oggi lascia vuoto il campo della licenza: l'abbiamo letta sulla pagina.
- **Le etichette:** le 8 classi di BCN20000 passano direttamente alle nostre, con `AK` in `akiec` e `SCC` in `scc`. Una classe mai vista, o una diagnosi vuota, ferma la conversione.
- **Da dove viene la diagnosi:** il paper dice che ogni tumore maligno è confermato dall'istologia. Quindi melanomi, basocellulari e spinocellulari sono segnati come istologia; per le altre classi la fonte non dice quale metodo è stato usato e restano "sconosciuta".
- **Lesioni:** BCN20000 dà l'ID della lesione: 12.413 immagini di 3.576 lesioni, fino a 31 immagini per la stessa lesione. Le immagini della stessa lesione restano sempre insieme.
- **Test:** cinque test in `test_bcn20000.py`.

### `neo/data/ddi2.py` — il convertitore di DDI-2 (P5d)
- **A cosa serve:** traduce DDI-2 nel formato del registro. Sono 665 foto cliniche di 550 pazienti che si dichiarano asiatici, visitati a Stanford dal 2012 al 2022, tutte con istologia. È il nostro test esterno sulle pelli asiatiche (RQ6).
- **Come arriva:** come DDI, lo scarica Cesar a mano da Stanford dopo aver accettato l'accordo di ricerca. Valgono le stesse regole: niente immagini nei documenti, solo numeri.
- **I file:** la tabella e l'archivio non sempre coincidono. Quattro file hanno l'estensione in maiuscolo (`.JPG`), e quattro si chiamano `<id>_cropped.jpg` dove la tabella scrive solo `<id>`. La funzione `match_files` cerca il nome senza badare alle maiuscole, poi con `_cropped`, e si ferma se una foto non ha file o se due foto puntano allo stesso file. Ogni immagine è poi controllata con l'MD5 della lista dei file di DDI-2.
- **Le etichette:** si parte dalla diagnosi "generale" di DDI-2. Nevi, cheratosi benigne, dermatofibromi e lesioni vascolari passano alle nostre classi; il resto va in "altra benigna" o "altra maligna", secondo la colonna benigno/maligno di DDI-2. Due scelte, le stesse di DDI e HAM10000: lo spinocellulare **in situ** va in `akiec` (l'invasivo in `scc`), e la **cheratosi attinica** va in `akiec` anche se DDI-2 la chiama benigna.
- **Pazienti e lesioni:** c'è l'ID del paziente ma non della lesione. Ogni foto conta come una lesione a sé; l'ID del paziente resta per le analisi per paziente.
- **Altre colonne:** fototipo come scritto (`3`, oppure `3-4`); origine descritta dal paziente quando c'è, altrimenti "Asian"; sede e sesso.
- **Test:** cinque test in `test_ddi2.py`.

### `neo/data/datacard.py` — la data card (P6)
- **A cosa serve:** dice chi e che cosa c'è in ogni registro, prima di fidarsi di un risultato. Per ogni dataset conta immagini, lesioni e pazienti, la modalità, le diagnosi e come sono confermate, i fototipi e come sono stati valutati, il sesso, l'età, le sedi, i centri, i paesi, le licenze e i DOI.
- **Da dove vengono i numeri:** solo dal registro, mai dagli articoli. Così la scheda è sempre uguale ai dati che abbiamo davvero su disco.
- **La regola più importante:** quello che la fonte non dice diventa "sconosciuto", e non si indovina mai. HAM10000 non dà il fototipo: la scheda dice 100% sconosciuto, non "pelli chiare".
- **Piccoli dettagli:** i fototipi sono messi in ordine (1, 1-2, 2, ... 6) e "sconosciuto" va in fondo. Le sedi sono contate senza badare alle maiuscole, e oltre le otto più frequenti il resto è sommato in "altre sedi".
- **Cosa scrive:** con `neo-data datacard` stampa una tabella riassuntiva e scrive due file accanto ai registri: `data_card.json`, con la scheda completa di ogni registro, e `data_card.csv`, con il riassunto. Non apre nessuna immagine, quindi dura pochi secondi.
- **Dove si vede:** la dashboard della M2 ha nella scheda Dati la tabella di tutti i registri e, come esempio, la scheda completa di quello che si sceglie. Il commento ai numeri è in `docs/25_data_card_M2.md`.
- **Test:** cinque test in `test_datacard.py`, su due registri piccoli fatti a mano.

### `neo/data/cli.py` — il comando `neo-data`
- **A cosa serve:** è la porta d'ingresso. Ogni sottocomando chiama i moduli giusti:
  - `list`: cosa c'è nel catalogo e cosa è già su disco;
  - `download`: prova di download, o download vero con `--yes`;
  - `isic` (P5b): le collezioni dell'archivio ISIC, con la stessa regola della prova;
  - `registry`: estrae le immagini e costruisce il registro, per HAM10000, DDI, DDI-2, Derm7pt, BCN20000 e le sei collezioni ISIC;
  - `duplicates`: cerca i duplicati;
  - `split`: crea la divisione, o la ricontrolla se esiste già;
  - `artifacts`: bordo nero e punteggi di MONET.
- **Una regola di sicurezza:** senza `--yes`, il download fa solo la prova: elenca file, dimensioni vere e spazio libero, e si ferma.
  - `embed`: i vettori di tutte le immagini con i backbone congelati;
  - `tokens` (P4d): token di classe + media dei tasselli e, con `--keep-tokens`, tutti i tasselli;
  - `datacard` (P6): la data card di tutti i registri.
- **Test:** `test_data.py` controlla che la prova di download non scarichi nulla e che i pesi dei modelli vadano nella cartella giusta.

### `neo/baseline.py` — il comando `neo-baseline` (P4)
- **A cosa serve:** costruisce e misura le linee di base. Per ogni backbone legge i vettori salvati, addestra la testa sulla parte di addestramento e la misura sulla validazione.
- **Il test non si tocca:** il comando legge solo le parti `train` e `val` della divisione. Il test resta chiuso per la misura finale, una volta sola.
- **I sottogruppi:** oltre al risultato complessivo, misura ogni centro, le immagini con e senza bordo nero, e le sole diagnosi confermate da istologia.
- **Dove finiscono i risultati:** ogni prova è registrata in **MLflow**, un registro degli esperimenti che sta in `~/neo-helper-data/mlruns`. Contiene i parametri, le misure, le previsioni su ogni immagine di validazione e la scelta di C. In più il comando scrive una tabella riassuntiva in `ml/results/`, da cui la dashboard prende i numeri.
- **Un errore istruttivo:** nella prima prova il programma cercava una parte chiamata `validation`, ma nel file della divisione si chiama `val`. Non trovava nessuna immagine e si è fermato. Ora c'è un controllo esplicito, e un test verifica che i dati finti dei test usino gli stessi nomi della divisione vera.
- **Test:** quattro test, tra cui uno che "avvelena" le righe di test con valori non numerici: se il comando le usasse, il calcolo fallirebbe.
- **Come provarlo:** `neo-baseline ham10000`, circa dieci minuti per i tre backbone.

### `neo/head_study.py` — il comando `neo-heads` (P4d)
- **A cosa serve:** confronta le teste. Per ogni backbone e ogni testa sceglie le impostazioni, addestra, misura sulla validazione con gli stessi sottogruppi delle baseline, e salva le probabilità di ogni immagine.
- **Tre livelli, con `--features`:**
  - `cls`: il token di classe, lo stesso vettore delle baseline;
  - `clsmean`: token di classe + media dei tasselli;
  - `tokens`: tutti i tasselli, per la testa ad attenzione.

  Le righe delle tabelle si chiamano per esempio `panderm_large+clsmean` o `panderm_large+tokens`.
- **I confronti appaiati:** alla fine confronta, sulle stesse immagini:
  - ogni testa con la logistica dello stesso backbone;
  - ogni backbone con PanDerm, a parità di testa e di livello;
  - il livello 2 con il livello 1;
  - la testa ad attenzione con le teste migliori dei livelli 1 e 2.
- **Il test non si tocca:** come `neo-baseline`, legge solo addestramento e validazione.
- **Le probabilità restano fuori da git:** vengono da immagini e pesi con licenza, quindi stanno nella cartella dei dati, in `predictions/p4d/`. In `ml/results/` vanno solo le tabelle riassuntive: misure, impostazioni scelte, confronti.
- **L'avanzamento:** una riga per fold, con la percentuale del lavoro totale e i minuti che restano, per esempio `[ 37%] panderm_large + mlp: setting 5/24, fold 2/5, about 12 min left`.
- **Test:**
  - non usa mai il test;
  - le coppie da confrontare sono quelle giuste;
  - le probabilità salvate si confrontano sulle stesse immagini;
  - non si mescolano teste per vettori e teste per tasselli.
- **Come provarlo:** `neo-heads ham10000 --backbones panderm_large --heads logistic,logistic_la` richiede pochi minuti.

## L'ambiente TensorFlow (P4c)

### `ml/tf/embed_derm_foundation.py` — i vettori di Derm Foundation
- **A cosa serve:** trasforma ogni immagine del registro in un vettore di 6.144 numeri con Derm Foundation, il modello di base per la pelle di Google.
- **Perché è separato:** il modello è in TensorFlow, mentre tutto il resto del progetto è in PyTorch. Le due librerie insieme nello stesso ambiente creano conflitti. Per questo c'è un secondo ambiente, `~/.venvs/neo-helper-tf`, descritto in `ml/tf/pyproject.toml`. Lo script è l'unico ponte: scrive i vettori nella cartella `embeddings/` nello stesso formato degli altri backbone.
- **Come prepara l'immagine:** il modello vuole un PNG e lo porta da solo a 448 × 448 pixel, ma **deformandolo** se non è quadrato. Lo script prima ritaglia il **quadrato centrale**, come facciamo per tutti gli altri backbone, poi lo manda come PNG senza perdite.
- **Quanto ci vuole:** TensorFlow sul Mac usa solo il processore: 8 ore e 41 minuti per 10.015 immagini. Stampa la percentuale ogni 160 immagini. Con `--limit` si prova su poche immagini per misurare il tempo.
- **Test:** `test_backbones.py` controlla che il ritaglio tenga proprio il quadrato centrale, senza bisogno di TensorFlow.

## La misura dei tempi (chiusura di P4)

### `neo/cpu_timing.py` — il comando `neo-timing` (RQ6)
- **A cosa serve:** risponde a una domanda della RQ6: un centro con un computer normale, senza scheda grafica, può usare il progetto? Misura tutto **sul solo processore**.
- **Cosa misura:**
  - per ogni backbone, i secondi per immagine a gruppi di 32 (come quando si prepara un dataset) e per **un caso alla volta** (come per un paziente in ambulatorio);
  - per la testa di riferimento, PanDerm con logistica e logit adjustment, l'addestramento su tutte le immagini e la predizione;
  - per la testa ad attenzione, un addestramento breve (2 epoche, una rete). Da questo **estrapola** l'addestramento completo (tutte le epoche, 3 reti), senza farlo davvero.
- **Le impostazioni** delle teste non si scelgono di nuovo: si leggono dalla tabella scritta da `neo-heads`.
- **Thread:** con `--threads 2` si usano meno parti del processore, per imitare un portatile modesto. La tabella `results/cpu_timing_ham10000.csv` tiene le righe di ogni numero di thread; ogni riga dice se il valore è **misurato** o **estrapolato**, e su che macchina.
- **Cosa abbiamo scoperto:** con PanDerm un caso costa circa un quarto di secondo su 2 thread. La ResNet-50 sul processore è più lenta a gruppi grandi che un'immagine alla volta.
- **Test:** quattro test in `test_cpu_timing.py`: le impostazioni lette dalla tabella, un backbone misurato nei due modi (con pesi casuali), la testa misurata in addestramento e predizione, e il calcolo dell'estrapolazione con un orologio finto.

## Il notebook

### `ml/notebooks/01_eda_ham10000.ipynb` — guardare i dati
- **A cosa serve:** è l'analisi esplorativa: tabelle e grafici su classi, lesioni ripetute, fonte delle diagnosi, centri, pazienti, duplicati, artefatti e divisione.
- **Cosa produce:** i sette grafici in `docs/figures/` e i numeri del documento `11_eda_ham10000.md`.
- **Perché è salvato vuoto:** le immagini di esempio sono sotto licenza CC BY-NC e non vanno copiate nel progetto pubblico. Si apre in VS Code e si esegue dall'alto in basso.

---

## Come seguiamo il codice da qui in poi
Deciso da Cesar il 28 novembre 2026: tre strumenti insieme.

1. **La dashboard** (controllo visivo). A fine di ogni pacchetto viene rigenerata dal codice: mappa dei moduli, esiti dei test, dati su disco, commit. Se compare un modulo nuovo senza spiegazione, la dashboard lo segnala.
2. **Una pull request per pacchetto** (controllo riga per riga). Il lavoro si fa su un ramo separato; la pull request su GitHub contiene un giro guidato (quali file guardare e perché) e commenti sulle righe importanti. La versione principale cambia **solo quando Cesar approva e unisce**.
3. **Queste schede** (ascolto). Si aggiornano a ogni pacchetto e diventano un file Word da caricare su NotebookLM.

### Come si guarda una pull request su GitHub
1. Aprire il link della pull request.
2. Nella scheda **Conversation** c'è la descrizione con il giro guidato.
3. Nella scheda **Files changed** ci sono le modifiche: in verde le righe aggiunte, in rosso quelle tolte. I commenti sulle righe importanti compaiono lì accanto.
4. Se qualcosa non è chiaro, si può scrivere un commento su una riga: lo leggo e rispondo.
5. Se va bene: pulsante **Merge pull request**. Da quel momento le modifiche sono nella versione principale.

## Numeri a oggi
| Voce | Valore |
|------|--------|
| File di codice | 31 |
| Righe di codice | circa 5.900 |
| Test | 163, tutti superati |
| Comandi | `neo-check`, `neo-data` con 10 sottocomandi, `neo-baseline`, `neo-heads`, `neo-timing` |
