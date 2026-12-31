# 25 — Data card dei registri (M2, pacchetto P6)

*Bozza del 2026-12-31, chiude il punto rimasto aperto della issue #13. La versione finale, con i modelli addestrati, sarà in M7 (M7.1).*

## 1. Che cos'è e da dove vengono i numeri

Una data card (Gebru et al. 2021, *Datasheets for datasets*) dice **chi e che cosa c'è in un dataset**: quante immagini, lesioni e pazienti; quali diagnosi e come sono confermate; quali fototipi, sedi, centri e paesi; con quale licenza. Senza data card un risultato non si può leggere bene. Un'AUC di 0,90 su un test senza fototipi V–VI non dice nulla sulle pelli scure.

Tutti i numeri qui sotto sono **contati dal registro comune**, non copiati dagli articoli. Li calcola il comando:

```bash
UV_PROJECT_ENVIRONMENT="$HOME/.venvs/neo-helper-ml" uv run --project ml neo-data datacard
```

Il comando scrive due file nella cartella dei registri, fuori dal repository:
- `data_card.json`, la scheda completa di ogni registro;
- `data_card.csv`, la tabella riassuntiva.

Quello che la fonte non dice è contato come **"sconosciuto"** e mai indovinato. Per esempio, HAM10000 non dà il fototipo: la scheda segna 100% sconosciuto, non "pelli chiare".

La dashboard della M2 (scheda **Dati**) mostra la tabella riassuntiva e, come esempio, la scheda completa di un registro a scelta.

## 2. Panoramica: 11 registri, 47.735 immagini

| Registro | Immagini | Lesioni | Pazienti | Modalità | Maligne | Istologia | Fototipo noto | Paese | Licenza |
|---|---|---|---|---|---|---|---|---|---|
| BCN20000 | 12.413 | 3.576 | – | dermoscopica | 55,1% | 49,1% | 0% | ES | CC BY 4.0 |
| DERM12345 | 12.345 | 12.345 | 1.627 | dermoscopica | 9,9% | 9,4% | 0% | TR | CC BY 4.0 |
| **HAM10000** (training) | 10.015 | 7.470 | – | dermoscopica | 19,5% | 53,3% | 0% | AT, AU | CC BY-NC 4.0 |
| MSKCC Skin Tone | 4.879 | 1.257 | 64 | dermoscopica + clinica | 0% | 0% | 100% | US | CC BY 4.0 |
| PAD-UFES-20 | 2.298 | 1.891 | 1.373 | smartphone | 79,2% | 58,4% | 65% | BR | CC BY 4.0 |
| Derm7pt | 2.013 | 1.011 | – | dermoscopica + clinica | 29,1% | 59,7% | 0% | – | CC BY-NC-ND 4.0 |
| HIBA | 1.635 | 1.257 | 628 | dermoscopica + clinica | 50,6% | 64,2% | 92,8% | AR | CC BY 4.0 |
| BALD | 666 | 666 | – | dermoscopica | 21,6% | 0% | 0% | – | CC BY-NC 4.0 |
| DDI-2 | 665 | 665 | 550 | clinica | 13,2% | 100% | 100% | US | Stanford DDI-2 RUA |
| DDI | 656 | 656 | – | clinica | 26,5% | 100% | 100% | US | Stanford RUA |
| Cheratosi cilene | 150 | 150 | – | dermoscopica | 0% | 100% | 0% | CL | CC BY 4.0 |

"–" nella colonna dei pazienti vuol dire che la fonte non dà un identificativo del paziente. Per questo la divisione resta **per lesione** (decisione del 2026-12-27).

## 3. Diagnosi nel vocabolario comune

| Registro | nv | mel | bkl | bcc | akiec | scc | df | vasc | altra benigna | altra maligna | altro |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BCN20000 | 4.206 | 2.857 | 1.138 | 2.809 | 737 | 431 | 124 | 111 | – | – | – |
| DERM12345 | 9.977 | 400 | 681 | 423 | 95 | 266 | 180 | 282 | – | 41 | – |
| HAM10000 | 6.705 | 1.113 | 1.099 | 514 | 327 | – | 115 | 142 | – | – | – |
| MSKCC Skin Tone | – | – | – | – | – | – | – | – | 4.879 | – | – |
| PAD-UFES-20 | 244 | 52 | 235 | 845 | 730 | 192 | – | – | – | – | – |
| Derm7pt | 1.150 | 501 | 137 | 84 | – | – | 40 | 58 | 29 | – | 14 |
| HIBA | 608 | 261 | 88 | 344 | 63 | 159 | 61 | 51 | – | – | – |
| BALD | 522 | 144 | – | – | – | – | – | – | – | – | – |
| DDI-2 | 118 | 4 | 82 | 15 | 33 | 9 | 21 | 21 | 335 | 27 | – |
| DDI | 143 | 21 | 80 | 49 | 32 | 25 | 22 | 29 | 208 | 47 | – |
| Cheratosi cilene | – | – | 150 | – | – | – | – | – | – | – | – |

Cosa salta all'occhio:
- **la quota di maligne cambia moltissimo**: 0% in MSKCC, 10% in DERM12345, 55% in BCN20000, 79% in PAD-UFES-20. Un valore predittivo o un'accuratezza semplice non si confrontano tra test diversi. Per questo in M3 si riportano AUC, sensibilità e specificità per registro;
- **lo spinocellulare (scc) manca in HAM10000**. Su BCN20000, PAD-UFES-20, HIBA e DERM12345 un modello allenato solo su HAM10000 non lo ha mai visto;
- **DDI e DDI-2 hanno molte "altre" diagnosi** (metà circa), fuori dalle sette classi di HAM10000. Su questi test conta soprattutto il punteggio maligno/benigno;
- **MSKCC Skin Tone** serve a misurare il tono della pelle, non a diagnosticare: tutte le lesioni sono "altra benigna".

## 4. Fototipi: il punto debole dei dati

| Registro | I | I–II | II | III | III–IV | IV | V | V–VI | VI | sconosciuto | Come è valutato |
|---|---|---|---|---|---|---|---|---|---|---|---|
| MSKCC Skin Tone | 789 | – | 950 | 794 | – | 783 | 813 | – | 750 | – | non indicato |
| PAD-UFES-20 | 153 | – | 876 | 392 | – | 62 | 10 | – | 1 | 804 | non indicato |
| HIBA | 117 | – | 1.100 | 275 | – | 25 | – | – | – | 118 | non indicato |
| DDI-2 | – | – | 22 | 296 | 169 | 166 | 12 | – | – | – | non indicato |
| DDI | – | 208 | – | – | 241 | – | – | 207 | – | – | di persona |
| tutti gli altri (HAM10000, BCN20000, DERM12345, Derm7pt, BALD, cileni) | – | – | – | – | – | – | – | – | – | 100% | – |

- **Il training (HAM10000) non ha fototipi.** Le pelli sono quasi certamente chiare (Austria e Australia), ma il registro non lo dice e non lo indoviniamo.
- **Le pelli V–VI con diagnosi vera sono poche:** 207 foto di DDI (V–VI), 12 di DDI-2 (V), 10 + 1 di PAD-UFES-20. MSKCC ha 1.563 immagini V–VI, ma senza diagnosi maligne. Le stime per le pelli scure in M3 avranno intervalli larghi, e bisogna scriverlo.
- **Le pelli asiatiche** (DDI-2) sono soprattutto III–IV. **Le pelli latinoamericane** (HIBA, PAD-UFES-20) sono soprattutto II–III.
- Solo DDI dice come è stato valutato il fototipo (di persona, da dermatologi). Gli altri non lo dicono, e la data card lo segna come "non indicato".

## 5. Come è confermata la diagnosi

| Registro | Istologia | Follow-up | Consenso | Microscopia confocale | Un solo esperto | Non indicato |
|---|---|---|---|---|---|---|
| BCN20000 | 6.097 | – | – | – | – | 6.316 |
| DERM12345 | 1.167 | – | – | – | – | 11.178 |
| HAM10000 | 5.340 | 3.704 | 902 | 69 | – | – |
| MSKCC Skin Tone | – | – | – | – | 4.879 | – |
| PAD-UFES-20 | 1.342 | – | 956 | – | – | – |
| Derm7pt | 1.202 | 591 | – | – | – | 220 |
| HIBA | 1.050 | – | 2 | – | – | 583 |
| BALD | – | – | – | – | – | 666 |
| DDI-2, DDI, cileni | 100% | – | – | – | – | – |

Per le analisi più severe si possono tenere **solo le diagnosi istologiche**: in P4b PanDerm passava da 0,77 a 0,87 di accuratezza bilanciata sulle sole istologiche di HAM10000. DDI, DDI-2 e i cileni sono tutti istologici; BALD e quasi tutto DERM12345 non dicono come è confermata la diagnosi.

## 6. Sesso, età, sedi, centri

| Registro | Femmine / maschi / sconosciuto | Età mediana (min–max) | Sedi più frequenti | Centri |
|---|---|---|---|---|
| BCN20000 | 5.840 / 6.499 / 74 | 60 (0–85) | tronco anteriore, testa e collo, arti inferiori | Hospital Clínic Barcelona |
| DERM12345 | sesso non indicato | età non indicata | acrale 896, il resto non indicato | un centro turco |
| HAM10000 | 4.552 / 5.406 / 57 | 50 (0–85) | dorso, arti inferiori, tronco | Vienna (3 serie), Rosendahl (Australia) |
| MSKCC Skin Tone | 2.598 / 2.254 / 27 | 60 (30–85) | tronco, arti superiori | MSKCC (New York) |
| PAD-UFES-20 | 753 / 741 / 804 | 60 (5–85) | testa e collo, arti superiori | UFES (Brasile) |
| Derm7pt | 1.038 / 975 / – | età non indicata | dorso, arti inferiori | atlante di dermoscopia |
| HIBA | 864 / 766 / 5 | 65 (5–85) | tronco, testa e collo | Hospital Italiano de Buenos Aires |
| BALD | 407 / 254 / 5 | 40 (0–85) | arti inferiori (acrali) | multicentrico BRAAFF |
| DDI-2 | 354 / 311 / – | età non indicata | testa e collo, arti | Stanford |
| DDI | sesso non indicato | età non indicata | sede non indicata | Stanford |
| Cheratosi cilene | 55 / 95 / – | 70 (20–85) | testa e collo, arti inferiori | PUC Chile |

In tutti i registri che la danno, l'età è **a intervalli di 5 anni** e tagliata a 85. "0" vuol dire "meno di 5 anni".

## 7. Licenze: cosa si può fare con ogni registro

| Licenza | Registri | Cosa vuol dire per il progetto |
|---|---|---|
| CC BY 4.0 | BCN20000 (Figshare), DERM12345, HIBA, MSKCC, PAD-UFES-20, cileni | uso libero, anche commerciale, citando la fonte |
| CC BY-NC 4.0 | HAM10000, BALD | solo non commerciale; vincola i pesi allenati su HAM10000 |
| CC BY-NC-ND 4.0 | Derm7pt | non commerciale, niente opere derivate distribuite |
| Stanford RUA e DDI-2 RUA | DDI, DDI-2 | ricerca non commerciale, niente ridistribuzione, **nessuna immagine nei documenti o nella dashboard** |

Le immagini non entrano mai nel repository. Restano in `NEO_DATA_DIR`, ciascuna con la sua licenza e la sua fonte scritte nel registro.

## 8. Cosa dice la data card per M3

1. **Risultati per registro, mai mescolati.** Quota di maligne, modalità e conferma sono troppo diverse da un registro all'altro.
2. **Analisi per fototipo solo dove c'è:** DDI, DDI-2, HIBA, PAD-UFES-20 e MSKCC (quest'ultimo per il tono, non per la diagnosi). Gli intervalli per V–VI saranno larghi.
3. **Analisi di sensibilità sulle sole diagnosi istologiche**, per ogni registro che le ha.
4. **Lo spinocellulare e le "altre" diagnosi** sono fuori dal vocabolario di HAM10000. Vanno lette con il punteggio maligno/benigno e, in M3, con il "non so".
5. **Clinica e smartphone** (DDI, DDI-2, PAD-UFES-20, metà di Derm7pt) sono un cambio di dominio rispetto alla dermoscopia del training: è la domanda RQ1/H1c.

## 9. Cosa manca per la data card finale (M7)

- Gli **artefatti** (penna, righello, bordo nero) sono contati per HAM10000 (P3), non ancora per i test esterni.
- La **segmentazione** non ha ancora un test esterno con maschere: PH2 è stato tolto, il candidato è ISIC 2018 Task 1.
- Per ogni modello finale, i **risultati per sottogruppo** (fototipo, sede, centro) accanto ai numeri di questa scheda.
