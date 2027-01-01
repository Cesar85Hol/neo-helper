# 29 — Dashboard della Milestone 3 (in corso)

> Versione interattiva in italiano, inglese e spagnolo: [dashboard/neo_helper_M3.html](dashboard/neo_helper_M3.html). Si apre con un doppio clic, senza connessione.

## Una dashboard per milestone
Ogni milestone ha il suo file. **Durante** la milestone si aggiorna sempre lo stesso, a ogni pacchetto. Quando la milestone si chiude, il file resta com'è, come una fotografia.

| File | Stato |
|---|---|
| `neo_helper_M1.html` | chiuso il 10 novembre 2026 |
| `neo_helper_M2.html` | chiuso il 31 dicembre 2026 |
| `neo_helper_M3.html` | in corso, aggiornato a P2 |

## Le sei viste
| Vista | Cosa mostra |
|---|---|
| Dove siamo | Modello scelto, numeri chiave, i sette pacchetti e la domanda di ognuno |
| LoRA spiegato | Problema e idea, schema di un blocco, cursore del rango, confronto tra le strade, grafico delle epoche, pregi e limiti |
| Risultati di P1 | I sei modelli, una misura alla volta con gli intervalli; la regola confronto per confronto |
| Soglie e «non so» | Le tre risposte, gli obiettivi di P2, che cosa succede a 100 lesioni, calibrazione, foto insolite, insiemi di diagnosi |
| Codice e test | I moduli e i test nati nella M3, con spiegazione ed esito |
| Come seguire | Documenti da leggere, comandi da provare, commit |

## Come si aggiorna
I numeri vengono dal codice, dai test e dalle tabelle in `ml/results/`. Le spiegazioni sono scritte a mano nelle tre lingue; un modulo o un test senza spiegazione viene segnalato nella pagina.

```bash
UV_PROJECT_ENVIRONMENT="$HOME/.venvs/neo-helper-ml" uv run --project ml python tools/build_dashboard_m3.py
```

Il comando esegue tutti i test: circa un minuto.
