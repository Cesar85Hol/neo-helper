# 15 — Milestone 2, pacchetto 4: le baseline con backbone congelati

> Riassunto del solo pacchetto P4 della Milestone 2, scritto per essere letto o ascoltato senza aprire il codice. Aggiornato al 1° dicembre 2026: è fatta la prima parte, **P4a**, con i tre backbone a licenza libera.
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
- **P4b**, PanDerm, il modello specifico per la dermatologia: da fare;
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

## Cosa resta del pacchetto 4
- **P4b, PanDerm.** È il candidato principale per RQ1, perché è addestrato su più di 2 milioni di immagini di pelle. Ma i pesi sono su Google Drive senza impronta, e serve il codice degli autori: va valutato insieme prima di scaricare.
- **P4c, Derm Foundation.** Il modello di Google, pensato per le foto cliniche. Usa TensorFlow e immagini a 448 pixel, e richiede l'accesso con il token Hugging Face di Cesar.
- **La domanda per PanDerm:** un modello di dermatologia riduce la distanza tra il risultato complessivo e quello sulle sole diagnosi istologiche? Se sì, guarda di più la lesione e meno il centro.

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
