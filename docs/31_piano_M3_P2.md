# 31 — Milestone 3, pacchetto 2: calibrazione e "non so" (piano)

> Piano del pacchetto M3-P2 (issue #17, RQ2), scritto il 1 gennaio 2027 **prima di calcolare qualunque risultato di P2**. Cesar ha confermato le decisioni il 2 gennaio 2027, prima di ogni calcolo. Ogni modifica successiva si scrive in coda con data e motivo.

## In una frase
Il modello è scelto: PanDerm congelato con la logistica. Ora chiediamo: **le sue probabilità sono oneste, quale soglia usiamo per non perdere tumori e quando deve rispondere "non so"?**

## Le tre domande
| Domanda | Come si risponde |
|---|---|
| Quando dice 80%, ha ragione 8 volte su 10? | **Calibrazione** |
| Da quale punteggio una lesione è sospetta? | **Soglia** con una quota massima di tumori mancati |
| Quando è meglio non decidere? | **"Non so"**: zona incerta tra due soglie, più un controllo delle immagini insolite |

## Chi vede quali dati
| Dati | Immagini | Lesioni | Uso in P2 |
|---|---|---|---|
| Validazione di HAM10000 | 1.509 | 1.120 (175 maligne) | **Fissare** temperatura e soglie |
| ISIC 2018 | 1.511 | 1.222 (213 maligne) | **Controllare**, senza ritoccare nulla |
| Collezioni esterne | varie | varie | Solo il controllo delle immagini insolite; i risultati diagnostici sono di P3 |
| Test di HAM10000 | 1.501 | – | **Chiuso** fino a P3 |

⚠️ Validazione e ISIC 2018 sono già servite per scegliere il modello in P1. I risultati di P2 possono quindi essere un po' ottimisti: la prova pulita resta P3.

## 1. Calibrazione
Il modello scelto corregge lo squilibrio tra le diagnosi: ragiona **come se le 7 diagnosi fossero ugualmente frequenti**. Serve a riconoscere le rare, ma gonfia la probabilità di tumore rispetto a un ambulatorio vero, dove i nevi sono molti di più. Quindi teniamo due letture degli stessi punteggi:
- **per ordinare e scegliere la diagnosi:** quella attuale;
- **per dire una probabilità:** si rimettono le frequenze dei dati di addestramento e si controlla quella.

Confrontiamo tre versioni: nessuna correzione; **temperatura** (un solo numero che rende il modello più o meno sicuro); temperatura più un aggiustamento per diagnosi (8 numeri).

**Regola:** si sceglie in validazione con 5 parti divise per lesione, per log-loss. Una versione più ricca vince solo se migliora di almeno 0,01; altrimenti resta la più semplice.

**Misure:** log-loss, errore di calibrazione (ECE, 15 gruppi con lo stesso numero di casi) e diagramma di affidabilità, per le 7 diagnosi e per maligno/benigno.

⚠️ La probabilità dipende da quanti tumori vede un centro. Un numero calibrato qui non lo è automaticamente altrove: in P3 si misura quanto si rompe.

## 2. Soglie e "non so"
Sul punteggio di malignità, due soglie danno tre risposte:

| Risposta | Quando | Come si fissa |
|---|---|---|
| **Non sospetta** | sotto la soglia bassa | al massimo il **5% delle maligne** può finire qui |
| **Non so, valuta lo specialista** | tra le due soglie | – |
| **Sospetta** | sopra la soglia alta | al massimo il **5% delle benigne** può finire qui |

È la **conformal prediction** separata per maligne e benigne: la garanzia vale in media, se i casi nuovi assomigliano a quelli di calibrazione. Le soglie si calcolano con la correzione per pochi dati, dando a ogni lesione lo stesso peso.

Accanto, per le 7 diagnosi, calcoliamo l'**insieme di diagnosi possibili** al 90%, con una soglia per ogni diagnosi. ⚠️ Dermatofibromi (15 immagini) e lesioni vascolari (20) sono pochissimi: la loro garanzia sarà debole, e va detto.

### Perché 5% e non 10%
Da P1 sappiamo già che il modello scelto, in validazione, riconosce come benigno il 71% delle benigne se deve trovare il 95% delle maligne, e il 77% se gliene basta il 90%. Su ISIC 2018 è 70% contro 76%. Accettare il doppio dei tumori mancati farebbe risparmiare solo circa 6 controlli ogni 100 lesioni benigne.

## 3. Immagini insolite
Un modello può essere sicuro anche davanti a qualcosa che non ha mai visto. Per accorgercene misuriamo quanto i vettori di una foto sono lontani dai 16 casi di addestramento più simili. Sopra il 99° percentile della validazione la risposta diventa "non so".

Lo proviamo su due casi:
- **carcinoma squamocellulare in dermoscopia**, diagnosi assente in HAM10000: 431 immagini di BCN20000;
- **foto cliniche**, non dermoscopiche: 656 di DDI e 665 di DDI-2.

Di questi dati si riporta solo la quota di "non so"; nessuna impostazione si sceglie guardandoli. ⚠️ Il test di BCN20000 su Figshare non ha diagnosi: le sue lesioni "sconosciute", previste nella issue, non si possono usare. Il carcinoma squamocellulare le sostituisce.

## 4. I melanomi di LoRA
In P1 LoRA riconosceva meno melanomi nella diagnosi più probabile, ma li ordinava meglio. Con la stessa procedura di soglie, su entrambi i modelli, controlliamo se la differenza sparisce. È un'analisi descrittiva: **non riapre la scelta di P1**.

## Quando P2 è riuscito
Su ISIC 2018, senza ritoccare nulla:
1. le maligne finite tra le "non sospette" sono al massimo il 5%; se l'intervallo al 95% supera quel valore, si scrive;
2. i "non so" sono al massimo il **30%** delle lesioni: oltre, lo strumento rimanda troppo;
3. la calibrazione scelta non peggiora la log-loss rispetto a nessuna correzione.

Ogni punto si riporta come raggiunto o non raggiunto. Le soglie non si cambiano dopo.

## Cosa serve
- **Download:** nessuno. **Addestramenti:** nessuno. Vettori e previsioni sono già su disco.
- **Calcoli:** minuti.
- **Codice:** un modulo nuovo con il suo comando e i suoi test.
- **A fine pacchetto:** dashboard della M3, riassunto, Word, schede, README, pull request.

## Decisioni di Cesar (2 gennaio 2027)
1. **Tumori mancati tra le "non sospette":** al massimo **5%**.
2. **"Non so":** al massimo **30%** delle lesioni.

## Precisazioni aggiunte prima dei calcoli (2 gennaio 2027)
- **Punteggio per le soglie:** la somma delle probabilità delle diagnosi maligne nella lettura attuale (diagnosi ugualmente frequenti), la stessa usata in P1. Lo stesso vale per gli insiemi di diagnosi.
- **Peso delle lesioni:** le quote delle tre risposte si calcolano dando a ogni lesione lo stesso peso, come le soglie. Sono queste a decidere se P2 è riuscito. Accanto si riportano le quote per immagine. La log-loss e l'ECE sono per immagine.
- **Ordine delle risposte:** una foto insolita riceve "non so" anche se il punteggio sarebbe fuori dalla zona incerta. I tre criteri si verificano sulla risposta completa.
- **Intervalli:** 1.000 ricampionamenti per lesione, a soglie ferme.
- **Immagini insolite:** media della distanza coseno dai 16 vettori di addestramento più vicini.
- **Dati esterni:** si riportano la quota di foto insolite e la quota totale di "non so", nient'altro.
- **LoRA:** si confrontano solo le due soglie, senza il controllo delle immagini insolite, che usa i vettori congelati.

## Risultato (2 gennaio 2027)
I tre criteri sono raggiunti su ISIC 2018: maligne tra le "non sospette" 3,2% [1,2; 5,7], "non so" 23,5% [21,3; 25,7], log-loss invariata perché la regola ha scelto la versione senza correzione. L'intervallo del primo supera il 5%. Un ricalcolo con codice indipendente dà le stesse soglie e le stesse quote. Tutto in [32_riassunto_M3_P2.md](32_riassunto_M3_P2.md) e in `ml/results/calibration_*`.
