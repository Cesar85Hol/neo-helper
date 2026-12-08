# 15 — Milestone 2, pacchetto 4: le baseline con backbone congelati

> Riassunto del solo pacchetto P4 della Milestone 2, scritto per essere letto o ascoltato senza aprire il codice. Aggiornato all'8 dicembre 2026: sono fatte le prime due parti, **P4a** con i tre backbone a licenza libera e **P4b** con PanDerm, il modello specifico per la dermatologia. Dopo P4b c'è una guida al codice di P4a, file per file.
> I dettagli sono nel [diario](diario.md), nelle [schede del codice](14_schede_codice_M2.md), nella [dashboard della M2](dashboard/neo_helper_M2.html) (vista "Modelli e architettura") e nella pull request #38 su GitHub.

## In una frase
Abbiamo costruito i primi modelli che riconoscono le lesioni di HAM10000: un modello già addestrato, tenuto fermo, trasforma ogni immagine in una fila di numeri, e un piccolo classificatore impara da quei numeri le sette diagnosi. Il migliore distingue le lesioni maligne dalle benigne con un'AUC di 0,91 sulla validazione. Ma una parte di quel risultato viene dalle differenze tra i centri, non dalle lesioni.

## Dove eravamo
Alla fine del pacchetto 3 avevamo:
- i dati di HAM10000 scaricati, controllati e raccolti nel registro;
- la divisione per lesione: 70% addestramento, 15% validazione, 15% test;
- due avvertimenti dall'analisi dei dati: la classe e il centro sono intrecciati, e il bordo nero del dermatoscopio è più frequente nelle lesioni maligne.

Il pacchetto 4 è il primo in cui un modello impara qualcosa. È diviso in tre parti:
- **P4a**, i backbone liberi (ResNet-50, ViT-B/16, DINOv2): **fatto**;
- **P4b**, PanDerm, il modello specifico per la dermatologia: **fatto** (vedi la sezione "P4b" più sotto);
- **P4c**, Derm Foundation di Google: da fare.

## L'idea: un backbone congelato e una testa
Un **backbone** è un modello già addestrato da altri su milioni di immagini. Ha imparato a "vedere": bordi, colori, forme, trame. Noi non lo modifichiamo: è **congelato**. Gli diamo un'immagine e lui restituisce un **vettore**, cioè una fila di numeri che riassume l'immagine.

Sopra il backbone mettiamo una **testa**: un classificatore piccolissimo, l'unica parte che impara dalle nostre immagini. Riceve il vettore e dà sette probabilità, una per diagnosi.

Le proporzioni dicono tutto: DINOv2 ha **303 milioni** di pesi congelati, la testa ne ha **7.175**. Si addestra circa un peso ogni 42.000. Per questo basta il Mac e non serve una scheda grafica in cloud.

Perché si comincia così, e non addestrando tutto il modello? Per tre motivi:
- è veloce e si ripete uguale;
- permette di confrontare backbone diversi a parità di condizioni, che è la prima domanda di ricerca (RQ1);
- dà un punto di partenza onesto: ogni miglioramento successivo si misura contro queste baseline.

## I tre backbone di P4a
- **ResNet-50**, il riferimento classico. È una rete convoluzionale: guarda l'immagine con piccoli filtri, in quattro stadi, rimpicciolendola sempre di più. Addestrata su ImageNet, un milione di foto di oggetti comuni. 23,5 milioni di pesi, vettore di 2.048 numeri.
- **ViT-B/16**, il riferimento transformer. Taglia l'immagine in 196 tasselli e li fa "parlare" tra loro con l'attenzione, in 12 blocchi. Addestrato su ImageNet-21k, 14 milioni di foto con etichetta. 85,8 milioni di pesi, vettore di 768 numeri.
- **DINOv2 ViT-L/14**, di Meta, il miglior backbone libero. Stessa famiglia, più grande: 256 tasselli, 24 blocchi. Ha imparato **senza etichette**, da 142 milioni di immagini. 303 milioni di pesi, vettore di 1.024 numeri.

Tutti e tre hanno licenza Apache 2.0. I pesi, 1,67 GB in tutto, sono scaricati da Hugging Face a una revisione fissata e verificati con l'impronta SHA-256, come i dataset.

Tutti vedono la stessa immagine: lato corto a 224 pixel e ritaglio centrale di 224 per 224. Cambia solo la normalizzazione dei colori, perché ogni modello si aspetta i colori con cui è stato addestrato.

## I passi di P4a

### 1. I vettori, calcolati una volta sola
Ogni immagine di HAM10000 passa una volta in ciascun backbone e il suo vettore viene salvato su disco. Sulla grafica del Mac ci sono voluti:
- 75 secondi per ResNet-50;
- due minuti e mezzo per ViT-B/16;
- 11 minuti per DINOv2.

Accanto a ogni file c'è l'elenco delle immagini, nello stesso ordine. Se l'elenco cambia, i vettori si ricalcolano; altrimenti si rileggono in un secondo. I controlli sui file salvati: 10.015 vettori per backbone, nessun valore rotto, ordine identico al registro.

### 2. La testa
La testa fa due cose:
- **standardizza** ogni numero del vettore, cioè lo porta a media zero e dispersione uno, usando solo le immagini di addestramento;
- applica una **regressione logistica**, il classificatore più semplice: un peso per ogni numero del vettore e per ogni diagnosi.

Le classi sono **bilanciate**. I nevi sono due immagini su tre; i dermatofibromi e le lesioni vascolari circa una su cento. Senza bilanciamento il modello imparerebbe soprattutto a dire "nevo".

C'è un solo valore da scegliere, **C**, che dice quanto lasciare liberi i pesi. Un C piccolo li tiene vicini a zero e rende il modello più prudente. Si provano otto valori con una **validazione incrociata**: l'addestramento viene diviso in cinque parti, si addestra su quattro e si misura sulla quinta, a turno. Le parti sono fatte **per lesione**, come la divisione principale. La validazione resta intatta fino alla misura finale.

### 3. Le misure
Le domande sono due.

**Quale delle sette diagnosi?**
- **Accuratezza bilanciata:** per ogni diagnosi si guarda la percentuale di risposte giuste, poi si fa la media. Tirando a caso si otterrebbe circa 0,14.
- **AUC per classe:** quanto bene il modello separa una diagnosi da tutte le altre.

**Maligna o benigna?** Il punteggio di malignità è la somma delle probabilità delle tre classi maligne: cheratosi attinica, carcinoma basocellulare e melanoma.
- **AUC:** la probabilità che, prese a caso una lesione maligna e una benigna, il modello dia il punteggio più alto alla maligna. 0,5 è una moneta, 1 è perfetto.
- **Specificità a sensibilità 90% e 95%:** se vogliamo trovare 90 o 95 tumori su 100, quanti benigni su 100 risparmiamo da un controllo inutile. È il numero più vicino all'uso clinico.
- **AUC parziale:** l'area della curva solo dove si trovano almeno 80 tumori su 100, come nella sfida ISIC 2024. Il massimo è 0,2.

Ogni numero ha un **intervallo di confidenza al 95%**, calcolato con il **bootstrap**: si rifà la misura mille volte su un campione rimescolato. Il rimescolamento estrae lesioni intere, perché due foto della stessa lesione non sono due prove indipendenti.

### 4. Solo la validazione, e i sottogruppi
Tutto è misurato sulle 1.509 immagini di **validazione**, di cui 283 maligne. Il **test non è stato toccato**: resta chiuso per la misura finale, una volta sola.

Oltre al risultato complessivo, ci sono i sottogruppi suggeriti dall'analisi dei dati:
- ogni centro;
- le immagini con e senza bordo nero;
- le sole diagnosi confermate da istologia.

### 5. Il registro degli esperimenti
Ogni prova è registrata in **MLflow**, un programma che tiene un quaderno degli esperimenti: parametri, misure, previsioni su ogni immagine. Sta sul Mac, nella cartella dei dati. Una tabella riassuntiva va nel progetto, e la dashboard prende i numeri da lì.

## I risultati

| Misura (validazione) | ResNet-50 | ViT-B/16 | DINOv2 |
|---|---|---|---|
| Accuratezza bilanciata | 0,62 | **0,69** | 0,68 |
| AUC maligno/benigno | 0,88 | **0,91** | **0,91** |
| Specificità a sensibilità 90% | 0,63 | 0,72 | **0,74** |
| Specificità a sensibilità 95% | 0,54 | 0,61 | **0,64** |
| AUC del melanoma | 0,83 | **0,90** | 0,87 |
| AUC, solo diagnosi istologiche | 0,79 | **0,85** | 0,84 |

Gli intervalli sono larghi: per l'AUC maligno/benigno di DINOv2 vanno da 0,89 a 0,93, per la specificità a 95% da 0,54 a 0,71.

## Cosa ci dicono

**1. ViT-B/16 e DINOv2 sono alla pari, ResNet-50 è sotto.** I transformer battono la rete convoluzionale. Tra i due transformer la differenza sta dentro gli intervalli: con questi dati non si può dire quale sia meglio. Non è ovvio: DINOv2 è più di tre volte più grande e ha visto molte più immagini.

**2. La cifra clinica non è ancora buona.** Per trovare 95 tumori su 100, il modello migliore manda a un controllo inutile circa 36 benigni su 100. È un punto di partenza, non uno strumento.

**3. Una parte del risultato viene dai centri.** È l'osservazione più importante per la tesi:
- sulle sole diagnosi confermate da istologia l'AUC scende di circa 7 punti, da 0,91 a 0,84;
- nessun centro, preso da solo, arriva al risultato complessivo.

Il motivo è il confondimento visto nell'analisi dei dati. Molti nevi "facili", diagnosticati con il controllo nel tempo, vengono quasi tutti dallo stesso centro, vidir_molemax. Il modello può riconoscere il centro, cioè il tipo di foto, e da lì indovinare la diagnosi. Il risultato complessivo è quindi un po' gonfiato. Questo prepara la domanda della valutazione esterna (pacchetto P5): fuori da HAM10000 quanto regge?

**4. Il bordo nero, per ora, non decide.** Con il bordo nero l'AUC è un po' più bassa, ma gli intervalli si sovrappongono: con 36 lesioni maligne con bordo non si può concludere.

**5. Un centro non si può leggere.** vidir_molemax ha solo 3 lesioni maligne in validazione: le sue misure di malignità non si interpretano. Nella dashboard è segnato con ⚠️.

## Due errori, trovati e corretti
Fanno parte del metodo, e per questo sono nel diario.

1. **Il nome sbagliato.** La prima prova cercava la parte "validation", ma nel file della divisione si chiama "val". Non trovava nessuna immagine e si è fermata con un errore, prima di scrivere risultati. Anche il test usava il nome sbagliato, ed è per questo che non se n'era accorto. Ora il programma controlla che le parti non siano vuote, e un test verifica che i dati finti dei test usino gli stessi nomi della divisione vera.
2. **La scelta sul bordo.** Per due backbone la validazione incrociata aveva scelto C = 0,001, il valore più piccolo tra quelli provati. Quando la scelta cade sul bordo, il valore migliore potrebbe stare fuori e non essere mai stato provato. La griglia è stata allargata, da 0,0001 a 1, e il programma ora avvisa da solo. Per DINOv2 la scelta è passata a 0,003 e la specificità a 95% è salita da 0,60 a 0,64.

## I controlli automatici
I test sono 80, tutti superati; 14 sono nuovi in P4a. I più importanti:
- **i pesi sono quelli giusti:** ogni backbone ha i pesi a una revisione fissa, verificati, e i pesi veri sostituiscono davvero quelli casuali;
- **i backbone sono congelati:** nessun peso può cambiare;
- **le misure sono giuste:** controllate su esempi calcolati a mano. Un modello perfetto ottiene 1 dappertutto, uno casuale un'AUC parziale di 0,02;
- **il bootstrap estrae lesioni intere** e, con lo stesso seme, dà sempre lo stesso risultato;
- **nessuna lesione finisce in due parti** della validazione incrociata;
- **il test non viene mai usato:** in un test le righe del test vengono "avvelenate" con valori non numerici. Se il programma le usasse, il calcolo fallirebbe.

## Numeri
| Voce | Valore |
|---|---|
| Backbone provati | 3 (ResNet-50, ViT-B/16, DINOv2 ViT-L/14) |
| Pesi scaricati | 1,67 GB |
| Vettori calcolati | 10.015 per backbone, 15 minuti in tutto |
| Immagini di addestramento / validazione | 7.005 / 1.509 |
| Pesi addestrati nella testa | da 5.383 (ViT-B/16) a 14.343 (ResNet-50) |
| Test | 80, tutti superati |
| Comandi nuovi | `neo-data embed`, `neo-baseline` |

## Come seguirlo
- **Pull request #38** su GitHub: un giro guidato in sette passi e dieci commenti sulle righe chiave. La unisce Cesar.
- **Dashboard**, vista "Modelli e architettura": la card "I risultati di P4a" mostra una misura alla volta, per ogni sottogruppo e backbone, con l'intervallo disegnato come una barra.
- **Schede del codice:** quattro schede per P4, cioè `backbones`, `metrics`, `heads` e `baseline`.

## P4b — PanDerm

### Perché PanDerm
PanDerm (Yan e colleghi, Nature Medicine 2025) è un ViT-Large, la stessa taglia di DINOv2, ma addestrato su **più di 2 milioni di immagini di pelle**: dermoscopia, foto cliniche, fotografia total body e istologia. È il candidato principale per RQ1. La domanda era semplice: un modello che ha visto soprattutto pelle guarda di più la lesione e meno il centro?

### Il problema: pesi da una parte, codice con licenza "senza modifiche"
Gli autori pubblicano due cose:
- i **pesi**, un file di 1,42 GB su Google Drive, senza impronta;
- il **codice** del modello, con licenza CC BY-NC-ND: non commerciale e **senza modifiche**.

Copiare il loro codice nel progetto e adattarlo sarebbe una modifica. Allora abbiamo fatto il contrario: abbiamo preso il ViT-L/16 di timm, che ha gli stessi strati, e ci abbiamo versato dentro i loro pesi, traducendo i nomi. Lo fa il nuovo modulo `ml/neo/panderm.py`.

Le differenze da tradurre sono tre:
1. **il bias dell'attenzione:** PanDerm ne ha uno per le domande e uno per i valori, nessuno per le chiavi; timm ne ha uno unico. Si mettono in fila: domande, zeri, valori;
2. **la layer scale:** due fattori per blocco che PanDerm impara e timm chiama con un altro nome;
3. **le posizioni dei tasselli:** PanDerm le calcola con una formula di seni e coseni invece di impararle. Nel file ci sono già, e abbiamo verificato che sono proprio quella formula.

E una regola in più rispetto agli autori: **ogni peso del modello deve arrivare dal file**, altrimenti il caricamento si ferma. Il loro caricatore, se un peso manca, lo lascia a caso senza dirlo.

### La prova: stessi vettori del codice degli autori
Il codice degli autori l'abbiamo usato una volta sola, fuori dal progetto, per un confronto. Stesse immagini al loro modello e al nostro:

| Controllo | Risultato |
|---|---|
| Differenza più grande tra i vettori | 0,000005, su numeri grandi circa 0,36: solo arrotondamento |
| Somiglianza (coseno) minima | 0,99999994 |
| Voci del file lasciate da parte | 92, le stesse per loro e per noi: servono solo al pre-addestramento |
| Posizioni nel file e formula seno-coseno | uguali entro un decimilionesimo |

Quindi la traduzione è fedele. Il download è stato fatto con il permesso di Cesar; il file è fissato nel catalogo con un'impronta SHA-256 **nostra**, presa quel giorno. Garantisce che chiunque rifaccia il lavoro usi lo stesso file, non che sia quello originale: gli autori un'impronta non la pubblicano.

### Lo stesso protocollo degli altri
PanDerm è passato per la stessa strada di P4a: immagine a 224 pixel con ritaglio centrale, colori normalizzati come ImageNet, vettori da 1.024 numeri calcolati una volta sola (8 minuti e mezzo sulla GPU del Mac), poi la stessa testa lineare, le stesse misure, la sola validazione. La validazione incrociata ha scelto C = 0,03, lontano dal bordo della griglia.

### I risultati

| Misura (validazione) | ResNet-50 | ViT-B/16 | DINOv2 | **PanDerm** |
|---|---|---|---|---|
| Accuratezza bilanciata | 0,62 | 0,69 | 0,68 | **0,77** |
| AUC maligno/benigno | 0,88 | 0,91 | 0,91 | **0,93** |
| Specificità a sensibilità 90% | 0,63 | 0,72 | 0,74 | **0,76** |
| Specificità a sensibilità 95% | 0,54 | 0,61 | 0,64 | **0,68** |
| AUC del melanoma | 0,83 | 0,90 | 0,87 | **0,92** |
| AUC, solo diagnosi istologiche | 0,79 | 0,85 | 0,84 | **0,87** |

### Cosa ci dicono

**1. PanDerm è il migliore su ogni misura complessiva, soprattutto sulle sette diagnosi.** L'accuratezza bilanciata sale di 8 punti, da 0,69 a 0,77; il suo intervallo (0,72–0,83) tocca appena quello di ViT-B/16 (0,62–0,75). Sulla domanda maligno/benigno il vantaggio è più piccolo, 0,93 contro 0,91, e gli intervalli si sovrappongono. Per dire con sicurezza "è meglio" serve un confronto **appaiato**, cioè sulle stesse immagini rimescolate insieme: è in lista.

**2. La distanza sulle diagnosi istologiche si riduce, ma poco.** Era la domanda chiave. Tra il risultato complessivo e quello sulle sole diagnosi istologiche la distanza era di 7–8 punti con ViT-B/16 e DINOv2; con PanDerm è di 6 punti (0,93 contro 0,87). Va nella direzione giusta, ma la differenza è piccola e dentro gli intervalli. Il confondimento tra centro e diagnosi resta, anche con un modello che ha visto solo pelle.

**3. Il guadagno più grande è a rosendahl.** Nel centro australiano l'accuratezza bilanciata passa da 0,52 (DINOv2) a 0,73, e l'AUC del melanoma da 0,74 a 0,86. Ci sono due spiegazioni possibili:
- **dominio simile:** PanDerm è stato addestrato soprattutto su immagini australiane, quindi conosce quel tipo di foto e di pazienti;
- **immagini già viste:** se alcune foto di rosendahl fossero anche nei dati di PanDerm, il risultato sarebbe gonfiato. Dall'articolo: HAM10000 non è tra le 11 fonti di pre-addestramento, e lo studio Rosendahl non compare tra le fonti. Ma l'articolo non dice di aver cercato duplicati con i dati di valutazione. Il rischio è basso ma **non escluso** ⚠️.

**4. Il bordo nero e i centri piccoli.** Con il bordo nero PanDerm perde un po', come gli altri, con intervalli larghi. vienna_dias ha solo 77 immagini: lì PanDerm non è il migliore, ma gli intervalli sono così larghi che non si può dire niente.

### Il protocollo degli autori, come controllo
Gli autori preparano le immagini in modo un po' diverso dal nostro: lato corto a 256 pixel (non 224), poi ritaglio centrale di 224, e una deviazione standard del rosso di 0,228 invece di 0,229 (quasi certamente un refuso nel loro codice). Il ritaglio da 256 taglia via un bordo più largo dell'immagine. Per essere sicuri che il nostro protocollo non penalizzi PanDerm, abbiamo rifatto tutto con il loro: vettori nuovi, stessa testa, stesse misure.

| Misura (validazione) | Nostro protocollo | Protocollo degli autori |
|---|---|---|
| Accuratezza bilanciata | 0,77 | 0,79 |
| AUC maligno/benigno | 0,93 | 0,93 |
| Specificità a sensibilità 95% | 0,68 | 0,66 |
| AUC, solo diagnosi istologiche | 0,87 | 0,87 |

Le differenze sono piccole e vanno in tutte e due le direzioni, ben dentro gli intervalli. Le conclusioni non cambiano: teniamo il nostro protocollo, uguale per tutti i backbone. Questo controllo è stato fatto una volta, con uno script fuori dal progetto, e non è nella tabella dei risultati.

### Il confronto con l'articolo
Nell'articolo PanDerm su HAM10000 arriva più in alto, ma non si può confrontare direttamente:
- usano un'altra divisione dei dati e un'altra misura (F1 pesato, che premia le classi grandi come i nevi);
- la loro testa lineare ha una regolarizzazione fissa, la nostra è scelta con la validazione incrociata per lesione;
- noi misuriamo anche per centro e sulle sole diagnosi istologiche, che l'articolo non riporta.

### I controlli automatici di P4b
Nove test in più, 89 in tutto, tutti superati:
- sette nuovi in `test_panderm.py`, su un ViT piccolo scritto "alla PanDerm": i pesi tornano identici; il bias è domande-zeri-valori; un peso mancante o di forma sbagliata ferma il caricamento; le posizioni seno-coseno hanno la forma giusta e, se mancano, vengono calcolate; nel file vero le posizioni sono proprio la formula;
- due in `test_backbones.py`, che ora provano anche PanDerm: vettore da 1.024 numeri, 303,35 milioni di pesi, pesi veri caricati.

### Numeri di P4b
| Voce | Valore |
|---|---|
| Pesi scaricati | 1,42 GB (checkpoint degli autori) |
| Pesi congelati di PanDerm | 303.350.784 |
| Vettori calcolati | 10.015, in 8 minuti e mezzo |
| Pesi addestrati nella testa | 7.175 |
| Test | 89, tutti superati (9 nuovi) |
| File nuovi | `ml/neo/panderm.py`, `ml/tests/test_panderm.py` |

### Come leggere il codice di P4b
Nella pull request, in questo ordine:
1. `ml/neo/panderm.py`: la traduzione, con le tre differenze spiegate in cima;
2. `ml/neo/backbones.py`: le due righe nuove per scegliere tra "timm legge da solo" e "traduci PanDerm";
3. `ml/neo/data/sources.py`: la voce del catalogo, con la nota sull'impronta;
4. `ml/tests/test_panderm.py`: come si prova una traduzione senza scaricare 1,4 GB;
5. `ml/results/baselines_ham10000_validation.csv`: le righe nuove di PanDerm.

## Cosa resta del pacchetto 4
- **P4c, Derm Foundation.** Il modello di Google, pensato per le foto cliniche. Usa TensorFlow e immagini a 448 pixel, e richiede l'accesso con il token Hugging Face di Cesar.
- **Un confronto appaiato** tra i backbone, sulle stesse immagini rimescolate insieme, per dire se le differenze sono reali.
- **Duplicati con i dati di PanDerm:** controllare, se possibile, che le immagini di rosendahl non siano nei dati di pre-addestramento ⚠️.

## Guida al codice di P4a, in sette tappe
Questa parte spiega il codice nello stesso ordine del giro guidato della pull request #38. Per ogni file: a cosa serve, il percorso al suo interno, le poche righe da guardare e perché sono scritte così. I pezzi di codice sono brevi; i numeri di riga sono quelli della versione nella pull request.

### Prima di cominciare: tre cose di Python che tornano sempre
- **Un modulo è un file, una funzione è un'azione con un nome.** `def build(key)` vuol dire: "ecco un'azione che si chiama build e riceve il nome di un backbone". Quello che segue `return` è ciò che la funzione restituisce.
- **Le tabelle sono di pandas, i numeri di numpy.** Il registro è una tabella pandas, come un foglio Excel con una riga per immagine. I vettori sono una matrice numpy: 10.015 righe, una per immagine, e tante colonne quanti sono i numeri del vettore.
- **Le maschere di vero e falso.** Una riga come `frame["split"] == "train"` non sceglie nulla da sola: produce una colonna di 10.015 valori, vero dove l'immagine è di addestramento e falso altrove. Usata tra parentesi quadre, `vectors[train]`, tiene solo le righe "vere". È il modo in cui tutto il codice di P4 separa addestramento, validazione e test.

### Prima di cominciare: cos'è timm
Nel codice di P4 torna spesso la riga `import timm`. Vale la pena capire da dove viene.

**Cos'è.** timm è una **libreria**, cioè una raccolta di codice già scritto da altri che il nostro progetto usa.
- Il nome sta per **"PyTorch Image Models"**: modelli per le immagini scritti con PyTorch, la libreria di base delle nostre reti neurali.
- L'ha creata Ross Wightman nel 2019, come progetto aperto e gratuito; oggi è mantenuta insieme a Hugging Face, con licenza Apache 2.0.
- È lo standard di fatto nella ricerca sulle immagini: la usano molti articoli, compreso quello di PanDerm.
- La versione installata da noi, la 1.0.31, contiene 1.371 architetture e 1.826 versioni con pesi già addestrati.

**Da dove arriva nel progetto.**
1. È scritta tra le dipendenze in `ml/pyproject.toml`, la lista della spesa del progetto, come un `environment.yml` di conda.
2. Quando l'ambiente è stato creato con `uv`, timm è stata scaricata e installata in `~/.venvs/neo-helper-ml`, insieme a PyTorch; la versione esatta è fissata in `ml/uv.lock`.
3. Il codice la "chiama" con `import timm` in due file: `ml/neo/check.py`, fin dal pacchetto 1, per un piccolo modello di prova, e `ml/neo/backbones.py`, da P4, per i backbone.

**Cosa fa per noi.** Un modello è fatto di due cose separate:
- **l'architettura**, la forma della rete, come la **pianta di un edificio**;
- **i pesi**, i milioni di numeri imparati durante l'addestramento: **l'esperienza** del modello.

timm è un **catalogo di piante pronte**. Con `timm.create_model("vit_large_patch14_dinov2.lvd142m", num_classes=0, ...)` cerca la pianta con quel nome e costruisce l'edificio vuoto. `num_classes=0` toglie l'ultimo piano, il classificatore. `pretrained_cfg_overlay` dice da quale file prendere i pesi: il nostro, verificato con l'impronta. timm dà anche le istruzioni d'uso di ogni modello, per esempio la media e la dispersione dei colori: è da lì che `preprocess` prende la normalizzazione giusta.

**Il legame con Hugging Face.** I pesi di P4a stanno su Hugging Face sotto il nome `timm`, per esempio `timm/resnet50.a1_in1k`: li pubblicano gli autori stessi della libreria.

**Perché conta per PanDerm.** PanDerm non è nel catalogo di timm: gli autori hanno scritto la loro pianta, in un file loro. Ma è quasi identica al ViT-Large di timm, con tre piccole differenze: le posizioni dei tasselli calcolate con una formula invece che imparate, una costante dell'attenzione solo su due dei tre pezzi, e due piccoli fattori di scala in ogni blocco. Per questo prendiamo la pianta di timm e ci versiamo dentro i pesi di PanDerm, traducendo i nomi. Così non copiamo il loro codice, il che rispetta anche la licenza "ND", e PanDerm si usa come gli altri backbone. Una prova di equivalenza controlla la traduzione: stessa immagine nella loro pianta e nella nostra, stessi numeri in uscita.

### Tappa 1 — `ml/neo/backbones.py`: costruire il backbone e preparare l'immagine
**A cosa serve.** Trasforma un'immagine in un vettore, con un modello che non impara.

**Il percorso dentro il file**, dall'alto in basso:
1. `Backbone` e `BACKBONES`: una piccola scheda per ciascuno dei tre modelli, con il nome, la famiglia (CNN o ViT), su cosa è stato addestrato e la misura dei tasselli.
2. `weights_file`: dice dove stanno i pesi su disco, `~/neo-helper-data/weights/<nome>/model.safetensors`.
3. `build`: costruisce il modello.
4. `preprocess`: prepara l'immagine.
5. `describe`: legge i numeri dell'architettura, che finiscono nella dashboard.
6. `embed_images`: trasforma un elenco di immagini in vettori.
7. `cached_vectors`: calcola i vettori una volta sola e li salva.

**Le righe da guardare in `build`** (righe 81–104):

```python
options: dict = {"num_classes": 0}  # no classifier: the model returns a vector
...
options["pretrained_cfg_overlay"] = {"file": str(file)}
model = timm.create_model(backbone.timm_name, pretrained=pretrained, **options)
for parameter in model.parameters():
    parameter.requires_grad = False  # frozen: the weights never change
return model.eval()
```

- `num_classes: 0` toglie l'ultimo strato del modello, quello che sceglieva tra i mille oggetti di ImageNet. Senza di lui il modello restituisce il vettore che c'era subito prima.
- `pretrained_cfg_overlay` dice alla libreria timm: "prendi i pesi da **questo** file". È il file che abbiamo scaricato e verificato con l'impronta SHA-256. Senza questa riga timm scaricherebbe i pesi da internet, in una cartella nascosta, e non sapremmo con certezza quale versione ha usato. Se il file manca, poche righe sopra il programma si ferma e dice quale comando lanciare.
- `requires_grad = False` è il **congelamento**. Durante l'addestramento una rete aggiusta ogni peso un poco alla volta, seguendo il "gradiente". Qui diciamo a ogni peso: per te il gradiente non si calcola, non cambierai mai.
- `model.eval()` mette il modello in modalità uso. Alcuni strati si comportano diversamente in addestramento, per esempio spengono a caso dei collegamenti; in modalità uso il risultato è sempre lo stesso.

**Le righe da guardare in `preprocess`** (righe 107–117):

```python
transforms.Resize(INPUT_SIZE, interpolation=transforms.InterpolationMode.BICUBIC),
transforms.CenterCrop(INPUT_SIZE),
transforms.ToTensor(),
transforms.Normalize(mean=config["mean"], std=config["std"]),
```

Quattro passi, nell'ordine:
1. il lato corto diventa 224 pixel, mantenendo le proporzioni. Un'immagine di HAM10000, 600 per 450, diventa circa 299 per 224;
2. si ritaglia il quadrato centrale di 224 per 224. I bordi a destra e a sinistra si perdono, ma la lesione di solito è al centro;
3. l'immagine diventa una matrice di numeri tra 0 e 1;
4. i colori vengono normalizzati con la media e la dispersione **del modello**. ResNet-50 e DINOv2 usano i valori di ImageNet; ViT-B/16 un'altra coppia di valori. È come parlare a ogni modello nella lingua in cui ha imparato.

**Le righe da guardare in `cached_vectors`** (righe 185–208):

```python
vectors_path, uids_path = vectors_paths(key, source)
if vectors_path.is_file() and uids_path.is_file():
    if pd.read_csv(uids_path)["uid"].tolist() == frame["uid"].tolist():
        return np.load(vectors_path)
...
np.save(vectors_path, vectors)
frame[["uid"]].to_csv(uids_path, index=False)
```

- Per ogni backbone ci sono due file: i vettori (`.npy`) e l'elenco delle immagini (`_uids.csv`), nello stesso ordine.
- Se entrambi esistono **e** l'elenco salvato è identico, riga per riga, a quello del registro di oggi, i vettori si rileggono dal disco in un secondo.
- Altrimenti si ricalcolano e si salvano tutti e due i file.

**Perché è fatto così.** Calcolare i vettori di DINOv2 richiede 11 minuti, rileggerli un secondo. Ma un vettore riusato per l'immagine sbagliata sarebbe un errore silenzioso: il programma funzionerebbe e i risultati sarebbero falsi. Il confronto dell'elenco lo impedisce. Se domani il registro cambia, anche di una sola immagine o solo nell'ordine, i vettori si rifanno. Due test lo controllano: `test_vectors_are_saved_and_reused` e `test_one_vector_per_image_in_order`.

### Tappa 2 — `ml/neo/heads.py`: l'unica parte che impara
**A cosa serve.** Riceve i vettori e impara a riconoscere le sette diagnosi.

**Il percorso dentro il file:**
1. `DEFAULT_CS`: gli otto valori di C da provare.
2. `FittedHead`: il risultato, cioè la testa addestrata più la tabella di come è stato scelto C. Ha tre comodità: `c_at_edge` (la scelta è sul bordo della griglia?), `trained_parameters` (quanti pesi ha imparato), `predict_proba` (dà le probabilità).
3. `make_head`: costruisce una testa vuota per un valore di C.
4. `fit`: sceglie C e addestra.

**La testa** (righe 58–62):

```python
return make_pipeline(
    StandardScaler(),
    LogisticRegression(C=c, class_weight="balanced", max_iter=MAX_ITERATIONS),
)
```

Una **pipeline** è una catena: quello che esce dal primo anello entra nel secondo.
- `StandardScaler` **standardizza**: per ognuno dei numeri del vettore calcola la media e la dispersione sulle immagini di addestramento, poi sottrae la media e divide per la dispersione. Così tutti i numeri sono sulla stessa scala. Senza questo passo un numero che varia tra 0 e 100 peserebbe più di uno che varia tra 0 e 1, solo per l'unità di misura.
- `LogisticRegression` è la **regressione logistica multinomiale**. Per ogni diagnosi fa una somma pesata dei numeri del vettore, più una costante; poi trasforma le sette somme in sette probabilità che sommano a uno. Con DINOv2 sono 1.024 pesi per 7 diagnosi, più 7 costanti: 7.175 pesi in tutto.
- `class_weight="balanced"` dà a ogni immagine un peso inverso alla frequenza della sua classe. Un errore su un dermatofibroma, raro, costa circa sessanta volte un errore su un nevo. Senza, il modello imparerebbe che dire sempre "nevo" è quasi sempre giusto.
- `C` è la **regolarizzazione**. Durante l'addestramento il modello paga una piccola multa per ogni peso grande. Un C piccolo significa multa alta: pesi piccoli, modello prudente, che non insegue i dettagli delle singole immagini. Un C grande significa pesi liberi, con il rischio di imparare a memoria l'addestramento.

**La scelta di C** (righe 65–87):

```python
splitter = StratifiedGroupKFold(n_splits=folds, shuffle=True, random_state=seed)
fold_rows = list(splitter.split(vectors, diagnosis, groups=lesions))
for c in cs:
    for train, held_out in fold_rows:
        head = make_head(c).fit(vectors[train], diagnosis[train])
        predicted = head.predict(vectors[held_out])
        scores.append(balanced_accuracy_score(diagnosis[held_out], predicted))
...
best_c = float(table.loc[table["balanced_accuracy"].idxmax(), "C"])
model = make_head(best_c).fit(vectors, diagnosis)
```

- Le immagini **di addestramento**, e solo quelle, sono divise in cinque parti, o "fold". Il nome dice come: *stratified*, ogni parte ha le stesse proporzioni di diagnosi; *group*, le immagini della stessa lesione stanno sempre nella stessa parte.
- Per ogni valore di C: si addestra su quattro parti, si misura l'accuratezza bilanciata sulla quinta, e si ripete cinque volte cambiando la parte tenuta da parte. Otto valori per cinque parti fanno 40 piccoli addestramenti per backbone.
- Vince il C con la media più alta. Poi la testa viene addestrata un'ultima volta su **tutto** l'addestramento con quel C.

**Perché è fatto così.**
- *Per lesione:* se due foto della stessa lesione finissero una in addestramento e una nella parte di misura, il modello la riconoscerebbe invece di diagnosticarla, e C sembrerebbe migliore di quanto è.
- *Solo nell'addestramento:* se scegliessimo C guardando la validazione, la validazione smetterebbe di essere una misura onesta, perché l'avremmo usata per decidere. È la stessa ragione per cui il test resta chiuso fino alla fine.
- *La standardizzazione dentro la pipeline:* in ogni giro la media e la dispersione si calcolano sulle quattro parti di addestramento, non anche sulla quinta. È un dettaglio, ma evita che la parte di misura "suggerisca" qualcosa alla testa.
- *Il bordo della griglia:* `c_at_edge` è vero se il C scelto è il più piccolo o il più grande tra quelli provati. Vuol dire che il migliore potrebbe stare fuori. È l'errore della prima prova, che ora il programma segnala da solo.

### Tappa 3 — `ml/neo/metrics.py`: le misure, in codice semplice
**A cosa serve.** Dice quanto è brava una testa e quanto siamo sicuri di quel numero.

**Il percorso dentro il file:**
1. `malignancy_score`: il punteggio di malignità.
2. `specificity_at_sensitivity` e `partial_auc`: le due misure "cliniche".
3. `point_metrics`: tutte le misure su un insieme di immagini.
4. `bootstrap`: gli intervalli di confidenza.
5. `evaluate`: mette insieme le ultime due.

**Il punteggio di malignità** (righe 34–37):

```python
columns = [i for i, name in enumerate(classes) if name in MALIGNANT]
return probabilities[:, columns].sum(axis=1)
```

Cerca le colonne delle tre classi maligne (akiec, bcc, mel) e somma le loro probabilità, immagine per immagine. Se il modello dice "40% melanoma, 15% basocellulare, 5% cheratosi attinica", il punteggio è 0,60. È la conseguenza diretta della decisione del 17 novembre di contare akiec tra le maligne.

**La specificità a sensibilità fissata** (righe 40–44):

```python
fpr, tpr, _ = roc_curve(malignant, score)
return float(1 - fpr[tpr >= target].min())
```

- `roc_curve` prova tutte le soglie possibili sul punteggio. Per ognuna dice quale quota di tumori viene trovata (`tpr`, la sensibilità) e quale quota di benigni viene allarmata per niente (`fpr`, i falsi positivi).
- La seconda riga tiene solo le soglie che trovano almeno il 95% dei tumori, prende quella con meno falsi allarmi e restituisce `1 - fpr`, cioè la specificità.

In parole: "se non vogliamo perdere più di 5 tumori su 100, al meglio quanti benigni risparmiamo?".

**Il bootstrap** (righe 88–112), la parte da guardare con più attenzione:

```python
unique, inverse = np.unique(lesions, return_inverse=True)
rows_of = [np.flatnonzero(inverse == i) for i in range(len(unique))]
for _ in range(rounds):
    drawn = rng.integers(0, len(unique), len(unique))
    rows = np.concatenate([rows_of[i] for i in drawn])
    for name, value in metric(rows).items():
        values.setdefault(name, []).append(value)
...
(float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5)))
```

Riga per riga:
1. `np.unique` trova le lesioni diverse. Nella validazione sono 1.120, per 1.509 immagini.
2. `rows_of` è un elenco: per ogni lesione, le righe delle sue immagini. Una lesione con tre foto ha tre righe.
3. Il ciclo si ripete mille volte (`rounds`).
4. `drawn` estrae 1.120 lesioni **a caso, con reinserimento**: alcune escono due o tre volte, altre nessuna. È come pescare da un'urna rimettendo dentro ogni pallina.
5. `rows` raccoglie **tutte** le immagini delle lesioni estratte. Se una lesione esce due volte, tutte le sue foto entrano due volte.
6. Si ricalcolano tutte le misure su questo campione e si conservano.
7. Alla fine, per ogni misura, l'intervallo va dal valore al 2,5% a quello al 97,5% dei mille risultati. In mezzo c'è il 95%.

**Perché lesioni intere e non immagini.** Le foto della stessa lesione si somigliano e di solito ricevono la stessa risposta. Se rimescolassimo le immagini una per una, il programma crederebbe di avere 1.509 prove indipendenti, mentre ne ha circa 1.120. Gli intervalli verrebbero più stretti del vero: una sicurezza finta.

**Un limite da sapere.** Questo intervallo misura solo l'incertezza dovuta a **quali** immagini ci sono in validazione. Non misura quanto cambierebbe la testa addestrandola su altre immagini. Per la tesi va detto così.

### Tappa 4 — `ml/neo/baseline.py`: mettere insieme i pezzi
**A cosa serve.** È il comando `neo-baseline ham10000`. Per ogni backbone legge i vettori, addestra la testa, la misura sulla validazione e registra tutto.

**Il percorso dentro il file:**
1. `tracking_uri`: dove sta il database di MLflow.
2. `load_parts`: il registro con la colonna della divisione (`train`, `val`, `test`) e quella del bordo nero.
3. `subgroups`: le maschere dei sottogruppi.
4. `run_one`: una linea di base, dall'inizio alla fine.
5. `summary_rows`: trasforma i risultati in righe di tabella.
6. `log_to_mlflow`: scrive la prova nel quaderno degli esperimenti.
7. `main`: il comando vero e proprio, che chiama `run_one` per ogni backbone e stampa i risultati.

**Il cuore, `run_one`** (righe 70–88):

```python
vectors = backbones.cached_vectors(key, frame.drop(columns=["split"]), source)
train = (frame["split"] == "train").to_numpy()
valid = (frame["split"] == "val").to_numpy()
if not train.any() or not valid.any():
    raise ValueError("The split has no training or no validation images: ...")
head = heads.fit(vectors[train], frame.loc[train, "diagnosis"].to_numpy(), ...)
seen = frame.loc[valid].reset_index(drop=True)
probabilities = head.predict_proba(vectors[valid])
```

1. Si prendono i vettori di **tutte** le 10.015 immagini, test compreso. Stanno nello stesso file e nello stesso ordine del registro. Prenderli non vuol dire usarli.
2. Due maschere: `train` vera per le 7.005 immagini di addestramento, `valid` vera per le 1.509 di validazione. **Non esiste una maschera per il test**: nessuna riga di questo file la costruisce.
3. Se una delle due maschere è tutta falsa, il programma si ferma con un messaggio chiaro. È il controllo nato dall'errore di `validation` contro `val`.
4. La testa impara solo da `vectors[train]`.
5. Le probabilità si calcolano solo per `vectors[valid]`.

Le 1.501 immagini di test passano quindi dalla memoria del computer senza toccare né l'addestramento né la misura. Il loro unico ruolo, qui, è occupare il loro posto nell'elenco, così che l'ordine dei vettori resti quello del registro.

**I sottogruppi** (righe 58–67). Ogni sottogruppo è una maschera sulla validazione: un centro, bordo nero sì o no, sola istologia. Per ognuno `run_one` richiama le misure con i loro intervalli. La testa è sempre la stessa, addestrata una volta: cambia solo il gruppo di immagini su cui la si guarda.

**Dove finisce tutto.**
- In MLflow: i parametri (backbone, C, numero di pesi), le misure principali, e quattro file allegati. Sono le previsioni su ogni immagine di validazione, la tabella della scelta di C, tutte le misure in tabella e i risultati completi.
- In `ml/results/baselines_ham10000_validation.csv`: una riga per backbone, sottogruppo e misura. Se si rilancia un solo backbone, le righe degli altri restano.

### Tappa 5 — `ml/tests/test_baseline.py`: i test che proteggono le regole
**A cosa serve.** Controlla in automatico, ogni volta, che le regole delle tappe 2–4 siano rispettate. Usa solo dati inventati: nessuna immagine vera, nessun download, pochi secondi.

**I dati inventati.** Due funzioni li preparano:
- `separable_vectors` crea vettori in cui ogni diagnosi ha il suo "centro" nello spazio, con un po' di rumore intorno. Una testa lineare deve riuscire a separarli; se non ci riesce, qualcosa è rotto;
- `fake_frame` crea un piccolo registro con le colonne che servono: diagnosi, lesione, due centri finti ("north" e "south"), istologia, bordo nero, e la divisione con i nomi **veri** `train`, `val` e `test`.

**Il test più importante, `test_baseline_never_uses_the_test_part`** (righe 139–146):

```python
frame, vectors = fake_frame()
vectors[(frame["split"] == "test").to_numpy()] = np.nan  # any use of a test row would fail
monkeypatch.setattr(baseline.backbones, "cached_vectors", lambda *a, **k: vectors)
outcome = baseline.run_one("resnet50_in1k", frame, "fake", rounds=20)
validation = frame[frame["split"] == "val"]
assert outcome["results"]["all"]["images"] == len(validation)
assert outcome["predictions"]["uid"].tolist() == validation["uid"].tolist()
```

1. Si costruiscono i dati finti.
2. **L'avvelenamento:** i vettori delle righe di test diventano `NaN`, "non un numero". Qualunque calcolo che li tocca, una media, una standardizzazione, una regressione, si rompe o dà errore.
3. `monkeypatch` sostituisce, solo per questo test, la funzione che leggerebbe i vettori dal disco con una che restituisce quelli avvelenati.
4. Si lancia la linea di base vera, `run_one`, la stessa del comando.
5. Le due verifiche finali: le immagini misurate sono esattamente quelle di validazione, e le previsioni sono nello stesso ordine.

Se un giorno qualcuno, anche per sbaglio, facesse entrare il test nell'addestramento o nella misura, questo test fallirebbe subito.

**Gli altri test del file, in breve:**
- `test_baseline_uses_the_part_names_of_the_split`: i dati finti usano gli stessi nomi della divisione vera. È il test che è mancato la prima volta.
- `test_cross_validation_never_splits_a_lesion`: "spia" i fold durante la scelta di C e controlla che nessuna lesione sia da due parti.
- `test_head_learns_separable_classes`: la testa impara classi ben separate, con più del 95% di risposte giuste, e ha il numero di pesi atteso (16 × 7 + 7).
- `test_bootstrap_draws_whole_lesions_and_is_reproducible`: in ogni giro, una lesione entra sempre con tutte le sue foto; e con lo stesso seme il risultato è identico.
- `test_specificity_at_sensitivity_on_a_known_example` e `test_partial_auc_limits`: le misure confrontate con valori calcolati a mano. Un modello perfetto deve avere AUC parziale 0,2, uno casuale circa 0,02.
- `test_baseline_reports_the_subgroups` e `test_run_is_recorded_in_mlflow`: ci sono tutti i sottogruppi, i centri sommano al totale, e la prova finisce davvero nel database.

**Come lanciarli**, da qualsiasi cartella:

```bash
UV_PROJECT_ENVIRONMENT="$HOME/.venvs/neo-helper-ml" uv run --project ml pytest ml/tests/test_baseline.py
```

### Tappa 6 — La dashboard: la card "I risultati di P4a"
**Come aprirla.** Doppio clic su `docs/dashboard/neo_helper_M2.html`. Si apre nel browser e funziona senza connessione. In alto c'è la scheda **"Modelli e architettura"**; la card dei risultati è la terza, dopo l'architettura di Neo Helper e il percorso del pacchetto P4.

**Cosa si vede.**
- Una fila di bottoni per scegliere **una misura alla volta**: AUC maligno/benigno, specificità a sensibilità 95% o 90%, accuratezza bilanciata, AUC del melanoma. Sotto i bottoni, una frase dice cosa significa la misura scelta.
- Una tabella con una riga per sottogruppo: tutte le immagini, ogni centro, con e senza bordo nero, sola istologia. Accanto al nome, il numero di immagini e, tra parentesi, quante sono maligne.
- Una colonna per backbone: ResNet-50, ViT-B/16, DINOv2. In ogni casella il valore, l'intervallo tra parentesi quadre e una **barra**. La parte colorata della barra è l'intervallo su una scala da 0 a 1; la lineetta scura è il valore.

**Come leggerla.**
- Se le parti colorate di due backbone si sovrappongono molto, la differenza tra loro non è dimostrata. È il caso di ViT-B/16 e DINOv2.
- Una barra lunga vuol dire poche immagini o poche lesioni maligne in quel gruppo: il numero è incerto.
- Le righe sbiadite con ⚠️ hanno meno di 10 lesioni maligne: per le misure di malignità non vanno lette. Oggi è il caso di vidir_molemax, con 3.

**Da dove vengono i numeri.** Non sono scritti a mano: lo script `tools/build_dashboard_m2.py` li legge dalla tabella `ml/results/baselines_ham10000_validation.csv` scritta da `neo-baseline`. Se si rilancia la linea di base e poi lo script, la card si aggiorna da sola.

### Tappa 7 — Il diario: l'ultima voce e i due errori
**Dove.** `docs/diario.md`, in fondo, la voce del 30 novembre "P4a: prime linee di base con backbone congelati". È in italiano e riassume la sessione: cosa è stato fatto, i risultati, le decisioni, i prossimi passi.

**Perché i due errori sono scritti lì.** In una tesi gli errori trovati e corretti fanno parte del metodo: mostrano dove il procedimento può sbagliare e quale controllo lo impedisce adesso.

**Errore 1 — "validation" contro "val".**
- *Cosa è successo:* il file della divisione chiama la validazione `val`. Il primo codice cercava `validation`, la maschera `valid` era tutta falsa e la testa veniva misurata su zero immagini. Il programma si è fermato con un errore della libreria, prima di scrivere risultati: nessun numero sbagliato è uscito.
- *Perché il test non l'aveva visto:* i dati finti del test usavano anche loro `validation`. Il codice e il test sbagliavano nello stesso modo, quindi andavano d'accordo.
- *Cosa c'è ora:* nel codice, il controllo "se una parte è vuota, fermati e dillo" (tappa 4); nei test, `test_baseline_uses_the_part_names_of_the_split`, che confronta i nomi dei dati finti con quelli definiti dal modulo della divisione.
- *La lezione:* un test controlla davvero solo se i suoi dati finti "parlano" come quelli veri.

**Errore 2 — C sul bordo della griglia.**
- *Cosa è successo:* per DINOv2 e ResNet-50 la validazione incrociata aveva scelto C = 0,001, il valore più piccolo tra quelli provati. Quando la scelta cade sul bordo, il valore migliore potrebbe stare oltre, e non è mai stato provato.
- *Cosa c'è ora:* la griglia va da 0,0001 a 1, con otto valori, e `c_at_edge` fa stampare un avviso se la scelta cade di nuovo sul bordo (tappa 2).
- *L'effetto:* DINOv2 è passato a C = 0,003, con la specificità a sensibilità 95% salita da 0,60 a 0,64; ResNet-50 ha confermato 0,001, che ora sta dentro la griglia. Le prove vecchie restano in MLflow come storia.
- *La lezione:* quando si sceglie un'impostazione tra pochi valori, bisogna controllare che il vincitore non stia all'estremo.

## Parole nuove
- **Backbone:** il modello già addestrato che trasforma un'immagine in un vettore.
- **Congelato:** i suoi pesi non cambiano durante il nostro addestramento.
- **Vettore:** la fila di numeri che riassume un'immagine.
- **Testa:** il piccolo classificatore che impara dai vettori.
- **Regressione logistica:** il classificatore lineare più semplice; dà una probabilità per ogni classe.
- **Regolarizzazione (C):** quanto si lasciano liberi i pesi della testa.
- **Validazione incrociata:** scegliere un'impostazione addestrando e misurando a turno su parti diverse dell'addestramento.
- **AUC:** la probabilità di mettere una maligna sopra una benigna, prese a caso.
- **Specificità a sensibilità fissata:** quanti benigni si risparmiano, a parità di tumori trovati.
- **Bootstrap:** rifare la misura su campioni rimescolati, per sapere quanto è incerta.
- **MLflow:** il quaderno degli esperimenti.
- **Maschera:** una colonna di vero e falso che dice quali righe tenere.
- **Pipeline:** una catena di passaggi, dove l'uscita di uno è l'entrata del successivo.
- **Fold:** una delle parti in cui si divide l'addestramento per la validazione incrociata.
- **timm:** la libreria di Python che contiene le architetture dei modelli per immagini e sa riempirle di pesi.
- **Checkpoint:** il file con i pesi di un modello, salvato dagli autori.
- **Layer scale:** due fattori imparati per blocco che dosano quanto conta ogni pezzo del transformer.
- **Impronta (SHA-256):** un codice calcolato dal file; se cambia anche un solo byte, cambia tutto.
- **Confronto appaiato:** misurare due modelli sulle stesse immagini rimescolate insieme, per vedere la differenza tra loro e non solo i due risultati separati.
- **NaN:** "non un numero"; qualunque calcolo che lo tocca si rompe. Nei test serve ad avvelenare le righe proibite.
