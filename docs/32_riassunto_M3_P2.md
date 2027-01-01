# 32 — Milestone 3, pacchetto 2: calibrazione e "non so"

> Riassunto del pacchetto M3-P2 (issue #17, RQ2), 2 gennaio 2027. Il piano, scritto prima dei risultati, è in [31_piano_M3_P2.md](31_piano_M3_P2.md). La versione interattiva è nella [dashboard della M3](dashboard/neo_helper_M3.html), scheda "Soglie e «non so»".

## In una frase
Il modello ora dà **tre risposte invece di una**: non sospetta, sospetta, oppure "non so, valuta lo specialista". Su ISIC 2018, mai usato per fissare le soglie, **mette tra le non sospette il 3,2% delle lesioni maligne**, sotto il limite del 5% deciso da Cesar.

## Come nascono le tre risposte
Il modello dà a ogni foto un punteggio di malignità da 0 a 1. Due soglie lo dividono in tre zone:

| Punteggio | Risposta | Perché proprio lì |
|---|---|---|
| sotto 0,13 | **Non sospetta** | al massimo il 5% delle maligne può finire qui |
| tra 0,13 e 0,73 | **Non so, valuta lo specialista** | il modello non è abbastanza sicuro |
| sopra 0,73 | **Sospetta** | al massimo il 5% delle benigne può finire qui |

Le soglie sono state fissate sulla validazione con la **conformal prediction**: si guarda dove cadono i casi già noti e si sceglie il punto che ne lascia fuori al massimo il 5%. La promessa vale in media e solo se i pazienti nuovi assomigliano a quelli usati per fissarla.

C'è anche un secondo motivo per rispondere "non so": la foto è **insolita**, cioè troppo lontana dai casi di addestramento.

## Gli obiettivi, su ISIC 2018
| Obiettivo | Limite | Risultato | Esito |
|---|---|---|---|
| Maligne tra le "non sospette" | 5% | **3,2%** [1,2; 5,7] | raggiunto |
| Lesioni con risposta "non so" | 30% | **23,5%** [21,3; 25,7] | raggiunto |
| La calibrazione non peggiora la log-loss | – | uguale | raggiunto |

⚠️ L'intervallo del primo obiettivo arriva al 5,7%: il valore vero potrebbe superare il limite. Il terzo è raggiunto per forza, perché la regola ha scelto di non correggere.

## Che cosa succede a 100 lesioni
Su ISIC 2018, contando ogni lesione una volta:

| Lesioni | Non sospetta | Non so | Sospetta |
|---|---|---|---|
| Maligne | 3 | 27 | 70 |
| Solo melanomi | 4 | 31 | 65 |
| Benigne | 72 | 23 | 5 |

Le maligne mancate sono 9 lesioni su 213: 6 melanomi, 2 carcinomi basocellulari e 1 `akiec`. Alcune hanno più foto, e solo una parte delle foto riceve la risposta sbagliata.

**Attenzione ai melanomi:** il limite del 5% vale per tutte le maligne insieme. Per i soli melanomi la quota è il 4,2%, ma l'intervallo arriva all'8,4%.

## Le probabilità sono oneste?
Il modello ragiona come se le 7 diagnosi fossero ugualmente frequenti. Così riconosce meglio le rare, ma **esagera il rischio di tumore**: nel gruppo in cui dice in media 58%, le maligne sono 27 su 100.

Rimettendo le frequenze vere, lo scarto medio tra rischio dichiarato e reale scende dall'8,1% al 3,3%.

| Versione, su ISIC 2018 | Log-loss | Scarto medio del rischio |
|---|---|---|
| Diagnosi ugualmente frequenti | 0,610 | 8,1% |
| **Frequenze vere (scelta)** | 0,482 | 3,3% |
| + temperatura | 0,470 | 2,2% |
| + temperatura e aggiustamento per diagnosi | 0,468 | 1,8% |

La temperatura aiuta un po', ma in validazione migliora la log-loss di 0,005: meno dello 0,01 che avevamo fissato. Resta la versione più semplice. Su ISIC 2018 il guadagno sarebbe stato 0,012: lo scriviamo, ma la regola non si cambia dopo.

**In pratica:** il punteggio attuale serve per le soglie; quando si mostra una probabilità al medico si usa la versione con le frequenze vere.

## Le foto insolite
| Foto | Numero | Insolite | "Non so" in tutto |
|---|---|---|---|
| ISIC 2018 | 1.511 | 2% | 27% |
| Carcinoma squamocellulare, diagnosi mai vista | 431 | 32% | 67% |
| Foto cliniche, DDI | 656 | 100% | 100% |
| Foto cliniche, DDI-2 | 665 | 100% | 100% |

Qui le quote sono per foto, non per lesione.

- **Riconosce sempre un tipo di foto sbagliato:** una foto clinica al posto di una dermoscopica.
- **Riconosce poco una malattia nuova:** solo un terzo dei carcinomi squamocellulari. Il resto dei "non so" viene dalla zona incerta.
- ⚠️ **Scatta spesso anche su altri centri.** In un controllo fatto dopo i risultati, è insolito il 23% delle foto dermoscopiche di BCN20000, il 35% di Derm7pt e il 40% di HIBA. In P3 i "non so" potrebbero quindi superare il 30%.

## L'insieme delle diagnosi possibili
Accanto alle tre risposte, il modello può dare un elenco breve di diagnosi che dovrebbe contenere quella vera 90 volte su 100. Su ISIC 2018 la contiene nell'89% dei casi, con 1,6 diagnosi in media.
⚠️ Le lesioni vascolari scendono al 74%: la loro soglia nasce da 20 foto soltanto.

## I melanomi di LoRA
In P1 LoRA ne riconosceva meno, e ci chiedevamo se fosse solo una questione di soglie. Con le stesse regole, e senza il controllo delle foto insolite, i melanomi finiti tra le "non sospette" su ISIC 2018 sono il 7,6% con LoRA e il 5,1% con il modello congelato. Gli intervalli si sovrappongono, quindi non possiamo dire che LoRA sia peggiore; di certo **non mostra un vantaggio**. La scelta di P1 resta.

## I limiti
- Validazione e ISIC 2018 erano già serviti a scegliere il modello: questi numeri possono essere un po' ottimisti.
- ISIC 2018 viene in gran parte dagli stessi centri dei dati di addestramento. Altrove le soglie vanno ricontrollate.
- La probabilità dipende da quanti tumori vede un centro.
- I fototipi non sono stati controllati: né validazione né ISIC 2018 li riportano. È un compito di P3.
- Il test di BCN20000 su Figshare non ha diagnosi: abbiamo usato il carcinoma squamocellulare al suo posto.

## Cosa passa a P3
Soglie e calibrazione sono fissate. P3 le prova **senza ritoccarle** sul test di HAM10000, ancora chiuso, e sugli altri ospedali. Le domande più importanti: i tumori mancati restano sotto il 5%? Quanto crescono i "non so"? Cambia qualcosa con il fototipo?
