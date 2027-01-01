# 27 — Milestone 3, pacchetto 1: fine-tuning e scelta del modello (piano)

> Piano del pacchetto M3-P1 (issue #15), scritto il 31 dicembre 2026 **prima di vedere qualunque risultato**. Candidati, impostazioni e regola di scelta sono fissati qui. Se qualcosa cambia dopo, si scrive in fondo, con la data e il motivo.

## In una frase
Finora PanDerm è rimasto congelato e abbiamo addestrato solo la testa. Qui proviamo a riaddestrarne una parte e chiediamo: **il guadagno è abbastanza chiaro da rinunciare alla semplicità del modello congelato?**

## I candidati
| Sigla | Modello | Che cosa si addestra | Stato |
|---|---|---|---|
| **A** | PanDerm congelato + logistica con logit adjustment | 7 mila pesi | pronto (M2): riferimento, 0,785 |
| **B** | PanDerm congelato + testa ad attenzione (`attentive_reg`) | 1,1 milioni di pesi | pronto (M2): candidata, 0,828, da confermare |
| **D** | PanDerm, **ultimi 4 blocchi** su 24 + testa | circa 50 milioni | da addestrare |
| **E** | PanDerm con **LoRA** su tutti i blocchi + testa | circa 0,8 milioni | da addestrare |
| **F** | DINOv2 con la ricetta migliore tra D ed E | come D o E | percorso con licenza libera |

**LoRA** (*low-rank adaptation*) lascia fermi i pesi originali e aggiunge a ogni blocco una piccola correzione imparata.

Accanto c'è una prova a parte, **C, il ritaglio sulla lesione**: stesso modello di A, ma con l'immagine ritagliata usando le maschere di HAM10000 che abbiamo già. Serve a capire se la segmentazione (P6) aiuta anche la classificazione.

## La ricetta del fine-tuning
- **Testa:** lineare, su token di classe + media dei tasselli (in M2 era il vettore singolo migliore).
- **Partenza:** la testa parte dalla logistica già addestrata sui vettori congelati. Quindi al passo zero il modello **è** quello congelato, e ogni differenza viene dal fine-tuning.
- **Squilibrio tra classi:** come nel riferimento, addestramento sulle frequenze vere e logit adjustment in previsione.
- **Variazioni casuali delle immagini:** ritagli tra il 70 e il 100% dell'area, ribaltamenti, rotazioni di 90 gradi, piccole variazioni di luce e colore. La tinta non si tocca, perché in dermoscopia il colore è un segno clinico.
- **Ottimizzazione:** AdamW, un breve avvio graduale, poi passo che scende a coseno, al massimo 10 epoche.

| Ricetta | Passi di apprendimento provati | Fissi |
|---|---|---|
| D, ultimi 4 blocchi | 0,00001 · 0,00003 · 0,0001 | weight decay 0,05 |
| E, LoRA | 0,0001 · 0,0003 · 0,001 | rango 8, solo sull'attenzione |

## Chi vede quali dati
| Dati | Immagini | A cosa servono in P1 |
|---|---|---|
| Addestramento di HAM10000 | 7.005 | Addestrare. Un quinto, **diviso per lesione**, si tiene da parte per scegliere passo ed epoche |
| Validazione di HAM10000 | 1.509 | Confrontare i candidati già fissati |
| Test ufficiale ISIC 2018 Task 3 | circa 1.500 | **Confermare** la scelta. Mai usato; vedi la precisazione in fondo sulle lesioni in comune |
| Test di HAM10000 | 1.501 | **Chiuso** fino a P3 |

⚠️ ISIC 2018 servirà poi anche a calibrare in P2: questo doppio uso va dichiarato. Viene in gran parte dagli stessi centri di HAM10000 (1.195 immagini su 1.511; le altre 316 sono segnate "external"), quindi conferma la scelta ma non è un test esterno.

## La regola di scelta
1. **Impostazioni:** per D ed E si prendono il passo e l'epoca con la **log-loss bilanciata** più bassa sul quinto tenuto da parte. Poi si riaddestra su tutte le 7.005 immagini con tre semi. Il modello che conta è quello del **primo seme, 2026**; gli altri due dicono quanto il risultato balla. La media dei tre si riporta, ma non decide: triplicherebbe il tempo per caso (RQ6).
2. **Congelati, A o B:** B sostituisce A solo se su ISIC 2018 ha un'accuratezza bilanciata più alta in almeno il **95%** dei rimescolamenti appaiati per lesione.
3. **Fine-tuning o congelato:** il migliore tra D ed E in validazione sostituisce il congelato scelto solo se, **sia in validazione sia su ISIC 2018**:
   - è avanti in accuratezza bilanciata in almeno il 95% dei rimescolamenti;
   - la sua AUC maligno/benigno non è più bassa di oltre 0,01.
4. **In caso di dubbio vince il modello congelato:** è più veloce da adattare con pochi dati locali (RQ6).
5. **Ritaglio:** entra nel percorso solo se C batte A in almeno il 95% dei rimescolamenti in validazione. In quel caso la segmentazione va anticipata.

La log-loss bilanciata si riporta per tutti, ma non decide al punto 3: le probabilità si correggono in P2.

## Limiti già noti
- **La validazione è già stata usata** per scegliere il secondo giro della testa B in M2: per questo serve ISIC 2018.
- **Un solo quinto** invece di 5 fold per le impostazioni: con 5 fold il calcolo costerebbe cinque volte tanto. Le classi rare (df, 51 lesioni in addestramento) lo rendono rumoroso.
- **Griglia piccola:** tre passi per ricetta. Se il migliore è al bordo, si dice.
- I pesi di PanDerm modificati **non si pubblicano** (CC BY-NC-ND): restano in `NEO_DATA_DIR`.

## Prove dei tempi (31 dicembre 2026)
Pochi passi di addestramento per ricetta sulla GPU del Mac, senza salvare nulla (`neo-finetune timing`).

| Modello e ricetta | Gruppi da | Addestramento, per immagine | Previsione, per immagine | Memoria | Condizioni |
|---|---|---|---|---|---|
| PanDerm, ultimi 4 blocchi | 32 | **0,067 s** | 0,050 s | 5,4 GB | a batteria, macchina libera |
| PanDerm, LoRA | 32 | **0,126 s** | 0,055 s | 15,1 GB | a batteria, macchina libera |
| PanDerm, LoRA | 16 | **0,122 s** | 0,054 s | 8,7 GB | a batteria, macchina libera |
| PanDerm, ultimi 4 blocchi | 16 | 0,125 s | 0,090 s | 3,3 GB | con alimentatore |

**Il Mac va circa due volte più piano con l'alimentatore.** Il Risparmio energetico è attivo quando è in carica e spento a batteria. Lo si vede dalle impostazioni e dalle due misure degli ultimi 4 blocchi, che però differiscono anche nella dimensione dei gruppi ⚠️.

**DINOv2 non ha ancora una misura pulita:** le prove sono state disturbate da altri calcoli e dalla memoria piena. In M2 era 1,3 volte più lento di PanDerm in sola previsione; la stima qui sotto usa quel rapporto ⚠️.

### Stima dei calcoli lunghi, al massimo di 10 epoche
| Calcolo | Prove | Velocità normale |
|---|---|---|
| Scelta del passo, ultimi 4 blocchi | 3 | circa 4 ore |
| Scelta del passo, LoRA | 3 | circa 6 ore e mezza |
| Modelli finali, ultimi 4 blocchi | 3 semi | fino a 4 ore |
| Modelli finali, LoRA | 3 semi | fino a 7 ore |
| DINOv2 con la ricetta migliore | 3 semi | 5–10 ore ⚠️ |
| **Totale** | | **circa 26–31 ore** |

Con il Risparmio energetico attivo i tempi circa raddoppiano. Se l'epoca migliore arriva prima della decima, i modelli finali costano meno. Sono prove brevi: su ore di calcolo il Mac può rallentare per il calore ⚠️.

## Risultato della prova C: il ritaglio
Confronto appaiato in validazione, stessa testa (`logistic_la`), ritaglio quadrato con il 20% di margine (`neo-crop`). Il riferimento si riproduce esatto.

| Misura | Immagine intera | Ritaglio | Differenza | Ritaglio avanti |
|---|---|---|---|---|
| Accuratezza bilanciata | 0,785 | 0,800 | +0,014 [−0,013; +0,045] | 84,2% |
| AUC maligno/benigno | 0,929 | 0,940 | +0,011 [+0,003; +0,018] | 99,8% |
| Log-loss bilanciata (più bassa è meglio) | 0,584 | 0,520 | −0,064 | intervallo non calcolato |

**Per la regola 5 il ritaglio non entra:** serviva il 95% sull'accuratezza bilanciata, siamo all'84%. Il segnale sulla malignità però è costante. La regola non si cambia dopo aver visto il risultato; il ritaglio si riprova in P6, su dati diversi. ⚠️ Le maschere sono quelle pubblicate con il dataset: un segmentatore automatico, meno preciso, potrebbe dare di meno.

## Risultato della scelta del passo (1 gennaio 2027)
Misure sul quinto dell'addestramento tenuto da parte, per lesione. L'epoca 0 è il modello congelato, con la testa addestrata sugli altri quattro quinti. Tabelle complete: `ml/results/finetune_search_ham10000_panderm_large_{last_blocks,lora}.csv`.

| Ricetta | Passo | Epoca migliore (da 1 a 10) | Log-loss bilanciata | Accuratezza bilanciata |
|---|---|---|---|---|
| *Congelato* | – | 0 | *0,531* | *0,813* |
| D, ultimi 4 blocchi | **0,00001** | **1** | **0,595** | 0,798 |
| D | 0,00003 | 2 | 0,754 | 0,769 |
| D | 0,0001 | 3 | 0,703 | 0,771 |
| E, LoRA | 0,0001 | 3 | 0,518 | 0,838 |
| E, LoRA | **0,0003** | **3** | **0,502** | 0,833 |
| E | 0,001 | 2 | 0,549 | 0,829 |

- **D non migliora mai la log-loss del congelato**, in nessuna delle 30 epoche provate. Il passo scelto è il più piccolo della griglia, quindi al bordo. La griglia non si allarga.
- **E migliora poco:** log-loss 0,502 contro 0,531, accuratezza bilanciata 0,833 contro 0,813. Il passo scelto non è al bordo.
- **Dopo la terza epoca LoRA impara a memoria:** la loss di addestramento scende ancora, la log-loss sul quinto tenuto da parte risale.
- ⚠️ Il valore di E è il migliore di 30 misure sugli stessi dati, quindi un po' ottimista, e non ha un intervallo di confidenza. Non dice ancora se il fine-tuning batte il congelato: lo dicono validazione e ISIC 2018.

**Impostazioni fissate per la regola 1:** D con passo 0,00001 e 1 epoca; E con passo 0,0003 e 3 epoche.

### Nuova stima dei modelli finali
Calcolata dalla velocità misurata stanotte, tre semi per ricetta, comprese le previsioni su validazione e ISIC 2018.

| Calcolo | Tempo |
|---|---|
| D, ultimi 4 blocchi | circa 35 minuti |
| E, LoRA | circa 2 ore e mezza |
| F, DINOv2 con LoRA, se E resta la ricetta migliore | circa 3 ore (misurato: 0,167 s per immagine, 10,8 GB) |

## Risultato finale e scelta (1 gennaio 2027)
**Resta il modello congelato A: PanDerm + logistica con logit adjustment.** Tabelle: `ml/results/final_models_{metrics,paired}.csv`, scelta in `final_models_choice.json`. Per i modelli riaddestrati conta il seme 2026.

| Modello | Acc. bilanciata, validazione | Acc. bilanciata, ISIC 2018 | AUC maligno, validazione | AUC maligno, ISIC 2018 |
|---|---|---|---|---|
| **A**, congelato + logistica | 0,785 | 0,760 | 0,929 | 0,924 |
| **B**, congelato + testa ad attenzione | 0,828 | 0,771 | 0,934 | 0,932 |
| **D**, ultimi 4 blocchi | 0,736 | 0,726 | 0,935 | 0,929 |
| **E**, LoRA | 0,807 | 0,796 | 0,942 | 0,940 |
| DINOv2 congelato + logistica | 0,713 | 0,700 | 0,911 | 0,900 |
| **F**, DINOv2 con LoRA | 0,760 | 0,745 | 0,933 | 0,923 |

### La regola, passo per passo
| Confronto in accuratezza bilanciata | Validazione | ISIC 2018 | Esito |
|---|---|---|---|
| B contro A | (non conta) | +0,012 [−0,025; +0,046], avanti nel 75,0% | non basta: resta A |
| E contro A | +0,021 [−0,019; +0,061], avanti nell'**85,2%** | +0,036 [+0,002; +0,068], avanti nel 97,8% | serviva il 95% su entrambi: **resta A** |

L'AUC maligno/benigno di E non peggiora su nessuno dei due, quindi quel controllo è superato. Un ricalcolo indipendente, con 5.000 rimescolamenti diversi, dà lo stesso esito: E avanti nell'85,2% e nel 98,1%, B nel 74,3%.

### Che cosa impariamo
- **LoRA è promettente, ma non confermato in validazione.** È avanti ad A su entrambi gli insiemi e con tutti e tre i semi (accuratezza bilanciata 0,800–0,808 in validazione, 0,788–0,806 su ISIC 2018). In validazione nessun seme, e nemmeno la media dei tre, arriva al 95%.
- **LoRA ordina meglio i casi, ma nella diagnosi più probabile riconosce meno melanomi:** dal 73,5 al 67,5% in validazione e dal 67,8 al 60,2% su ISIC 2018. Scende anche `akiec`; guadagnano soprattutto i nevi. L'AUC del melanoma invece sale, quindi è anche una questione di soglie (P2).
- **La testa B non si conferma:** il vantaggio di 0,043 in validazione scende a 0,012 su ISIC 2018. La validazione era già servita per sceglierla.
- **Riaddestrare gli ultimi 4 blocchi peggiora** l'accuratezza bilanciata. I tre semi ballano molto (0,736–0,793 in validazione).
- **DINOv2 ci guadagna davvero:** con LoRA +0,047 in validazione e +0,045 su ISIC 2018 rispetto a DINOv2 congelato (avanti nel 97,8% e nel 100%). Resta sotto A di 0,026 e 0,015 in accuratezza bilanciata, con intervalli che comprendono lo zero. È il percorso con licenza libera.
- **Le probabilità di LoRA sono meno affidabili con il seme 2026:** log-loss bilanciata 0,620 contro 0,584 di A in validazione, 0,655 contro 0,633 su ISIC 2018.

⚠️ I confronti tra semi e i richiami per classe sono stati guardati **dopo** la scelta: descrivono, non decidono.

## Precisazioni aggiunte dopo il primo piano
- **2026-12-31 — gruppi da 16 immagini** per tutte le ricette. Il primo piano non lo diceva. Per LoRA 32 non è più veloce e occupa quasi il doppio della memoria.
- **2026-12-31 — DINOv2** usa il passo e le epoche scelti per PanDerm, senza una sua ricerca. Il confronto è quindi un po' a suo sfavore, e va detto.
- **2026-12-31 — ISIC 2018 e HAM10000, correzione.** Il piano diceva "nessuna lesione in comune", perché gli ID non coincidono. Era una prova vuota: gli ID del test hanno un altro formato (`HAMTEST_…` invece di `HAM_…`). Il controllo giusto è sulle immagini: con le miniature 32 × 32 e l'MD5 **non c'è nessuna copia** tra i due, né dentro ISIC 2018. ⚠️ Due foto diverse della stessa lesione non si vedrebbero così; ci affidiamo agli organizzatori della gara, che danno i due insiemi come separati.
- **2026-12-31 — ISIC 2018 ha 1.511 immagini** di 1.222 lesioni. Il file delle etichette ne elenca 1.512: `ISIC_0035068` non è nell'archivio ed è esclusa.
- **2027-01-01 — quando fermare i modelli finali.** Scritto prima di addestrarli: il passo segue la stessa discesa a coseno su 10 epoche usata nella ricerca, e ci si ferma all'epoca scelta. Accorciare la discesa sarebbe una ricetta mai provata.
- **2027-01-01 — "il migliore tra D ed E in validazione"** vuol dire accuratezza bilanciata più alta con il primo seme (2026). La stessa misura sceglie la ricetta di DINOv2. Scritto prima di addestrare i modelli finali.
- **2027-01-01 — A e B si riaddestrano** con le impostazioni scelte in M2, perché i modelli di M2 non erano stati salvati, solo le loro previsioni. Si controlla che in validazione diano gli stessi numeri.
- **2027-01-01 — DINOv2** si confronta sia con il riferimento A sia con DINOv2 congelato. È il percorso con licenza libera: la regola 3 riguarda solo PanDerm.
