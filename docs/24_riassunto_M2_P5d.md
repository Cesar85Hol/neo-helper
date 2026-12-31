# Milestone 2, pacchetto 5d — DDI-2 nel registro, PH2 in sospeso

*Riassunto del 31 dicembre 2026. Branch `m2-p5d-ph2-asian`.*

## In due righe
Il dataset asiatico c'è: **DDI-2** di Stanford, **665 foto cliniche di 550 pazienti che si dichiarano asiatici**, tutte con istologia. Cesar l'ha scaricato a mano e ora è nel registro comune, con i vettori dei cinque backbone. **PH2 invece resta in sospeso**: il sito ufficiale di Porto non esiste più e il link di download degli autori non funziona.

## Dove siamo nel pacchetto 5

| Passo | Cosa | Stato |
|-------|------|-------|
| P5a | DDI e Derm7pt | fatto il 26/12 |
| P5b | sei collezioni ISIC, con un nuovo programma di download | fatto il 28/12 |
| P5c | BCN20000 da Figshare; vettori di Derm Foundation per tutto P5 (30/12) | fatto il 28–30/12 |
| **P5d** | **DDI-2 (pazienti asiatici) e PH2** | **DDI-2 fatto (questo documento); PH2 in sospeso** |

## La ricerca di un dataset asiatico
Ho cercato un dataset pubblico di pazienti asiatici, con una licenza chiara e una diagnosi affidabile. I candidati:

| Dataset | Cosa contiene | Perché sì o no |
|---|---|---|
| **DDI-2** (Stanford, 2025) | 665 foto cliniche, 550 pazienti asiatici, tutte con istologia | **scelto**: stesso gruppo e stesso accordo di DDI, fototipo e origine dichiarata per ogni foto |
| Asan (Corea) | foto cliniche di 12 malattie | condizioni di accesso non chiare |
| XiangyaDerm (Cina) | foto cliniche di molte malattie | condizioni di download non verificate |

Un dataset asiatico **dermoscopico** e pubblico, con licenza chiara, non l'ho trovato. Per la dermoscopia su pelli non europee restano HIBA (Argentina), PAD-UFES-20 (Brasile, smartphone) e BALD (lesioni acrali).

## DDI-2
- **Cos'è:** foto di pazienti visitati alla dermatologia di Stanford dal 2012 al 2022 (Chang et al., *J Invest Dermatol* 2025, DOI 10.1016/j.jid.2024.09.018). Sono soprattutto lesioni (75%), poi eruzioni. Le diagnosi sono 169, tutte confermate dall'istologia. Ogni campo è stato controllato da due dermatologi.
- **Perché conta:** DDI non aveva pazienti asiatici. DDI-2 colma questo buco ed è il nostro test per **RQ6** sulle pelli asiatiche.
- **L'accordo:** Stanford DDI-2 Research Use Agreement, letto per intero il 31/12. È **lo stesso di DDI**: solo ricerca personale non commerciale, non si pubblica né si condivide nessuna parte del dataset (neanche il link), niente lavori derivati, niente tentativi di reidentificare le persone. Quindi valgono le stesse regole pratiche: **nessuna immagine di DDI-2 in documenti o dashboard, solo numeri**, e vettori e predizioni restano fuori dal repository.
- **I file:** lo zip delle immagini (658 MB) e due tabelle, una con i dati clinici e una con nome, dimensione e MD5 di ogni file. Il convertitore controlla **tutti i 665 MD5**: sono giusti.

## Le etichette
Si parte dalla diagnosi "generale" di DDI-2, che raggruppa quella dettagliata (per esempio "nevo composto" diventa "nevo benigno").

| Etichetta comune | Da DDI-2 | Foto |
|---|---|---|
| `nv` | nevi benigni, con atipia, blu, acrali, di Reed, mucosi | 118 |
| `bkl` | cheratosi benigne (seborroiche), lentigo solari | 82 |
| `akiec` | cheratosi attiniche e spinocellulari **in situ** | 33 |
| `vasc` | angiomi, emangiomi, angiocheratomi, granulomi piogenici | 21 |
| `df` | dermatofibromi | 21 |
| `bcc` | basocellulari | 15 |
| `scc` | spinocellulari **invasivi**, cheratoacantomi compresi | 9 |
| `mel` | melanomi (3 in situ, 1 metastatico) | 4 |
| `other_malignant` | altri tumori maligni (linfomi, sarcomi, metastasi, Merkel...) | 27 |
| `other_benign` | tutto il resto: verruche, cisti, dermatiti, cicatrici... | 335 |

**Due scelte, le stesse di DDI e HAM10000:**
1. **Spinocellulare in situ → `akiec`.** Dei 24 spinocellulari di DDI-2, 15 sono in situ (anche "almeno in situ", cioè la biopsia non mostra invasione) e vanno in `akiec`; i 9 invasivi vanno in `scc`.
2. **Cheratosi attinica → `akiec`, quindi maligna per noi.** DDI-2 la chiama benigna: è la principale differenza con la loro colonna benigno/maligno (18 foto).

L'altra differenza è un solo **nevo gravemente displastico**: DDI-2 lo chiama maligno, per noi è un nevo (`nv`). In tutto 19 foto su 665 hanno una malignità diversa da quella di DDI-2. Sono tutte scelte nostre e il convertitore le elenca.

Con queste regole le foto maligne sono **88 su 665** (13%). Melanomi e basocellulari sono pochi (4 e 15): DDI-2 serve più per vedere come il modello tratta lesioni e malattie comuni su pelli asiatiche, che per misurare la sensibilità sul melanoma.

## Il registro
- **665 foto, 550 pazienti.** 204 foto sono di pazienti con più di una foto.
- **Lesioni:** DDI-2 non dà l'ID della lesione. Come in DDI, ogni foto conta come una lesione a sé. L'**ID del paziente** invece c'è, e lo teniamo: servirà per le analisi per paziente e per non contare due volte la stessa persona negli intervalli di confidenza.
- **Fototipo:** 2 (22 foto), 3 (296), 3-4 (169), 4 (166), 5 (12). Quando DDI-2 scrive "3, 4" nel registro diventa `3-4`. ⚠️ Non è detto se il fototipo sia stato valutato di persona o sulla foto: per ora il metodo resta "sconosciuto".
- **Origine dichiarata:** per 188 foto c'è l'origine descritta dal paziente (cinese, filippina, indiana, giapponese, taiwanese, coreana, vietnamita, a volte mista). Per le altre 477 c'è solo "Asian". Non deduciamo mai l'origine dalla foto.
- **Altre colonne:** sesso (354 femmine, 311 maschi), sede in 8 gruppi (testa e collo i più frequenti), centro Stanford, istologia per tutte.
- **I nomi dei file:** la tabella e lo zip non sempre coincidono. In 4 casi cambia solo l'estensione maiuscola (`.JPG`), in altri 4 il file ha `_cropped` nel nome e la tabella no. Il convertitore li trova tutti e si ferma se una foto resta senza file.
- **Segni sulla pelle:** DDI-2 annota marcatori chirurgici e righelli (in 535 foto c'è almeno uno dei due). Per ora non li copiamo nel registro, perché la colonna degli artefatti la riempie il nostro controllo (vedi i punti aperti).

## I vettori
Calcolati per tutti e cinque i backbone, in `NEO_DATA_DIR/embeddings`:

| Backbone | Vettore | Tempo |
|---|---|---|
| DINOv2 | 1.024 | 1 min |
| PanDerm | 1.024 | 1 min |
| ResNet-50 | 2.048 | meno di 1 min |
| ViT-Base | 768 | meno di 1 min |
| Derm Foundation | 6.144 | 54 min |

Derm Foundation è stato più lento del solito (5 secondi a immagine invece di 1–2) perché divideva il processore con il controllo dei duplicati.

## Duplicati
Ho cercato i quasi duplicati su **tutti gli undici registri insieme: 47.735 immagini**, con lo stesso metodo di sempre (miniatura 32 × 32, soglia 3 livelli di grigio).

- **Tra DDI-2 e gli altri dataset: nessuna coppia**, neanche con DDI, che viene dallo stesso ospedale. Era atteso, perché DDI non aveva pazienti asiatici, ma ora è verificato.
- **Dentro DDI-2: nessuna coppia.**
- **Tra gli altri dieci registri:** nessuna coppia tra dataset diversi, come nel controllo di P5c.

## PH2: perché è in sospeso
PH2 (Porto, 200 immagini dermoscopiche: 80 nevi comuni, 80 atipici, 40 melanomi) è nella lista dei test esterni di RQ1.
- **Il sito ufficiale non c'è più:** la pagina di PH2 e tutto il sito ADDI dell'Università di Porto rispondono "non trovato".
- **La copia archiviata:** con il permesso di Cesar ho letto la pagina ufficiale com'era a gennaio 2025, su archive.org. Le condizioni d'uso: **solo ricerca e didattica, vietate la ridistribuzione e l'uso commerciale**, citare il paper di Mendonça et al. (EMBC 2013). Il download era un link Dropbox degli autori.
- **Il link degli autori è morto:** oggi Dropbox risponde con una pagina di errore.
- **Le copie di terzi** (Kaggle, GitHub, altri Dropbox) non le usiamo: non sono la fonte ufficiale, e le condizioni di PH2 vietano proprio la ridistribuzione.
- **Strada possibile:** scrivere alla professoressa Teresa Mendonça (Università di Porto), che la pagina indicava come contatto, e chiedere una copia. La mail la deve mandare Cesar.

## Cosa è cambiato nel codice
- **Nuovo:** `ml/neo/data/ddi2.py`, il convertitore di DDI-2.
- **Modificato:** `ml/neo/data/cli.py`, una riga per `neo-data registry ddi2`.
- **README** nelle tre lingue (`ml/` e `ml/data/`), schede del codice, roadmap, diario, dashboard.

Come per DDI, DDI-2 non è nel catalogo dei download automatici: lo si scarica a mano da Stanford dopo la registrazione.

## I test
Tutti i **158 test** passano: 153 di prima più 5 nuovi in `test_ddi2.py`, che usano una tabella finta e mai i dati veri.

| Test | Cosa controlla | Esito |
|---|---|---|
| `test_ddi2_labels_follow_the_common_vocabulary` | le diagnosi diventano etichette comuni: in situ e cheratosi attinica in `akiec`, invasivo in `scc`, il resto in "altra" | superato |
| `test_ddi2_finds_the_image_file_of_every_photo` | trova il file anche con `.JPG` o `_cropped`; si ferma se un file manca | superato |
| `test_ddi2_converter_fills_the_registry_columns` | modalità, istologia, centro, DOI, fototipo `3-4`, sesso, origine; due foto dello stesso paziente hanno lo stesso ID di paziente ma lesioni diverse | superato |
| `test_ddi2_stops_on_an_unknown_malignancy_value` | un valore benigno/maligno sconosciuto ferma la conversione | superato |
| `test_ddi2_md5_check_finds_a_changed_image` | il controllo MD5 trova un'immagine cambiata | superato |

## Cosa resta aperto
- ⚠️ **Metodo del fototipo in DDI-2:** di persona o sulla foto? Lo dirà il materiale supplementare del paper; per ora "sconosciuto".
- **Marcatori e righelli di DDI-2:** la fonte li annota a mano. Quando faremo il controllo degli artefatti sui test esterni (M3.5), potremo usarli per verificare il nostro controllo automatico.
- **PH2:** in sospeso finché non arriva una copia dagli autori.
- **Pochi melanomi in DDI-2 (4):** per il melanoma sulle pelli non europee restano BALD, HIBA e PAD-UFES-20.

## Prossimo passo
Con P5d il pacchetto 5 ha **undici registri e circa 47.700 immagini**, con i vettori dei cinque backbone. Il passo successivo è chiudere P5: un riassunto del pacchetto, cosa resta per RQ6, e poi la Milestone 3.
