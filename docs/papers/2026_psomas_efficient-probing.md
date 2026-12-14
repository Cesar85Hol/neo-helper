# Psomas et al., 2026 — Attentive probing: leggere tutti i tasselli, non solo il token di classe

- **Dove:** ICLR 2026 · [arXiv 2506.10178](https://arxiv.org/abs/2506.10178) · DOI 10.48550/arXiv.2506.10178 · codice: github.com/billpsomas/efficient-probing
- **Gruppo:** Psomas, Christopoulos, Baltzi, Kakogeorgiou, Aravanis, Komodakis, Karantzalos, Avrithis, Tolias (Atene, Praga)
- **Testo letto:** testo completo dalla versione HTML di arXiv (v3, 18 febbraio 2026). I dettagli della ricetta di addestramento (appendice C.1) vengono da un riassunto automatico della pagina, non dal testo parola per parola ⚠️.

## In una frase
Quando un modello è stato pre-addestrato a **indovinare i pezzi nascosti** di un'immagine (*masked image modelling*, MIM), l'informazione utile non sta tutta nel token di classe ma è **sparsa nei tasselli**. Una testa lineare sul solo token di classe lo sottovaluta; una piccola testa ad attenzione che legge tutti i tasselli recupera molto, con pochi pesi in più.

## Cosa hanno fatto
- Confrontano tre modi di leggere un backbone congelato: **kNN**, **testa lineare sul token di classe** (*linear probe*) e **teste ad attenzione** (*attentive probing*), che imparano quali tasselli guardare.
- Propongono **Efficient Probing (EP)**: M "domande" imparate (da 8 a 64) che guardano direttamente i tasselli congelati, senza le matrici di proiezione delle teste ad attenzione classiche. Resta solo la proiezione dei valori, che è essenziale: togliendola si perdono 3 punti.
- Provano molti backbone: MAE, SimMIM, BEiTv2, CAPI (tutti MIM), DINO, iBOT, DINOv2, DINOv3, CLIP, SigLIP.

## Risultati (ImageNet-1k, accuratezza top-1)

| Backbone | kNN | Lineare (CLS) | EP | Guadagno |
|---|---|---|---|---|
| MAE ViT-B/16 | 46,1 | 67,7 | 75,6 | +7,9 |
| MAE ViT-L/16 | 58,2 | 76,0 | 79,3 | +3,3 |
| SimMIM ViT-B | — | 51,5 | 65,1 | +13,6 |
| CAPI ViT-L | — | 81,5 | 83,6 | +2,1 |
| DINOv2 ViT-L/14 | — | — | — | +0,4 |
| DINOv3 ViT-L/16 | — | — | — | +0,5 |

- **Modelli MIM:** guadagni grandi, più grandi per i modelli piccoli.
- **Modelli "joint embedding" come DINOv2:** guadagno quasi nullo (meno di 1 punto), perché il loro token di classe è già addestrato a riassumere l'immagine.
- EP raggiunge le teste ad attenzione più pesanti con meno pesi (per MAE ViT-B: 75,1% con 1,36 milioni di pesi, contro 1,95 milioni).

## Messaggi chiave per la tesi
1. **PanDerm è un modello MIM** (pre-addestramento CAE). Il nostro risultato di P4b, con la testa lineare sul token di classe, potrebbe **sottovalutarlo**. DINOv2, invece, dovrebbe guadagnare poco.
2. Il confronto "PanDerm contro DINOv2" di RQ1 è giusto solo se ogni backbone viene letto nel modo che gli conviene. Con la sola testa lineare il confronto è sbilanciato a favore dei modelli joint embedding.
3. Il kNN è molto sotto la testa lineare per i modelli MIM: non è un buon modo per misurarli.

## Cosa porto in Neo Helper
- Nel pacchetto P4d: una testa ad attenzione in stile EP sui tasselli congelati di PanDerm e DINOv2, confrontata con la testa lineare.
- Serve salvare i tasselli di ogni immagine (196 o 256 vettori invece di uno): circa 4–5 GB per backbone in mezza precisione.
- ⚠️ Nel lavoro gli autori usano anche augmentazioni (ritagli casuali, ribaltamenti) durante l'addestramento della testa. Con i tasselli salvati una volta sola non si possono fare: il nostro guadagno potrebbe essere un po' minore.
