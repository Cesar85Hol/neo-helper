# 16 — Milestone 2, pacchetto 4b: come abbiamo messo PanDerm dentro timm

> Una guida a un solo punto del pacchetto P4b: come abbiamo usato i pesi di PanDerm senza il codice dei suoi autori, versandoli in un modello di timm. Scritta il 14 dicembre 2026, per essere letta o ascoltata con calma. Alla fine c'è una sezione su cosa si può fare con questo modello fuori dalla ricerca.
> Il codice di cui si parla è `ml/neo/panderm.py` (137 righe), con due righe in `ml/neo/backbones.py`. I numeri di riga si riferiscono al ramo `m2-p4b-panderm` (pull request #40).

## In una frase
Non abbiamo usato "l'architettura di PanDerm con i pesi di timm", ma il contrario: **l'architettura di timm con i pesi di PanDerm**. timm ci dà lo scheletro vuoto di un ViT-Large; il file degli autori ci dà i 303 milioni di numeri che PanDerm ha imparato guardando immagini di pelle. Un piccolo traduttore cambia i nomi dei numeri, così che ognuno finisca al suo posto. Abbiamo poi verificato che il risultato è identico a quello del codice degli autori.

## Prima idea: architettura e pesi sono due cose diverse
Un modello di deep learning è fatto di due parti, che conviene tenere ben separate.

**L'architettura** è il progetto: quanti strati, di che tipo, in che ordine, con quante "manopole" ciascuno. È scritta in codice Python. Per un vision transformer dice, per esempio: taglia l'immagine in quadratini di 16 pixel, trasforma ogni quadratino in 1.024 numeri, passali in 24 blocchi uguali, ognuno con un'attenzione a 16 teste e una piccola rete.

**I pesi** sono i valori delle manopole: numeri che il modello ha imparato durante l'addestramento. Sono salvati in un file, separato dal codice. Senza pesi, l'architettura è una scatola vuota che produce numeri a caso. Senza architettura, i pesi sono un elenco di numeri senza un posto dove andare.

Un paragone: l'architettura è la pianta di una casa, con le stanze numerate; i pesi sono i mobili, ognuno con un'etichetta che dice in quale stanza va. Il trasloco funziona se le etichette corrispondono ai nomi delle stanze.

Quindi la domanda giusta non è "di chi è l'architettura", ma: **i mobili di PanDerm entrano nella casa di timm, stanza per stanza?** La risposta è sì, quasi senza adattamenti, perché PanDerm è un ViT-Large standard: le sue stanze hanno le stesse dimensioni di quelle di timm. Cambiano soltanto alcune etichette.

## Perché non abbiamo usato il codice degli autori
Gli autori di PanDerm pubblicano due cose:
- **il file dei pesi**, `panderm_ll_data6_checkpoint-499.pth`, 1,42 GB su Google Drive;
- **il codice** che descrive l'architettura, nel loro repository GitHub.

Sarebbe stato più semplice copiare il loro codice nel progetto. Non l'abbiamo fatto per due motivi.

1. **La licenza.** Il codice e i pesi sono sotto CC BY-NC-ND 4.0. "ND" vuol dire *no derivatives*: si possono usare, ma non si possono condividere versioni modificate. Copiare il loro file nel nostro repository e adattarlo, anche solo per farlo funzionare con le versioni recenti delle librerie, vorrebbe dire pubblicare una versione modificata.
2. **La manutenzione.** Il loro codice usa percorsi di timm ormai vecchi: in esecuzione stampa due avvisi di "deprecato". Prima o poi smetterà di funzionare. timm invece è mantenuto, usato da migliaia di progetti e già presente nel nostro ambiente per gli altri tre backbone.

Il codice degli autori l'abbiamo usato **una volta sola, fuori dal progetto**, in una cartella temporanea, per controllare che la nostra traduzione dia gli stessi risultati. Non è nel repository e non serve per far girare Neo Helper.

## Seconda idea: com'è fatto un ViT-Large, in breve
Serve per capire le etichette. Un ViT-L/16 a 224 pixel fa questo:

1. **Tasselli.** L'immagine 224 × 224 viene tagliata in 14 × 14 = 196 quadratini di 16 pixel. Uno strato (`patch_embed`) trasforma ognuno in un vettore di 1.024 numeri.
2. **Il token di classe.** Si aggiunge un vettore in più, `cls_token`, che non viene da nessun tassello: è un "raccoglitore" che alla fine riassumerà l'immagine. In tutto 197 vettori.
3. **Le posizioni.** A ogni vettore si somma un codice di posizione (`pos_embed`), altrimenti il modello non saprebbe dove sta ogni tassello.
4. **24 blocchi uguali.** In ogni blocco:
   - una normalizzazione (`norm1`);
   - l'**attenzione** (`attn`): ogni vettore guarda tutti gli altri e decide quanto conta ognuno. Per farlo calcola tre versioni di sé, chiamate *query* (domanda), *key* (chiave) e *value* (valore), con la matrice `qkv`, e alla fine rimescola con `proj`;
   - un'altra normalizzazione (`norm2`);
   - una piccola rete a due strati (`mlp.fc1`, `mlp.fc2`).
5. **La fine.** Un'ultima normalizzazione (`norm`). Il vettore del token di classe, 1.024 numeri, è il riassunto dell'immagine. È il vettore che salviamo e da cui la testa lineare impara le diagnosi.

## Cosa c'è nel file degli autori
Il file `.pth` contiene un dizionario: nome → tabella di numeri. Le voci sono 458, divise così:

| Parte | Voci | A cosa serve |
|---|---|---|
| `encoder.*` | 366 | Il ViT-Large vero e proprio: quello che ci serve |
| `regresser.*` | 86 | Solo per il pre-addestramento |
| `decoder.*` | 4 | Solo per il pre-addestramento |
| `rd_pos_embed`, `mask_token` | 2 | Solo per il pre-addestramento |

Perché tante parti in più? PanDerm è stato addestrato con un metodo chiamato **CAE** (*context autoencoder*), una forma di *masked image modelling*. Si nasconde una parte dei tasselli; l'encoder vede quelli rimasti; il *regresser* prova a indovinare la rappresentazione dei tasselli nascosti; il *decoder* li ricostruisce. È un gioco di "indovina il pezzo mancante" che costringe l'encoder a capire com'è fatta la pelle, senza bisogno di diagnosi. Finito l'addestramento, il gioco non serve più: si tiene solo l'encoder. Lo stesso fanno gli autori quando usano PanDerm.

Le 366 voci dell'encoder sono 6 "generali" (`cls_token`, `pos_embed`, i due pesi di `patch_embed`, i due della `norm` finale) più 15 per ciascuno dei 24 blocchi: 6 + 24 × 15 = 366. In tutto 303.326.208 numeri, tutti in precisione float32.

Il ViT-Large di timm, con le opzioni giuste, si aspetta invece **342 voci**: 6 generali più 14 per blocco. La differenza di una voce per blocco è la prima delle tre traduzioni.

## Le tre traduzioni

### 1. Il bias dell'attenzione: da due pezzi a uno
Nell'attenzione, ogni vettore produce query, key e value moltiplicando per una matrice e poi sommando un piccolo vettore di correzione, il **bias**.

- **PanDerm** ha un bias per la query (`attn.q_bias`, 1.024 numeri) e uno per la value (`attn.v_bias`, 1.024 numeri). Per la key **non ha bias**.
- **timm** ha un solo bias per tutti e tre, messi in fila (`attn.qkv.bias`, 3 × 1.024 = 3.072 numeri).

La traduzione mette in fila i tre pezzi: query, poi 1.024 zeri al posto della key, poi value. È la riga 101 di `panderm.py`:

```python
translated[stem + "qkv.bias"] = torch.cat([value, torch.zeros_like(value), v_bias])
```

Gli zeri riproducono esattamente "nessun bias per la key". E c'è una ragione matematica per cui gli autori la key l'hanno lasciata senza bias: non servirebbe a niente. Il punteggio di attenzione tra una query e una key è il loro prodotto. Se alla key si somma un bias b, il punteggio diventa *query·key + query·b*. Il secondo pezzo è lo stesso per tutte le key guardate da quella query, e il softmax, che trasforma i punteggi in percentuali, ignora una costante sommata a tutti. Quindi un bias sulla key si cancellerebbe da solo.

Questi zeri sono anche il motivo per cui il nostro modello ha 303.350.784 pesi invece di 303.326.208: la differenza, 24.576, è 24 blocchi × 1.024 zeri. Non sono informazione nuova, solo segnaposto.

### 2. La layer scale: stessi numeri, altro nome
Ogni blocco di PanDerm moltiplica l'uscita dell'attenzione e quella della piccola rete per due vettori imparati, `gamma_1` e `gamma_2`. Servono a dosare quanto ogni blocco cambia il vettore: all'inizio dell'addestramento valgono poco, così il modello profondo resta stabile. Si chiama **layer scale**.

timm ha la stessa cosa, ma la chiama `ls1.gamma` e `ls2.gamma`. Le righe 104–107 cambiano solo il nome:

```python
elif name.endswith(".gamma_1"):
    translated[name[: -len("gamma_1")] + "ls1.gamma"] = value
```

C'è un dettaglio importante. In timm la layer scale è **spenta** per default: al suo posto c'è uno strato che non fa niente (si chiama `Identity`), e le voci `ls1.gamma` e `ls2.gamma` non esistono. Per accenderla bisogna passare l'opzione `init_values` quando si crea il modello. Lo fa la costante `TIMM_OPTIONS` (righe 35–41):

```python
TIMM_OPTIONS = {
    "init_values": 0.1,
    ...
}
```

Il valore 0,1 è solo il punto di partenza di timm: viene subito sovrascritto dai `gamma` veri di PanDerm. Senza questa opzione il modello di timm avrebbe 294 voci invece di 342, i `gamma` di PanDerm non avrebbero un posto dove andare, e il controllo rigoroso (più sotto) fermerebbe tutto.

### 3. Le posizioni dei tasselli: una formula fissa
Molti ViT **imparano** il codice di posizione di ogni tassello. PanDerm no: lo **calcola** con una formula di seni e coseni a diverse frequenze, la stessa idea dei transformer per il testo, estesa a due dimensioni (riga e colonna del tassello). Il token di classe riceve tutti zeri, perché non sta in nessun punto dell'immagine.

Nel file degli autori le posizioni ci sono già (`encoder.pos_embed`), quindi le carichiamo da lì. La funzione `sincos_position_embedding` (righe 49–65) serve solo come riserva, nel caso un checkpoint non le contenga (righe 112–114). Ma è utile anche come controllo: abbiamo confrontato le posizioni del file con quelle della nostra formula, e sono uguali entro un decimilionesimo. Questo conferma che abbiamo capito bene come PanDerm è costruito.

## Il traduttore, passo per passo
La funzione `to_timm` (righe 77–130) fa quattro cose, in ordine.

1. **Tiene solo l'encoder** (righe 86–94). Prende le voci che cominciano con `encoder.` e toglie il prefisso: `encoder.blocks.0.norm1.weight` diventa `blocks.0.norm1.weight`, che è proprio il nome di timm. Le altre voci (regresser, decoder...) finiscono nell'elenco `unused`, "non usate".
2. **Traduce i nomi** (righe 96–109): le tre traduzioni appena viste. Tutte le altre voci, che sono la grande maggioranza, hanno già il nome giusto e passano così come sono.
3. **Aggiunge le posizioni** se mancano (righe 111–114).
4. **Controlla tutto** (righe 116–127). `model.state_dict()` è l'elenco di tutte le voci che il modello di timm si aspetta, con la loro forma. Per ognuna si controlla che ci sia e che abbia la forma giusta. Se anche una sola manca o ha la forma sbagliata, si ferma con un errore (`CheckpointError`) che dice quali.

Poi `load_into` (righe 133–137) legge il file, chiama il traduttore e versa i pesi nel modello con `load_state_dict(..., strict=True)`: "rigoroso", cioè di nuovo tutto o niente.

Infine, in `backbones.py` (righe 104–118), PanDerm segue la stessa strada degli altri backbone con un'unica deviazione:
- per ResNet, ViT-B e DINOv2, timm crea il modello e legge da solo il file dei pesi, perché è già nel suo formato;
- per PanDerm, timm crea il modello **vuoto** (`pretrained=False`) con le opzioni di `TIMM_OPTIONS`, e poi `panderm.load_into` lo riempie.

Da lì in poi tutto è comune: congelamento, preparazione delle immagini, vettori, testa lineare, misure.

## Perché il controllo rigoroso è il cuore del modulo
Gli autori caricano i pesi con `strict=False`, cioè "carica quello che trovi e non lamentarti". Se un nome non corrisponde, quel peso resta al valore casuale di partenza, senza nessun messaggio.

Il pericolo è subdolo: un modello con qualche peso casuale **funziona lo stesso**. Produce vettori dall'aspetto normale, la testa lineare impara qualcosa, le metriche escono un po' peggiori ma credibili. Nessuno se ne accorgerebbe, e si concluderebbe che PanDerm "rende meno del previsto".

Per questo il nostro traduttore pretende che ogni voce di timm trovi il suo valore. Ed elenca le voci del file lasciate da parte, così si può controllare che siano solo le 92 del pre-addestramento. Lo sono.

## Come sappiamo che funziona

### Il confronto con il codice degli autori
In una cartella temporanea abbiamo costruito il modello degli autori con il loro codice e i loro pesi, e il nostro con timm e il traduttore. Poi abbiamo dato a entrambi le stesse 3 immagini di HAM10000 più un'immagine di rumore casuale.

| Controllo | Risultato |
|---|---|
| Differenza più grande tra i vettori | 0,0000048, su numeri grandi in media 0,36 |
| Somiglianza (coseno) più bassa | 0,99999994 (1 vuol dire identici) |
| Voci del file lasciate da parte | 92 per loro, 92 per noi: le stesse |
| Voci mancanti nel loro caricamento | solo `head.weight` e `head.bias`, il classificatore finale, che a noi non serve |

Una differenza di qualche milionesimo è normale: i calcoli in float32 hanno circa 7 cifre significative, e due programmi che sommano gli stessi numeri in un ordine leggermente diverso ottengono risultati che differiscono nell'ultima cifra. È rumore di arrotondamento, non una differenza di modello.

Un intoppo, per la cronaca: il file degli autori, quando viene importato, registra i suoi modelli dentro timm. Per farlo deve avere un nome di modulo. Caricato "a mano" da un percorso, senza nome, si fermava con un errore. Bastava dargli un nome prima di eseguirlo.

### I test automatici
Il confronto con gli autori è stato fatto una volta. I test, invece, girano a ogni modifica, e non possono scaricare 1,4 GB ogni volta. Il trucco di `test_panderm.py` è prendere un ViT piccolo di timm (ViT-Tiny, stessa struttura a blocchi, circa 5,5 milioni di pesi) e **riscriverlo con i nomi di PanDerm**: spezzare il bias in q e v, rinominare le layer scale, mettere il prefisso `encoder.`, aggiungere voci finte di decoder. È la traduzione al contrario. Poi si ritraduce e si controlla di riottenere esattamente i pesi di partenza (con gli zeri al posto del bias della key).

Gli altri test controllano che:
- il bias sia proprio query, zeri, value;
- togliendo un peso il caricamento si fermi, nominando quel peso;
- un peso di forma sbagliata fermi il caricamento;
- le posizioni abbiano la forma giusta, zeri per il token di classe e tutte diverse tra loro;
- le posizioni mancanti vengano calcolate;
- nel file vero, quando c'è sul disco, le posizioni siano la formula.

## I colori dell'immagine
Un ultimo dettaglio di traduzione. Prima di entrare nel modello, i colori di ogni pixel vengono "normalizzati": si sottrae una media e si divide per una deviazione standard, canale per canale. Ogni modello si aspetta i valori con cui è stato addestrato. PanDerm usa quelli di ImageNet, che diamo a timm con l'opzione `pretrained_cfg_overlay` (righe 37–40).

Nel codice degli autori la deviazione standard del rosso è 0,228 invece del classico 0,229: quasi certamente un refuso. Noi usiamo 0,229. Abbiamo comunque rifatto tutto con il loro preprocessing completo (lato corto a 256, ritaglio di 224, 0,228): i risultati cambiano di pochi millesimi, in tutte e due le direzioni. Il dettaglio è nel riassunto del pacchetto 4.

## Fuori dalla ricerca: cosa si può fare con questo modello?
È una domanda importante, e la risposta va divisa in tre, perché le restrizioni non stanno dove si potrebbe pensare.

### L'architettura è libera
Il ViT-Large è un'architettura pubblica e standard. Il codice che la descrive, timm, ha licenza Apache 2.0, che permette anche l'uso commerciale. Lo scheletro che usiamo **non ha nessun vincolo**. Se addestrassimo noi un ViT-Large da zero, con dati nostri, il risultato sarebbe nostro.

### I pesi no
Il valore di PanDerm sta nei pesi, e i pesi sono sotto **CC BY-NC-ND 4.0**. In più, il README degli autori restringe l'uso alla **ricerca accademica non commerciale**. Avere tradotto i nomi non cambia niente: i numeri sono gli stessi, e la licenza segue i numeri, non il formato del file.

| Uso | Con i pesi di PanDerm |
|---|---|
| Esperimenti della tesi, congelato o con fine-tuning | ✅ Permesso |
| Pubblicare codice, risultati e istruzioni per scaricare i pesi ufficiali | ✅ Permesso (è quello che facciamo) |
| Pubblicare il file dei pesi tradotto nel formato di timm | ⚠️ Da evitare. La licenza CC 4.0 (sezione 2(a)(4)) considera un cambio di formato una "modifica tecnica" che non crea un'opera derivata ⚠️, ma resta una ridistribuzione di pesi limitati alla ricerca. Non lo facciamo: chi vuole rifare il lavoro scarica il file originale e lo traduce con il nostro codice |
| Pubblicare pesi modificati dal fine-tuning | ❌ Non permesso (ND) |
| Pubblicare solo la testa lineare addestrata sui vettori | ⚠️ Zona grigia |
| Demo aperta al pubblico, uso clinico, prodotto | ❌ Non permesso: non è ricerca accademica, e se commerciale anche NC |

Non sono un avvocato: per qualsiasi uso fuori dalla tesi serve un parere legale o, meglio, il permesso scritto degli autori. La bozza della mail agli autori è già pronta in `docs/corrispondenza/` e aspetta la tua decisione.

### Ci sono altri due vincoli, che valgono comunque
1. **I dati.** Anche HAM10000 e quasi tutti i dataset ISIC sono "non commerciali" (CC BY-NC). Una testa addestrata su questi dati porta con sé lo stesso limite, qualunque sia il backbone.
2. **Le regole sui dispositivi medici.** Un software che aiuta a fare una diagnosi è un dispositivo medico (in Europa MDR, almeno classe IIa) ed è un sistema ad alto rischio per l'AI Act. Anche con pesi e dati tutti liberi, servirebbe una certificazione. Ne parla `04_etica_regolatorio.md`.

### La strada se un giorno si vuole uscire dalla ricerca
Il progetto la prevede già: è il **percorso con licenza libera**. DINOv2 ha licenza Apache 2.0. Sulla domanda maligno/benigno è vicino a PanDerm (AUC 0,91 contro 0,93); sulle sette diagnosi è più lontano (accuratezza bilanciata 0,68 contro 0,77). Abbinato a dati con licenza aperta (per esempio BCN20000, CC BY 4.0, da verificare), è la base per una versione utilizzabile fuori dalla ricerca. È anche per questo che la domanda di ricerca RQ1 chiede quanto si perde con un backbone libero: la risposta dirà quanto costa, in accuratezza, la libertà di licenza.

## Parole nuove
- **Architettura:** il progetto del modello, scritto in codice: strati, dimensioni, ordine.
- **Pesi:** i numeri che il modello impara; stanno in un file separato dal codice.
- **Checkpoint:** il file con i pesi salvato a un certo punto dell'addestramento (qui l'epoca 499).
- **state_dict:** il dizionario nome → tabella di numeri con cui PyTorch salva e carica i pesi.
- **Tassello (patch):** uno dei quadratini di 16 pixel in cui il ViT taglia l'immagine.
- **Token di classe (CLS):** il vettore in più che alla fine riassume tutta l'immagine.
- **Query, key, value:** le tre versioni di ogni vettore nell'attenzione: cosa cerco, cosa offro, cosa passo.
- **Bias:** il piccolo vettore di correzione sommato dopo una moltiplicazione.
- **Layer scale:** due fattori imparati per blocco che dosano quanto ogni blocco cambia il vettore.
- **Pre-addestramento CAE:** imparare a indovinare i pezzi nascosti di un'immagine, senza diagnosi.
- **Caricamento rigoroso (strict):** caricare i pesi solo se ogni voce trova il suo posto.
- **float32:** numeri con circa 7 cifre significative; le differenze nell'ultima cifra sono arrotondamento.
- **ND (no derivatives):** si può usare, non si possono condividere versioni modificate.
