# 28 — Milestone 3, pacchetto 1: fine-tuning e scelta del modello

> Riassunto del pacchetto M3-P1 (issue #15), chiuso il 1 gennaio 2027. Il piano con la regola e tutti i numeri è in [27_piano_M3_P1.md](27_piano_M3_P1.md). La versione interattiva è nella [dashboard della M3](dashboard/neo_helper_M3.html), scheda "LoRA spiegato".

## In una frase
Abbiamo provato ad adattare anche il backbone alle nostre immagini: **LoRA è promettente, ma non supera la regola che avevamo scritto prima, quindi resta PanDerm congelato con la logistica.**

## Da dove partiamo
Il modello della Milestone 2 ha due parti:
- **il backbone, PanDerm:** una rete grande già addestrata da altri su molte immagini di pelle. Trasforma la foto in una lista di numeri;
- **la testa, una regressione logistica:** un modello piccolo, addestrato da noi, che da quei numeri ricava la diagnosi.

"Congelato" vuol dire che il backbone non cambia. La domanda di P1 è: **se adattiamo anche il backbone, il modello migliora abbastanza da rinunciare alla semplicità?**

## LoRA, spiegato
### Il problema
PanDerm ha circa 303 milioni di pesi. Noi abbiamo 7.005 immagini di addestramento. Se lasciamo cambiare tutti i pesi, la rete può imparare le foto a memoria e dimenticare ciò che già sapeva.

### L'idea
LoRA vuol dire *low-rank adaptation*, adattamento a rango basso. I pesi originali restano fermi. Accanto a una matrice della rete si aggiunge una **piccola correzione**, e si addestra solo quella.

La matrice originale, W, riceve 1.024 numeri e ne restituisce 3.072. Una correzione completa avrebbe altrettanti pesi, circa 3,1 milioni. LoRA la costruisce invece con due matrici sottili:
1. **A** riduce i 1.024 numeri a 8;
2. **B** parte da quegli 8 e ricava la correzione di 3.072 numeri.

In formula: **uscita = W·x + B·(A·x)**.

Il numero 8 è il **rango**. Dice quanto può essere ricca la correzione. Funziona perché, per adattare una rete già istruita a un compito vicino, spesso basta una correzione semplice.

### Dove la mettiamo
Nella matrice dell'**attenzione** di tutti i 24 blocchi. È il punto in cui ogni pezzetto dell'immagine decide a quali altri pezzetti guardare.

### La partenza
B parte da zero, quindi all'inizio la correzione è nulla. Anche la testa parte dalla logistica del modello congelato. Prima di addestrare, il modello **è** quello congelato: ogni differenza viene dall'addestramento. Un test lo controlla.

### Quanto costa
| Strada | Pesi del backbone che cambiano | Memoria in addestramento | Esito |
|---|---|---|---|
| Congelato | 0 | – | **scelto** |
| LoRA, rango 8 | 786.432 (0,26%) | 8,7 GB | promettente, non confermato |
| Ultimi 4 blocchi | 50.395.136 (16,6%) | 3,3 GB | accuratezza bilanciata peggiore |
| Tutta la rete | 303.350.784 | – | non provata |

**Pochi pesi non vuol dire poca memoria.** Con LoRA il segnale di correzione deve attraversare all'indietro tutti i 24 blocchi; con gli ultimi 4 blocchi si ferma prima.

### Quando fermarsi
Abbiamo provato tre passi di apprendimento, cioè tre misure di quanto i pesi cambiano a ogni correzione, per 10 epoche. Un'epoca è una passata completa sulle immagini. Il punto migliore è il passo 0,0003 alla **terza epoca**. Dopo, l'errore sulle immagini tenute da parte risale: il modello comincia a imparare a memoria.

Articolo originale: Hu et al., *LoRA: Low-Rank Adaptation of Large Language Models*, ICLR 2022, DOI 10.48550/arXiv.2106.09685. ⚠️ Non abbiamo ancora scritto una scheda di lettura: qui LoRA è descritto come l'abbiamo realizzato nel codice.

## La regola, scritta prima dei risultati
Un modello riaddestrato sostituisce quello congelato solo se, **sia in validazione sia su ISIC 2018**:
- ha un'accuratezza bilanciata più alta in almeno il 95% dei ricalcoli, fatti ripescando a caso le lesioni;
- non peggiora l'AUC maligno/benigno di oltre 0,01.

L'accuratezza bilanciata è la media delle lesioni riconosciute in ciascuna delle 7 diagnosi, così le rare contano quanto i nevi.

## I risultati
| Modello | Acc. bilanciata, validazione | Acc. bilanciata, ISIC 2018 | AUC maligno, validazione | AUC maligno, ISIC 2018 |
|---|---|---|---|---|
| **PanDerm congelato + logistica (scelto)** | 0,785 | 0,760 | 0,929 | 0,924 |
| PanDerm congelato + testa ad attenzione | 0,828 | 0,771 | 0,934 | 0,932 |
| PanDerm, ultimi 4 blocchi | 0,736 | 0,727 | 0,935 | 0,929 |
| PanDerm con LoRA | 0,807 | 0,796 | 0,942 | 0,940 |
| DINOv2 congelato + logistica | 0,713 | 0,700 | 0,911 | 0,900 |
| DINOv2 con LoRA | 0,760 | 0,745 | 0,933 | 0,923 |

LoRA è avanti nel 97,8% dei ricalcoli su ISIC 2018, ma solo nell'**85,2%** in validazione. Serviva il 95% su entrambi.

## Cosa abbiamo imparato
1. **LoRA ordina meglio i casi, ma riconosce meno melanomi** se si prende la diagnosi più probabile: dal 73,5 al 67,5% in validazione, dal 67,8 al 60,2% su ISIC 2018. La sua AUC del melanoma però sale: è anche una questione di soglie, tema di P2.
2. **La testa ad attenzione non si conferma.** Il vantaggio passa da 0,043 in validazione a 0,011 su ISIC 2018.
3. **Riaddestrare gli ultimi 4 blocchi peggiora** l'accuratezza bilanciata.
4. **DINOv2 con LoRA guadagna circa 0,046** su entrambi gli insiemi. Resta un po' sotto PanDerm, ma ha una licenza libera.
5. **Il ritaglio sulla lesione non entra**, però migliora l'AUC maligno/benigno. Si riprova in P6.

⚠️ I dati sui melanomi sono stati guardati dopo la scelta: aiutano a capire, non la cambiano.

## I limiti
- ISIC 2018 viene in gran parte dagli stessi centri di HAM10000: conferma la scelta, non è un test esterno.
- Abbiamo provato un solo rango, tre passi e un solo quinto di dati per sceglierli.
- DINOv2 usa le impostazioni scelte per PanDerm.
- I pesi di PanDerm modificati non si condividono (CC BY-NC-ND).
- Il test di HAM10000 non è stato aperto: resta chiuso fino a P3.

## Cosa passa a P2
Il modello è scelto. Ora bisogna capire **se le sue probabilità sono oneste, quale soglia usare per non perdere melanomi e quando deve rispondere "non so"**.
