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
| Test ufficiale ISIC 2018 Task 3 | circa 1.500 | **Confermare** la scelta. Mai usato, nessuna lesione in comune con HAM10000 |
| Test di HAM10000 | 1.501 | **Chiuso** fino a P3 |

⚠️ ISIC 2018 servirà poi anche a calibrare in P2: questo doppio uso va dichiarato. Viene in gran parte dagli stessi centri di HAM10000 ⚠️, quindi conferma la scelta ma non è un test esterno.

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

## Prove dei tempi
Da riempire con le misure, prima di lanciare i calcoli lunghi.
