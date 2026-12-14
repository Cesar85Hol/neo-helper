# Yuceyalcin, Yilmaz e Temelkuran, 2026 — Un benchmark gerarchico dei foundation model per la dermatologia

- **Dove:** preprint, [arXiv 2601.12382](https://arxiv.org/abs/2601.12382) (18 gennaio 2026) · DOI 10.48550/arXiv.2601.12382
- **Gruppo:** Yildiz Technical University (Istanbul) e Imperial College London
- **Testo letto:** testo completo dalla versione HTML di arXiv (v1). **Non lette** le tabelle supplementari (S2, S4–S13), dove ci sono i risultati di ogni testa e le griglie degli iperparametri ⚠️.

## In una frase
Dieci foundation model congelati (generali, medici e dermatologici, PanDerm compreso), con sei teste diverse sopra, su 12.345 immagini dermoscopiche: nessun backbone vince dappertutto, e la **testa non lineare (MLP)** è quasi sempre la migliore, seguita da XGBoost.

## Cosa hanno fatto
- **Dati:** DERM12345, 12.345 immagini dermoscopiche dalla Turchia, 40 sottoclassi raggruppate in 15 classi e 5 superclassi. Divisione per **paziente**: 9.860 addestramento, 2.485 test.
- **Backbone congelati (12 varianti):** DINOv2 (Base, Giant), DINOv3, CLIP (Base, Large), ResNet-50; MedSigLIP, BiomedCLIP, MedImageInsight; MONET, PanDerm (Base, Large), Derm Foundation.
- **Sei teste:** kNN, regressione logistica, SVM, random forest, **MLP**, XGBoost. Iperparametri scelti con 5 fold stratificati dentro l'addestramento, ottimizzando l'accuratezza bilanciata. Ogni fold dà un modello: la testa finale è un insieme di 5.
- **Misura principale:** F1 pesato.

## Risultati
- **40 sottoclassi:** in testa MedSigLIP (69,8), Derm Foundation (69,5) e MONET (69,3); DINOv2 Giant 68,0; PanDerm Base 64,1.
- **Maligno/benigno:** in testa MedImageInsight (97,5); PanDerm Base 95,6.
- **Teste:** "quasi sempre" la MLP è la migliore, poi XGBoost. Il kNN resta indietro, soprattutto con vettori grandi (Derm Foundation, 6.144 numeri: kNN 62,1 contro MLP 69,5). L'unico confronto con numeri nel testo: MedSigLIP con MLP 69,8, con SVM 46,9.
- **PanDerm Large va malissimo** (36,7 sulle sottoclassi, peggio di PanDerm Base). Gli autori ipotizzano che il checkpoint pubblico sia "difettoso".

## Lettura critica
1. **Il caso PanDerm Large.** Noi abbiamo verificato che lo stesso checkpoint, caricato correttamente, dà vettori identici al codice degli autori, ed è il migliore dei nostri quattro backbone. Un risultato così basso fa pensare a un problema di caricamento: per esempio pesi lasciati a caso con `strict=False`, o la layer scale non attivata. È un'ipotesi nostra ⚠️, ma mostra quanto conti il controllo rigoroso del caricamento.
2. **Scelta della testa sul test?** Riportano "la prestazione migliore" tra le teste, senza dire se la scelta è fatta sulla validazione o sul test. Se sul test, i numeri sono ottimistici.
3. **Contraddizioni interne.** La discussione dice sia che le teste lineari battono kNN e random forest, sia che "la testa lineare non basta". Senza le tabelle supplementari non si può capire di quanto la MLP superi la regressione logistica.
4. **Misura.** L'F1 pesato premia le classi grandi; noi usiamo l'accuratezza bilanciata.

## Cosa porto in Neo Helper
- Nel pacchetto P4d: confrontare le stesse famiglie di teste (lineare, MLP, kNN, SVM, alberi), con gli iperparametri scelti solo dentro l'addestramento e la scelta della testa fatta sulla validazione, mai sul test.
- Riportare tutte le teste, non solo la migliore.
- Il benchmark conferma che serve un **confronto appaiato** tra le teste, sulle stesse immagini.
