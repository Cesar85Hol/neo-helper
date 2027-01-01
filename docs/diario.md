# Diario di bordo

## 2026-10-25 — Avvio
- Creata la struttura di documentazione (README + docs/00–04).
- Decisioni preliminari:
  - Target iniziale: immagini **dermatoscopiche**, dataset pubblici ISIC/HAM10000.
  - L'LLM orchestra e scrive report, **non** classifica: i numeri vengono dai modelli di visione via tool MCP.
  - Sviluppo incrementale: pipeline fissa → MCP → agente singolo → multi-agente.
  - Mobile: proposta Expo (React Native) con inferenza ibrida.

### Da verificare (⚠️ nei documenti)
- Stato/disponibilità pesi di PanDerm, Derm Foundation, MedGemma.
- Licenza e dimensioni esatte di ISIC 2024 (SLICE-3D) e MILK10k.
- Riferimenti bibliografici marcati ⚠️ in 01_stato_dell_arte.md.

## 2026-10-26 — Repository
- Installato e autenticato GitHub CLI (`gh`, account Cesar85Hol).
- `git init`, `.gitignore` (esclude dati, pesi, PDF, segreti), licenze MIT (codice) + CC BY 4.0 (docs), `refs.bib`, cartella `docs/papers/`.

- Creato il repo pubblico https://github.com/Cesar85Hol/neo-helper
- Label per area (letteratura, dati, ml, agenti-mcp, web, mobile, setup, scrittura, da-verificare), milestone M1–M7, 30 issues dalla roadmap.

## 2026-10-26 — Pacchetto letteratura 1 (§1 clinica + §2 paper fondativi)
- Connettori MCP attivati: **PubMed** e **alphaXiv**.
- Pipeline: PubMed (metadati + testo completo da PMC quando disponibile) → schede MD in `docs/papers/` → Word con `tools/build_word.sh` (pandoc) → copioni parlati in `docs/audio/` → MP3 con `tools/build_audio.py` (edge-tts, voce it-IT-IsabellaNeural).
- Testo completo letto: Esteva 2017, HAM10000 2018, Tschandl 2019. Solo abstract: Haenssle 2018, Brinker 2019 (paywall); Tschandl 2020 letto completo il 2026-11-03. I numeri non verificati sono segnati con ⚠️.
- Output (non in git): `outputs/letteratura/*.docx` per NotebookLM, `~/Music/Neo Helper/*.mp3` (7 episodi, circa 30 min, con tag ID3; cartella aggiunta ai File locali di Spotify).

## 2026-10-27 — Regola sulla lingua
- Codice, commit, branch, issue e PR tecniche in **inglese**; documenti, audio e chat in **italiano** (vedi `CLAUDE.md`).
- Script in `tools/` tradotti; issue tecniche #11–#27 e #30 tradotte in inglese. Le issue di letteratura e scrittura (#1–#10, #28, #29) restano in italiano.
- Label rinominate in inglese: literature, data, ml, agents-mcp, web, mobile, setup, writing, to-verify.
- MP3 spostati in `~/Music/Neo Helper` con tag ID3, per la playlist Spotify (File locali).

## 2026-11-03 — Storyboard
- Creato lo storyboard `docs/figures/storyboard_evoluzione_reti.svg` (+ PNG): 6 riquadri sulla linea del tempo, da Esteva 2017 agli agenti di Neo Helper. I riquadri 5–6 sono anteprima.
- Inserito nell'introduzione della §2 e quindi nel Word `S2_paper_fondativi.docx`.
- Versione snella `docs/figures/storyboard_snello.svg` (+ PNG): solo linea del tempo, titoli e un'illustrazione per tappa.

## 2026-11-03 — Tschandl 2020 completo, issue rinominate
- Letto il testo completo di **Tschandl 2020** (post-print, archivio ArTS dell'Università di Trieste). Numeri ⚠️ confermati (63,6% → 77,0%; studenti 32,5% → 47,3%); aggiunti la quarta forma di supporto (folla), i dati su AI difettosa, folla + AI, telemedicina, second opinion e la soglia di malignità al 17%. Aggiornati la scheda, l'introduzione della §2, il copione e l'MP3 dell'episodio 7.
- Tutte le issue in inglese con prefisso di milestone (`M1.1_…`, `M2.3_…`); regola aggiunta in `CLAUDE.md`.
- Chiuse **M1.1** (#1) e **M1.2** (#2): Pacchetto 1 completato.

## 2026-11-03 — Pacchetto letteratura 2 (§3 foundation model + §4 bias e fairness)
- **§3 (issue #4, M1.4):** schede su MONET 2024, PanDerm 2025, SkinGPT-4 2024, Anriot 2026 (PanDerm in condizioni realistiche), Bhagwat 2026 (ChatGPT e Gemini su DDI); introduzione `S3_introduzione.md` con la tabella dei pesi.
- **§4 (issue #5, M1.5):** schede su Winkler 2019, Fitzpatrick17k 2021, DDI 2022, CLEAR Derm 2022; introduzione `S4_introduzione.md`.
- Testo completo letto: PanDerm, SkinGPT-4, DDI, CLEAR Derm (PMC), Fitzpatrick17k (arXiv). Solo abstract: MONET, Winkler (abstract strutturato), Anriot 2026, Bhagwat 2026. Punti non verificati segnati con ⚠️.
- **Pesi verificati:** PanDerm pubblico ma **CC-BY-NC-ND 4.0** (solo ricerca non commerciale); MONET su Hugging Face (`chanwkim/monet`, licenza da leggere); Derm Foundation gated (termini HAI-DEF), senza paper dedicato.
- Decisioni che emergono: PanDerm come backbone candidato; l'LLM **non** classifica (confermato da SkinGPT-4 e Bhagwat); DDI come test set esterno con risultati per fototipo; agente di controllo qualità per artefatti (Winkler); CLEAR Derm come griglia del capitolo di valutazione.
- Output: `S3_foundation_model.docx`, `S4_bias_e_fairness.docx`; episodi audio 8–11 (tutti gli MP3 rigenerati per aggiornare il numero di tracce a 11).
- Aggiornati `01_stato_dell_arte.md`, `02_risorse.md`, `00_roadmap.md`, `refs.bib`, `tools/build_word.sh`.

## 2026-11-04 — Scelte di progetto e pipeline preliminare
- Nuovo documento [`05_scelte_e_pipeline.md`](05_scelte_e_pipeline.md): registro delle scelte, pipeline offline e online, ruolo di MONET, ISIC 2019, spazio per nuovi dati, annotazione manuale.
- **Confermate:** C1–C5 (PanDerm, l'LLM non classifica, DDI come test esterno, agente di controllo, CLEAR Derm) e P1–P10 (HAM10000 iniziale, 7 classi + punteggio di malignità, soglia bassa, split per `lesion_id`, PanDerm congelato come primo passo e fine-tuning come secondo esperimento, baseline, MONET per i concetti, incertezza, test esterni, supporto al medico).
- **Licenza di PanDerm (CC BY-NC-ND 4.0):** la tesi è permessa, anche con fine-tuning; non si possono condividere pesi modificati né fare un'app pubblica o un prodotto. Anche HAM10000/ISIC sono NC. DermFM-Zero ha una licenza contraddittoria (GitHub vs Hugging Face).
- **Decisione backbone:** PanDerm per la tesi + confronto con DINOv2 (Apache 2.0) e Derm Foundation sugli stessi split; `embed_image` rende il backbone sostituibile.
- **ISIC 2019:** raccomandato **dopo** la baseline su HAM10000, così BCN20000 e MSK restano test esterno.
- **Nuovi dati:** solo una possibilità da discutere con l'ospedale di contatto, fuori dal piano. Istruzioni per gli annotatori in italiano, inglese e spagnolo in [`annotazione/`](annotazione/).

## 2026-11-04 — Mail agli autori, testi completi
- **Bozza della mail** agli autori di PanDerm/DermFM-Zero in [`corrispondenza/`](corrispondenza/2026-11-04_mail_autori_panderm.md), **non ancora inviata**. Contiene cinque domande sulla licenza e la richiesta del testo completo di Anriot 2026. L'indirizzo email è da prendere dall'articolo.
- **MONET:** letto il **preprint completo** (medRxiv 2023), perché la versione di Nature Medicine non è in PMC.
  - Dati: 105.550 coppie immagine-testo (PubMed Central + 55 libri); architettura CLIP ViT-L/14.
  - Concetti SkinCon: AUROC 0,766, contro 0,692 di CLIP e della ResNet-50.
  - Audit di ISIC: adesivi arancioni come scorciatoia; "rosso" benigno a Vienna e maligno a Barcellona.
  - Concept bottleneck: AUROC 0,892 per il melanoma.
  - **Licenza** del repository: **CC BY-NC-SA 4.0**; la model card esclude qualsiasi uso in produzione.
  - Limite: i criteri dermoscopici non sono stati valutati.
- **Bhagwat 2026:** letto il **testo completo** (PMC).
  - Top-1 23% (ChatGPT) e 32% (Gemini).
  - Lethal miss 50% e 32%.
  - Sui tumori dei fototipi V–VI il punteggio è circa un terzo per entrambi i modelli.
- **Anriot 2026:** resta solo l'abstract (JAMA non accessibile). Segnato un probabile refuso nell'IC dell'abstract.
- Aggiornati `01_stato_dell_arte.md`, `02_risorse.md`, `S3_introduzione.md` e `05_scelte_e_pipeline.md` (§2); rigenerati i Word e gli episodi 8–9.

## 2026-11-05 — Pacchetto letteratura 3 (§5 spiegabilità + §6 agenti e MCP)
- Riconosciuto un errore di ordine: la Milestone 1 va chiusa prima dei dati (M2). Restano #3, #8, #9 e #10.
- **§5 (issue #6, M1.6):** schede su Grad-CAM 2017, Adebayo 2018 (test di sanità), Tschandl 2019 (CBIR), Koh 2020 (concept bottleneck), Angelopoulos e Bates 2021 (conformal), Chanda 2024 (XAI dermoscopica, 116 medici), Krakowski 2024 (meta-analisi uomo-AI). Introduzione `S5_introduzione.md`.
- **§6 (issue #7, M1.7):** schede su Anthropic 2024 (*Building effective agents*), Anthropic 2025 (sistema multi-agente), specifica MCP (2025-06-18 e 2026-07-28), AMIE (Nature 2025 e 2026), MDAgents 2024, DermAgent 2026, Vatsal 2026 (rassegna). Introduzione `S6_introduzione.md`.
- **Cosa è stato letto:**
  - testo completo: Tschandl 2019, Krakowski 2024, Chanda 2024 (tranne il supplementare);
  - abstract e discussione: AMIE;
  - pagine web complete: blog di Anthropic, pagine introduttive della specifica MCP;
  - **sintesi strutturate di alphaXiv**, non il PDF: Grad-CAM, Adebayo, Koh, Angelopoulos, MDAgents, DermAgent, Vatsal. I numeri sono segnati con ⚠️.
- **Scoperte importanti:**
  - **Chanda 2024** ha pubblicato annotazioni dermoscopiche localizzate su HAM10000, il nostro dataset; aggiunte a `02_risorse.md`.
  - **DermAgent** (Monash, 2026) è il lavoro più vicino a Neo Helper: il contributo originale va precisato nella M1.10. Aggiunta una nota alla §8 dello stato dell'arte.
- Output: `S5_spiegabilita_e_incertezza.docx`, `S6_agenti_e_mcp.docx`; episodi audio 12–15 (tutti gli MP3 rigenerati: tracce x/15).
- Aggiornati `01_stato_dell_arte.md` (§5, §6, §8), `00_roadmap.md` (spuntate anche "Clinica di base" e "Paper fondativi"), `02_risorse.md`, `refs.bib` (15 voci), `tools/build_word.sh`.

## 2026-11-06 — Storyboard delle decisioni, regola sui commit
- **Nuova regola per i commit** (in `CLAUDE.md`): l'oggetto inizia con milestone, pacchetto e issue chiuse, per esempio `M1-P3 #6 #7: …`. I due commit non ancora pushati sono stati rinominati così.
- **Tre storyboard in inglese** in `docs/figures/`, che continuano lo storyboard 1:
  - `storyboard_02_models_pipeline`: pannelli 7–12 (dati, controllo qualità, PanDerm, baseline, output, parole e test) e le due pipeline, di costruzione e d'uso;
  - `storyboard_03_trust_agents`: pannelli 13–18 (heatmap, concetti, casi simili, "non so", MCP, agenti) e il flusso di un caso secondo l'incertezza;
  - `storyboard_04_building_blocks`: **41 blocchi in 7 livelli**, con lo stato di ognuno (21 decisi, 12 proposti, 6 domande aperte, 2 opzioni future) e le 8 domande aperte.
  
  Collegati in `05_scelte_e_pipeline.md`.
- Audio: la generazione si era bloccata ed è stata rifatta. Ora le 15 tracce sono complete (1/15 – 15/15).
- **Push:** per un po' GitHub ha rifiutato ogni push con "fatal error in commit_refs_rules", anche un commit vuoto di prova: era un problema lato GitHub. Al secondo tentativo il push è riuscito.
- Chiuse **M1.6** (#6) e **M1.7** (#7): Pacchetto 3 completato.

## 2026-11-06 — Pacchetto letteratura 4 (§7 challenge ISIC + §8 prodotti e regole)
- **§7 (issue #3, M1.3):** schede su:
  - ISIC 2018 (Codella 2019);
  - ISIC 2019 (Combalia 2022, *Lancet Digit Health*);
  - BCN20000 (Hernández-Pérez 2024);
  - ISIC 2020 (Rotemberg 2021; soluzione vincente di Ha 2020; risultati e contesto del paziente di Kurtansky 2024);
  - ISIC 2024 / SLICE-3D (Kurtansky 2025, *npj Digit Med*).
  
  Introduzione `S7_introduzione.md`.
- **§8 (issue #8, M1.8):** schede su Freeman 2020 (app, *BMJ*), Wongvibulsin 2024 (app con AI), DermaSensor (Jaklitsch 2023), DERM di Skin Analytics (Marsden 2024), MDR in dermatologia (Malvehy 2022), AI Act e riforme 2025–2026 (Van Kolfschooten 2026). Introduzione `S8_introduzione.md`. Aggiornato `04_etica_regolatorio.md` con una sezione "Cosa significa per Neo Helper".
- **Cosa è stato letto:**
  - testo completo: Codella 2019, Ha 2020, Malvehy 2022, BCN20000 (salvo i risultati delle baseline);
  - parti sostanziali del testo: Combalia 2022, Kurtansky 2025, Rotemberg 2021, Freeman 2020, Marsden 2024, Jaklitsch 2023, Van Kolfschooten 2026;
  - solo abstract: Kurtansky 2024, Wongvibulsin 2024.
  
  Le notizie regolatorie su DermaSensor (FDA 2024) e DERM (CE classe III 2025) vengono da fonti web secondarie o aziendali: sono segnate con ⚠️.
- **Scoperte importanti:**
  - ISIC 2019: l'accuratezza bilanciata crolla dall'82% al 59% su BCN20000, e gli algoritmi chiamano "maligna" quasi metà delle lesioni mai viste. È una conferma forte del "non so" (P8) e di BCN20000 come test esterno.
  - **BCN20000 ha licenza CC BY 4.0**, a differenza di HAM10000 (non commerciale).
  - Metriche da aggiungere alla valutazione: specificità a sensibilità fissa, pAUC sopra l'80% di sensibilità, lesioni da controllare per trovare un tumore.
  - AI Act: il quadro per i dispositivi medici è in movimento (Health Innovation Package, Digital Omnibus). Va ricontrollato prima della tesi.
- **Stato dell'arte** riorganizzato:
  - nuova §7 "Challenge ISIC", §8 "Prodotti e regolatorio", §9 "Gap";
  - le righe ISIC della §2 rimandano alla §7.
- Output: `S7_challenge_isic.docx`, `S8_prodotti_e_regolatorio.docx`; episodi audio 16–19 (tutte le tracce ritaggate x/19).

## 2026-11-09 — Chiusura della M1: verifiche (#9) e domande di ricerca (#10)
- **Verifica dei ⚠️ (issue #9):** registro completo in [`06_verifiche_M1.md`](06_verifiche_M1.md).
  - Fonti: Crossref, API di arXiv, API dell'archivio ISIC (licenza per immagine), Hugging Face, GitHub, Figshare, banca dati FDA, EUR-Lex, sintesi legali.
  - Esito: ✅ 19 confermati, ✏️ 13 corretti, ❓ 2 non risolti (licenza di DermFM-Zero, CE di DERM). Restano da confermare alcune sedi di pubblicazione e alcuni termini di licenza (§6 del registro).
- **Correzioni importanti:**
  - **BCN20000** è CC BY 4.0 solo su **Figshare**; sull'archivio ISIC è CC BY-NC;
  - **ISIC 2020** e **SLICE-3D** hanno licenze **miste** immagine per immagine;
  - l'archivio ISIC ha **581.002** immagini;
  - **AI Act:** obblighi per i dispositivi medici rinviati al **2 agosto 2028** (Digital Omnibus, reg. UE 2026/1744);
  - DermaSensor confermato (De Novo DEN230008, 12 gennaio 2024, classe II, sensibilità 95,5%, specificità 20,7%);
  - il seguito di AMIE ha primo autore Liévin;
  - Vatsal 2026 risulta solo come preprint;
  - MONET su Hugging Face è ora `suinleelab/monet`.
- **Scoperte:**
  - le **annotazioni di Chanda 2024** sono su Figshare con licenza CC BY 4.0;
  - **HIBA**, un dataset argentino sull'archivio ISIC (1.616 immagini, CC BY), aggiunto alle risorse e al §4.3 delle scelte.
- **Domande di ricerca (issue #10):** proposta in [`07_domande_di_ricerca.md`](07_domande_di_ricerca.md), **da confermare**.
  - RQ1 vedere, RQ2 dubitare, RQ3 spiegare, RQ4 coordinare, RQ5 facoltativa aiutare;
  - nuovo titolo di lavoro;
  - contributo originale rispetto a DermAgent.
  
  Aggiornati `00_roadmap.md` e la §9 (gap) dello stato dell'arte.
- Output: `S9_domande_e_verifiche.docx`; episodio audio 20 (tutte le tracce ritaggate x/20).

## 2026-11-10 — RQ6 e conferma delle domande di ricerca
- **Domande di ricerca confermate** da Cesar, con l'aggiunta della **RQ6 — Includere**: lo stato dell'arte funziona anche sulle pelli latinoamericane e asiatiche? Lo scopo è rendere Neo Helper usabile da centri di ricerca latinoamericani e di paesi con poco accesso.
- **Dati per la RQ6**, trovati sull'archivio ISIC:
  - HIBA (Argentina, CC BY);
  - PAD-UFES-20 (Brasile, CC BY);
  - cheratosi seborroiche della Pontificia Universidad Católica (Cile, CC BY);
  - BALD, lesioni acrali con centri giapponesi (CC BY-NC);
  - MSKCC Skin Tone Labeling (CC BY).
  
  Non ho trovato dataset asiatici pubblici di lesioni generali: da cercare nella M2.
- Corretto il §4.3 delle scelte: i metadati pubblici di DDI non riportano l'etnia.
- Nuovo titolo di lavoro (proposta) e contributo 6 (accessibilità). Episodio 20 aggiornato.

## 2026-11-10 — Revisione finale della M1 (issue #31, M1.11)
- Pushati i commit della M1.9 e della M1.10; chiuse **#9** e **#10** con un commento. Creata la issue **#31** "M1.11_Final review of milestone 1". La Milestone 1 resta **aperta**.
- **Revisione completa** in [`08_revisione_M1.md`](08_revisione_M1.md):
  - controllo dei principi: tutti rispettati;
  - 10 cose dimenticate o non allineate;
  - giudizio sulla logica del percorso;
  - tabella "obiettivi, scelte, criticità, perché" per 16 aree.
- **Già corretti:**
  - README con i nuovi documenti, la Fase 1 e l'obiettivo RQ6;
  - roadmap con la spunta del repository pubblico;
  - etichetta "Testo letto" nella scheda MCP.
- **Da decidere con Cesar:**
  - tabella comparativa dei risultati (deliverable della Fase 1 mancante);
  - roadmap delle Fasi 2–5 e `03_architettura.md` da allineare;
  - storyboard 2 e 4 da aggiornare;
  - testo delle issue #12, #14, #19, #21, #24 da aggiornare;
  - nuove issue per la RQ6.

## 2026-11-10 — Roadmap e issue allineate alla M1
- **Roadmap aggiornata** alle decisioni finali:
  - titolo proposto;
  - Fasi 2–7 con dataset, baseline congelate, metriche, RQ6, demo compatibile con le licenze;
  - struttura della tesi per RQ;
  - criteri delle milestone;
  - nuova sezione **"Azioni in sospeso"**: mail agli autori di PanDerm, ospedale, Zotero, tenute in conto per decidere più avanti.
- **Issue M2–M7 controllate** (20 aperte): 4 non allineate (#12, #14, #21, #24), 4 in parte, le altre quasi. Testi in inglese pronti; più 3 nuove issue per la RQ6 (M3.6, M4.5, M5.3). Da applicare su GitHub con il permesso di Cesar. Tabella al §7 di `08_revisione_M1.md`.

## 2026-11-10 — Correzioni completate e ricerca sulle pelli non chiare (M1.11, M1.12)
- **Nuova issue #32 (M1.12):** ricerca di dataset e studi su pelli non chiare per la RQ6 → [`09_pelli_non_chiare.md`](09_pelli_non_chiare.md).
  - Fototipi V–VI solo nel 5,8% di 1,1 milioni di immagini pubbliche; Sud America e Africa quasi assenti (Gröger 2026).
  - Fototipo riportato nel 2,1% delle immagini (Wen 2022).
  - Nessuno studio identifica pazienti ispanici o latinoamericani (Pérez-Lalinde 2026).
  - L'AI allarga il divario per tono nei medici di base (Groh 2024).
  - Il tipo di malattia pesa più del tono, e circa 10 esempi per categoria bastano per adattare un foundation model (Kunwor 2026): conferma l'ipotesi H6d.
  - I dataset "diversi" pubblici (SCIN, PASSION, DermaCon-IN) sono soprattutto di malattie infiammatorie; manca un dataset pubblico di **dermoscopie di tumori su pelli IV–VI**.
  
  Word S9 aggiornato; episodio 21 "Oltre le pelli chiare"; 11 voci BibTeX.
- **Correzioni della revisione completate:**
  - tabella comparativa dei risultati (§11 dello stato dell'arte, 28 studi);
  - `03_architettura.md` allineato (tabella dei tool di riferimento, report con catena di prove e lingua);
  - storyboard 2 e 4 aggiornati (8 livelli, 47 blocchi, nuovo livello "Inclusion");
  - **20 issue M2–M7 aggiornate su GitHub**;
  - nuove issue **#33 M3.6**, **#34 M4.5**, **#35 M5.3** per la RQ6.

### Prossimi passi
1. **Chiudere la Milestone 1** su GitHub (tutte le issue chiuse), quando Cesar conferma.
2. **Inviare** la mail agli autori di PanDerm/DermFM-Zero (Cesar), poi annotare la risposta nel file.
3. **Milestone 2 (dati):**
   - ambiente Python (M2.1);
   - download riproducibile di HAM10000, BCN20000 da Figshare, DDI, PAD-UFES-20, HIBA, PH2, Derm7pt e annotazioni di Chanda, con la **licenza registrata per immagine** (M2.2);
   - EDA e divisione per `lesion_id` (M2.3).
4. Testo completo di Anriot 2026; leggere i testi di MDR (regola 11) e AI Act consolidato prima della consegna della tesi.
5. (Opzionale) Caricare su NotebookLM i Word nuovi (S5–S9) e quelli aggiornati (S3).

## 2026-11-10 — Chiusura della Milestone 1
- **Dashboard di uscita dalla M1**, da usare come riferimento nelle milestone successive:
  - [`10_dashboard_M1.md`](10_dashboard_M1.md): si legge in due minuti; scelte chiave con il perché, RQ, pipeline, passi definiti con le issue, cose aperte, mappa dei documenti;
  - [`dashboard/neo_helper_M1.html`](dashboard/neo_helper_M1.html): versione interattiva in un solo file, senza dipendenze, in **italiano, inglese e spagnolo** (selettore in alto a destra). Sette viste:
    - panoramica con contatori animati e percorso della M1;
    - 14 scelte filtrabili per area, ognuna con perché, fonte e grafico;
    - 13 grafici di evidenze dalla letteratura;
    - le due pipeline animate;
    - le domande RQ1–RQ6;
    - la mappa dei 47 blocchi con ciambella e filtro per stato;
    - il Gantt M1–M7 con le issue.
  
  Tema chiaro e scuro, adatta al telefono, rispetta "riduci movimento".
- **Bilancio della M1:**
  - 42 schede di paper;
  - 9 file Word, 21 episodi audio;
  - 4 storyboard;
  - 6 domande di ricerca (cuore: RQ1, RQ2, RQ6);
  - 47 blocchi in 8 livelli;
  - 12 issue chiuse: #1–#10, #31, #32.
- **Milestone 1 chiusa** anche su GitHub.

### Prossimi passi
1. **Milestone 2 (dati e baseline):**
   - ambiente Python con percorso solo CPU (#11);
   - download con licenza e fonte per immagine (#12);
   - EDA e divisione per `lesion_id` (#13);
   - baseline congelate PanDerm, DINOv2, Derm Foundation, ImageNet (#14).
2. **Azioni di Cesar, da decidere:**
   - mail agli autori di PanDerm (bozza pronta);
   - ospedale di contatto;
   - Zotero sì o no.
3. Restano da leggere prima della tesi: il testo completo di Anriot 2026, MDR (regola 11) e il testo consolidato dell'AI Act.

## 2026-11-11 — Avvio della Milestone 2: piano e ambiente (M2.1)
- **Piano della M2 in sei pacchetti**, concordato con Cesar:
  - P1 ambiente (#11);
  - P2 registro dati e HAM10000 (#12, prima parte);
  - P3 EDA e divisione per lesione (#13);
  - P4 baseline congelate (#14);
  - P5 test esterni e dataset per la RQ6 (#12, #13);
  - P6 chiusura con dashboard (#36).
- **Decisioni:**
  - tutta la M2 gira sul Mac (M4, 24 GB): con i backbone congelati non serve una GPU in cloud. Kaggle è la riserva; la scelta per il fine-tuning si fa in M3.1;
  - dati, pesi e vettori **fuori dal repository**, nella cartella della variabile `NEO_DATA_DIR` (predefinita `~/neo-helper-data`);
  - ambiente con **`uv`** e Python 3.12 in `ml/.venv`, con versioni bloccate in `uv.lock`;
  - tracciamento con MLflow in locale;
  - baseline ImageNet: ResNet-50 e ViT-B/16;
  - Derm Foundation in un ambiente TensorFlow separato.
- **GitHub:** descrizione della milestone M2 aggiornata; issue #11, #12 e #14 allineate al piano; nuova issue **#36 M2.5** per la chiusura.
- **Pacchetto P1 fatto** (`ml/`):
  - `pyproject.toml`, `uv.lock`, [`ml/README_it.md`](../ml/README_it.md);
  - `neo/paths.py` (cartelle dei dati), `neo/device.py` (MPS, CUDA o CPU), `neo/check.py` (comando `neo-check`);
  - 12 test superati; prova con 10 immagini finte riuscita su MPS e su sola CPU;
  - PyTorch 2.15.0, timm 1.0.31; l'ambiente occupa 930 MB.
- `.gitignore`: le regole `data/` e `datasets/` valgono ora solo alla radice, così `ml/data/` può contenere gli script di download.
- **Stime da verificare:** dimensioni dei dataset (30–40 GB in tutto) e tempi di calcolo dei vettori; gli script mostreranno le dimensioni reali prima di scaricare.

### Prossimi passi
1. **P2:** schema del registro dati, script di download con modalità di prova, HAM10000 e annotazioni di Chanda.
2. **Azioni di Cesar:** richiesta di accesso a DDI e a Derm7pt; accettare i termini di Derm Foundation su Hugging Face.

## 2026-11-11 — Registro dati e HAM10000 (M2.2, prima parte)
- **Pacchetto P2 fatto** (`ml/neo/data/`, spiegato in [`ml/data/README_it.md`](../ml/data/README_it.md)):
  - catalogo delle fonti con indirizzo, dimensione e checksum MD5 di ogni file;
  - comando `neo-data`: `list`, `download` (di prova finché non si aggiunge `--yes`), `registry`;
  - **registro dati comune**: 23 colonne uguali per tutti i dataset, con licenza e fonte per immagine;
  - convertitore di HAM10000;
  - 25 test superati.
- **Scaricati e verificati** (checksum corretti):
  - HAM10000 dal Dataverse di Harvard, versione 4.0: immagini, metadati, maschere di Tschandl e test ufficiale ISIC 2018 con etichette (3,2 GB);
  - annotazioni di Chanda 2024 da Figshare, versione 9, con i dati dello studio con i lettori (18 MB);
  - a mano, da Cesar: DDI (226 MB) e Derm7pt (152 MB).
  
  La cartella dati occupa 6,0 GB, meno della stima.
- **Registro di HAM10000:** 10.015 immagini, tutte presenti su disco, 600 × 450 pixel nel campione controllato; 7.470 lesioni; 5.340 immagini con istologia; 7.756 dall'Austria e 2.259 dall'Australia. Mancano paziente, fototipo ed etnia.
- **Licenze verificate:** HAM10000 CC BY-NC 4.0; Derm7pt CC BY-NC-ND 4.0; DDI con accordo di Stanford (solo ricerca personale non commerciale, niente ridistribuzione né lavori derivati; ⚠️ letti i primi sei punti). `02_risorse.md` aggiornato. PH2 resta da verificare.
- **Problema con iCloud:** la cartella `Documents` è sincronizzata, e iCloud rompe un ambiente Python tenuto dentro il progetto (file nascosti, collegamenti rinominati in "… 2"). L'ambiente sta ora in `~/.venvs/neo-helper-ml`, indicato a `uv` con la variabile `UV_PROJECT_ENVIRONMENT`; VS Code la imposta da solo con `.vscode/settings.json`. Cesar ha scelto di lasciare il progetto in `Documents`.
- **Da decidere prima delle baseline:** `akiec` contata tra le maligne, come in Tschandl 2020.

### Prossimi passi
1. **P3:** EDA di HAM10000, duplicati, divisione 70/15/15 per `lesion_id`, controllo degli artefatti con MONET.
2. Leggere il testo completo dell'accordo di DDI.

## 2026-11-14 — README in tre lingue e test più espliciti
- **README in inglese, italiano e spagnolo**, su richiesta di Cesar: `README.md` è la versione inglese, `README_it.md` e `README_es.md` le altre due, con il selettore di lingua in cima. Vale per la radice del repository, per `ml/` e per `ml/data/`. Il resto della documentazione in `docs/` resta in italiano.
- **Test più leggibili:** `pytest` ora elenca ogni test per nome con il suo esito; i README di `ml/` spiegano cosa controlla ogni file di test. Nei resoconti delle sessioni i test vanno riportati uno per uno.
- **Ambiente dei documenti ricreato** (`.venv` nella radice, Python 3.10, edge-tts 7.3.1, mutagen 1.48.1, tabulate 0.10.0), dopo una cancellazione per errore. I comandi dati a Cesar funzionano ora da qualunque cartella.
- `CLAUDE.md` aggiornato con queste convenzioni e con la nota su iCloud.

## 2026-11-14 — EDA di HAM10000 e divisione per lesione (M2.3, prima parte)
- **Pacchetto P3, parte senza download** → [`11_eda_ham10000.md`](11_eda_ham10000.md), notebook `ml/notebooks/01_eda_ham10000.ipynb`, cinque grafici in `docs/figures/eda_ham10000_*`.
- **Cosa dicono i dati:**
  - i nevi sono il 67%; la classe più grande è 58 volte la più piccola;
  - il 26% delle lesioni ha più immagini (il 45% delle immagini);
  - tumori tutti con istologia, nevi solo per il 37%;
  - **classe e centro sono legati:** 90% delle `akiec` dall'Australia; `vidir_molemax` è al 94% nevi. Rischio di scorciatoia, da controllare con MONET e con risultati per centro;
  - mancano fototipo e paziente: l'equità per tono si misura solo sui dataset esterni.
- **Duplicati:** 17 coppie quasi identiche, tutte dentro la stessa lesione; nessuna tra lesioni diverse. Scartata l'impronta dHash 8 × 8 (migliaia di falsi allarmi); usata la differenza tra miniature a colori. Da ricontrollare con i vettori in P4.
- **Divisione pubblicata:** `ml/splits/ham10000_lesion_v1.csv`, 70/15/15 per lesione, stratificata, seme 2026: 7.005 / 1.509 / 1.501 immagini. Non si rigenera; il test si usa una volta sola.
- **Codice:** `neo/data/duplicates.py`, `neo/data/split.py`, `neo/plots.py`, comandi `neo-data duplicates` e `neo-data split`. 37 test superati (12 nuovi).
- I notebook si salvano **senza risultati**, perché le immagini di esempio sono sotto licenza CC BY-NC.

### Prossimi passi
1. Controllo degli artefatti con MONET (serve il permesso per scaricare i pesi), poi chiusura di P3.
2. **P4:** baseline congelate. Prima va confermato se `akiec` conta tra le maligne.

## 2026-11-17 — Controllo degli artefatti con MONET (M2.3)
- **Pesi di MONET scaricati** (1,71 GB, CC BY-NC-SA 4.0) in `weights/monet/`. Il repository su Hugging Face si chiama ora `suinleelab/monet`; revisione fissata nel catalogo. Il downloader verifica anche SHA-256 e impronta git.
- **Punteggi dei concetti** (`neo/concepts.py`) con la formula del tutorial degli autori; i vettori coincidono con quelli della libreria. Vettori di HAM10000 calcolati in 11,5 minuti sul Mac (MPS) e salvati in `embeddings/`: serviranno anche in M3.4.
- **MONET sulle dermoscopie, controllo a occhio** (24 immagini per concetto, giudizio mio): bene i **peli**; **non affidabili** penna, righello, adesivo, bordo nero e bolle, perché MONET confonde il colore della lesione con l'artefatto ("penna viola" trova le lesioni vascolari). Prima risposta, parziale, alla domanda aperta della M1.
- **Bordo nero misurato sui pixel** (`neo/data/artifacts.py`): 955 immagini (9,5%), il 91% da `vidir_modern`; 16,7% delle maligne contro 7,8% delle benigne, e la differenza resta anche dentro `vidir_modern` (31,7% contro 23,6%). **Possibile scorciatoia**: nelle baseline i risultati vanno riportati con e senza bordo nero.
- Penna, righello, adesivo e bolle restano non misurati: servirebbe un campione annotato a mano.
- `11_eda_ham10000.md` §7 completato; comando `neo-data artifacts`; 51 test.

### Prossimi passi
1. Prova di Cesar e commit del pacchetto P3.
2. **P4:** baseline congelate. Da confermare prima: `akiec` tra le maligne.
- **Riassunto della prima parte della M2:** [`12_riassunto_M2_parte1.md`](12_riassunto_M2_parte1.md), con il Word `outputs/milestone2/M2_parte1_ambiente_dati_EDA.docx` (riassunto + EDA con i grafici) da caricare su NotebookLM. `tools/build_word.sh` costruisce ora anche i riassunti di milestone.
- **Deciso (2026-11-17):** `akiec` conta tra le maligne nel punteggio di malignità, insieme a `mel` e `bcc`, come in Tschandl 2020.

## 2026-11-20 — Dashboard della M2: dati, codice e test collegati
- Cesar ha chiesto di poter **seguire il codice**, non solo i resoconti in chat. Ho proposto alcune opzioni (da scegliere) e, intanto, costruito la dashboard della M2.
- **Dashboard** [`dashboard/neo_helper_M2.html`](dashboard/neo_helper_M2.html), con riepilogo in [`13_dashboard_M2.md`](13_dashboard_M2.md): sette viste (dove siamo, flusso, codice, test, dati, risultati e decisioni, come seguire), in italiano, inglese e spagnolo, tema chiaro e scuro, senza dipendenze.
- **I fatti si rigenerano dal codice** con `tools/build_dashboard_m2.py`: legge i moduli (funzioni, collegamenti tra file, comandi), esegue i test e ne registra gli esiti, misura la cartella dei dati, legge i commit. Prima esecuzione: 13 moduli, 1.311 righe di codice, 52 test superati, 8,1 GB di dati, 6 commit della M2.
- La mappa del codice mostra chi usa chi: in alto il comando `neo-data`, in basso le fondamenta (`paths`, `device`, `sources`, `split`...).
- **Grafici riproducibili:** rieseguire il notebook cambiava i file SVG (data e identificativi casuali) senza cambiare il disegno. Ora `neo/plots.py` salva senza data e con identificativi fissi; nuovo test `test_saved_svg_is_identical_when_drawn_twice` (52 test).

## 2026-11-28 — Come seguire il codice: dashboard, pull request, schede
- **Scelta di Cesar:** tre strumenti insieme (A + C + D):
  - la **dashboard** della M2, rigenerata dal codice a fine pacchetto (controllo visivo);
  - **una pull request per pacchetto**, con giro guidato e commenti sulle righe importanti; la versione principale cambia solo quando Cesar approva e unisce;
  - le **schede del codice** in italiano, una per file, da ascoltare su NotebookLM.
- **Schede del codice:** [`14_schede_codice_M2.md`](14_schede_codice_M2.md) e il Word `outputs/milestone2/M2_schede_del_codice.docx`; `tools/build_word.sh` le costruisce insieme al riassunto.
- Regole scritte in `CLAUDE.md` (sezione "How Cesar follows the code").
- Questo lavoro, la dashboard e la decisione su `akiec` vanno su GitHub con la **prima pull request**.

### Prossimi passi
1. Cesar legge la pull request e la unisce.
2. **P4:** baseline congelate, sul ramo `m2-p4-baselines`, partendo dai backbone liberi (ImageNet e DINOv2) con la prova di download.

## 2026-11-28 — P4 iniziato: backbone liberi e vista "Modelli"
- **Prima pull request unita da Cesar** (#37). Il merge resta manuale, per scelta: è il momento del controllo.
- **Ramo `m2-p4-baselines`.** Nel catalogo i tre backbone liberi, a revisione fissata, verificati con SHA-256: ResNet-50 (102 MB), ViT-B/16 (346 MB), DINOv2 ViT-L/14 (1,22 GB). **Scaricati**, tutte le impronte corrette; licenza Apache 2.0 (ImageNet ha termini solo per la ricerca: da ricordare fuori dalla tesi).
- **`neo/backbones.py`:** carica ogni backbone dai nostri pesi verificati, lo congela, prepara l'immagine a 224 pixel (cambia solo la normalizzazione dei colori) e descrive l'architettura. Numeri letti dal codice: ResNet-50 23,5 milioni di parametri, vettore 2.048; ViT-B/16 85,8 milioni, 196 tasselli, 12 blocchi, vettore 768; DINOv2 303,2 milioni, 256 tasselli, 24 blocchi, vettore 1.024. 13 test nuovi (66 in tutto).
- **Connettore Hugging Face** usato per confrontare i parametri con le schede dei modelli (25,6, 86,6 e 304,4 milioni compreso il classificatore, che noi togliamo).
- **Dashboard, nuova vista "Modelli e architettura"**, su richiesta di Cesar:
  1. l'architettura di Neo Helper: cosa si costruisce una volta e cosa succede a ogni foto, con lo stato di ogni blocco e il segno "Sei qui";
  2. il pacchetto P4: cosa è congelato (DINOv2: 303 milioni di pesi) e cosa si addestra (la testa: 7.175 pesi);
  3. dentro i modelli: disegni di CNN e ViT, con i numeri letti dal codice;
  4. confronto dei sei modelli (RQ1).
- Schede del codice aggiornate con la scheda di `neo/backbones.py`.

### Prossimi passi
1. Calcolare e salvare i vettori delle 10.015 immagini con i tre backbone.
2. Testa lineare e metriche sulla validazione; poi pull request di P4a.

## 2026-11-30 — P4a: prime linee di base con backbone congelati
- **Vettori:** nuovo comando `neo-data embed ham10000`. Le 10.015 immagini passano una volta in ciascun backbone, sulla GPU del Mac: ResNet-50 in 75 secondi, ViT-B/16 in 154, DINOv2 in 11 minuti. File in `~/neo-helper-data/embeddings/` con l'elenco delle immagini. Controlli: nessun valore rotto, ordine uguale al registro; 2 coppie di righe identiche (doppioni esatti già noti, mai tra lesioni diverse).
- **Testa lineare** (`neo/heads.py`): standardizzazione + regressione logistica a classi bilanciate. C scelto tra 8 valori con 5 fold per lesione dentro il solo addestramento.
- **Metriche** (`neo/metrics.py`): accuratezza bilanciata, AUC per classe, punteggio di malignità (akiec + bcc + mel) con AUC, specificità a sensibilità 90/95%, AUC parziale sopra 80% di sensibilità; intervalli al 95% con 1.000 rimescolamenti **per lesione**.
- **Comando `neo-baseline ham10000`** (`neo/baseline.py`): misura sulla **sola validazione** (1.509 immagini, 283 maligne), in tutto e per centro, con e senza bordo nero, solo istologia. Prove registrate in **MLflow** locale (`~/neo-helper-data/mlruns`); tabella in `ml/results/`.
- **Risultati (validazione):**

  | | ResNet-50 | ViT-B/16 | DINOv2 ViT-L/14 |
  |---|---|---|---|
  | Accuratezza bilanciata | 0,616 | 0,689 | 0,682 |
  | AUC maligno/benigno | 0,881 | 0,913 | 0,911 |
  | Specificità a sensibilità 95% | 0,543 | 0,613 | 0,644 |
  | AUC solo istologia | 0,792 | 0,846 | 0,835 |

  ViT-B/16 e DINOv2 alla pari, ResNet-50 sotto. Sulle sole diagnosi istologiche l'AUC scende di circa 7 punti e nessun centro, da solo, arriva al risultato complessivo: parte del risultato viene dalla differenza tra centri (il confondimento visto nell'EDA). Con il bordo nero l'AUC è un po' più bassa, ma gli intervalli si sovrappongono. vidir_molemax ha solo 3 maligne in validazione: non interpretabile.
- **Due errori trovati e corretti:**
  1. la prima prova cercava la parte `validation`, ma nella divisione si chiama `val`: nessuna immagine, il programma si è fermato. Ora c'è un controllo e un test sui nomi delle parti;
  2. C scelto sul bordo della griglia (0,001 era il valore più piccolo): griglia allargata a 0,0001–1 e avviso automatico. DINOv2 è passato a C = 0,003.
- MLflow 3.18 aggiunto all'ambiente. Dashboard: risultati di P4a nella vista "Modelli", due nuovi passi nel flusso, testi dei moduli e dei test nuovi. Schede del codice: `metrics`, `heads`, `baseline`. 80 test superati.

### Prossimi passi
1. Cesar legge e unisce la pull request di P4a.
2. **P4b, PanDerm:** pesi su Google Drive senza impronta e codice degli autori da usare, da valutare insieme prima di scaricare.

## 2026-12-08/09 — P4b: PanDerm
- **Spiegazione di timm** aggiunta al Word di P4 (`M2_P4_baseline_congelate.docx`), prima della guida al codice.
- **Download** (con il permesso di Cesar): checkpoint degli autori `panderm_ll_data6_checkpoint-499.pth`, 1,42 GB, da Google Drive. Gli autori non pubblicano un'impronta: nel catalogo (`sources.py`) c'è la **nostra** SHA-256, presa al download. Il file si apre in modalità "solo pesi", che non esegue codice. Dentro: 458 voci, di cui 366 dell'encoder (303,3 milioni di pesi) e 92 solo per il pre-addestramento.
- **Traduzione in timm** (`ml/neo/panderm.py`): il codice degli autori è CC BY-NC-ND e non si copia. I pesi vanno nel ViT-L/16 di timm traducendo tre cose: bias q/v → un bias unico con zeri per le chiavi; `gamma_1/2` → layer scale; posizioni seno-coseno (nel file ci sono già, uguali alla formula entro 1,2·10⁻⁷). Caricamento rigoroso: se manca un peso si ferma.
- **Controllo di equivalenza**, una volta sola e fuori dal progetto, con il codice degli autori: stesse 3 immagini più una casuale, differenza massima 4,8·10⁻⁶ su valori intorno a 0,36, coseno 0,99999994; le 92 voci lasciate da parte sono le stesse per loro e per noi. Un intoppo: il loro file registra i modelli in timm e va caricato come modulo con un nome.
- **Test:** `test_panderm.py` (7 test, su un ViT piccolo scritto "alla PanDerm") e PanDerm nei test parametrizzati di `test_backbones.py`. 89 test superati, nessuno saltato.
- **Vettori:** 10.015 immagini in 508 secondi sulla GPU del Mac.
- **Risultati (validazione):** C = 0,03.

  | | ResNet-50 | ViT-B/16 | DINOv2 | PanDerm |
  |---|---|---|---|---|
  | Accuratezza bilanciata | 0,616 | 0,689 | 0,682 | **0,769** |
  | AUC maligno/benigno | 0,881 | 0,913 | 0,911 | **0,927** |
  | Specificità a sensibilità 95% | 0,543 | 0,613 | 0,644 | **0,676** |
  | AUC solo istologia | 0,792 | 0,846 | 0,835 | **0,870** |

  Il divario tra risultato complessivo e sole diagnosi istologiche scende da 7–8 a 6 punti: nella direzione giusta, ma dentro gli intervalli. Il guadagno più grande è a rosendahl (accuratezza bilanciata da 0,52 a 0,73).
- **Sovrapposizione con il pre-addestramento ⚠️:** letto il Methods dell'articolo (arXiv 2410.15038). HAM10000 non è tra le 11 fonti; la fonte dermoscopica più grande (MMT, oltre 150 cliniche in Australia e Nuova Zelanda) non nomina lo studio Rosendahl; ma non c'è nessuna ricerca di duplicati con i dati di valutazione. Rischio basso, non escluso.
- **Protocollo degli autori (controllo di sensibilità):** lato corto a 256 e ritaglio di 224, std 0,228, con uno script una tantum fuori dal progetto. Accuratezza bilanciata 0,791 (contro 0,769), AUC maligno 0,930 (0,927), specificità a 95% 0,659 (0,676), AUC solo istologia 0,873 (0,870); C = 0,01. Differenze piccole, in tutte e due le direzioni: si tiene il nostro protocollo, uguale per tutti.
- Dashboard: PanDerm tra i modelli nel codice e nei risultati, modulo `neo.panderm`, 7 test nuovi, storia, decisioni e punti aperti. Scheda del codice di `panderm.py`; riassunto P4 con la sezione P4b; README di `ml/` nelle tre lingue; nota sulla licenza in `02_risorse.md`.

### Prossimi passi
1. Cesar legge e unisce la pull request di P4b.
2. **P4c, Derm Foundation:** TensorFlow, 448 pixel, accesso con il token Hugging Face di Cesar.
3. Confronto appaiato tra i backbone (bootstrap sulle stesse immagini).


## 2026-12-14 — Guida a PanDerm dentro timm, nuova regola per i Word
- **Guida nuova** [16_panderm_in_timm.md](16_panderm_in_timm.md), Word `M2_P4b_panderm_in_timm.docx`: architettura e pesi sono due cose diverse; usiamo l'architettura di timm con i pesi di PanDerm, non il contrario. Il file degli autori, le tre traduzioni (bias q/v, layer scale, posizioni seno-coseno), il controllo rigoroso, la prova con il loro codice e i test. Ultima sezione: cosa si può fare fuori dalla ricerca (l'architettura è libera, i pesi no; in più valgono i limiti dei dati e le regole sui dispositivi medici).
- **Nuova regola per i Word** (decisa da Cesar): non si sovrascrive più un Word esistente. Ogni passo di pacchetto e ogni guida ha un file nuovo; `tools/build_word.sh <file.docx>` costruisce solo quello. Scritta in `CLAUDE.md`.
- **Domanda di Cesar sulla testa:** modelli più complessi della regressione logistica erano previsti solo in M3.1 (#15, fine-tuning). Deciso con Cesar di aggiungere il gradino intermedio: **P4d, teste più ricche sui backbone congelati**, prima di P4c.
- **Letteratura per P4d** (schede in `docs/papers/`): Psomas 2026 (ICLR, *attentive probing*): per i modelli pre-addestrati con masked image modelling, come PanDerm, la testa lineare sul token di classe sottovaluta il backbone, una testa ad attenzione sui tasselli recupera da 2 a 17 punti su ImageNet, DINOv2 meno di 1. Yuceyalcin 2026 (benchmark di 10 foundation model in dermoscopia): la MLP è quasi sempre la testa migliore; PanDerm Large va malissimo e gli autori pensano a un checkpoint difettoso, ma noi abbiamo verificato che il checkpoint, caricato bene, è il migliore dei nostri quattro: probabile problema di caricamento nel loro lavoro ⚠️.
- **Piano P4d** in [17_piano_P4d_teste.md](17_piano_P4d_teste.md): tre livelli (teste sul vettore salvato; token di classe + media dei tasselli; testa ad attenzione sui tasselli), regole uguali per tutte le teste, confronto appaiato. Roadmap aggiornata, issue #14 con il piano di P4d, commento su #15.
- PR #40 (P4b) unita da Cesar; questa guida era arrivata dopo l'unione ed è passata sul nuovo ramo `m2-p4d-heads`.

## 2026-12-15/16 — P4d: oltre la testa lineare
- **Codice nuovo:**
  - `ml/neo/probes.py` contiene nove teste: logistica, logit adjustment, MLP, kNN, prototipi, SVM, boosting e due teste ad attenzione. Le impostazioni si scelgono con 5 fold per lesione sulla log-loss bilanciata, con al massimo 24 combinazioni per testa.
  - `ml/neo/head_study.py` è il comando `neo-heads`, con tre livelli scelti da `--features`. Fa i confronti appaiati sulle stesse immagini con `metrics.paired_difference`.
  - `neo-data tokens` salva il token di classe con la media dei tasselli e, su richiesta, tutti i tasselli: 4,0 GB per PanDerm e 5,3 GB per DINOv2, con il permesso di Cesar.
- **Nuova regola di Cesar:** ogni calcolo lungo stampa nel terminale una riga di avanzamento con la percentuale. I lavori lunghi girano nel pannello Terminale dell'app, con `caffeinate`. All'inizio Cesar non vedeva l'avanzamento di P4d-2, perché non gli avevo indicato la scheda giusta.
- **Livello 1 (token di classe):** logistica, logit adjustment e MLP sono alla pari, con PanDerm a 0,78–0,79 di accuratezza bilanciata. MLP contro logistica: +0,008 [−0,018; +0,040].
  - La SVM ha la migliore AUC di malignità su PanDerm (0,938).
  - kNN, prototipi e boosting sono sotto.
  - Il logit adjustment aiuta DINOv2 e ViT-B, e dà le probabilità più oneste.
  - Due prove di regolazione: la MLP andava in sovradattamento, ed è passata a dropout più forte e input dropout. Le griglie sono state allargate una volta.
- **Livello 2 (token di classe + media):** aiuta DINOv2 (logistica +0,040, avanti nel 97%), non PanDerm.
- **Livello 3 (testa ad attenzione, Psomas 2026):**
  - Primo giro: DINOv2 sale a 0,766 (+0,085 sulla logistica). PanDerm resta a 0,795, con +0,01 di AUC di malignità.
  - Ho visto che conta soprattutto la durata dell'addestramento: la testa va in sovradattamento.
  - Secondo giro (`attentive_reg`), deciso con Cesar: più dropout, epoche scelte, 3 semi. PanDerm arriva a **0,828** [0,789; 0,865], +0,043 su logit adjustment (avanti nel 98,9%). Le probabilità però sono meno oneste: log-loss bilanciata 0,638 contro 0,598.
  - Il secondo giro è stato deciso dopo aver visto la validazione: il risultato è da confermare su dati mai toccati.
- **Limiti annotati:** impostazioni al bordo della griglia per il gamma della SVM, per il boosting e per le epoche di DINOv2. Il sottogruppo "solo istologia" è instabile. TabPFN-2.5 e "ultimi 4 blocchi" non sono stati provati.
- **Documenti:** riassunto [18_riassunto_M2_P4d.md](18_riassunto_M2_P4d.md), con due Word nuovi:
  - `M2_P4d_teste_risultati.docx`;
  - `M2_P4d_schede_del_codice.docx`, con le schede di `probes` e `head_study`.

  Dashboard rigenerata: nuovo passo nel flusso, moduli e test nelle tre lingue, storia, decisioni e punti aperti. 118 test superati.

### Prossimi passi
1. Cesar legge e unisce la pull request di P4d.
2. **P4c, Derm Foundation**, con tutte le teste già pronte.
3. TabPFN-2.5: prima la licenza, poi il permesso per il download.

## 2026-12-20 / 22 — M2, pacchetto P4c: Derm Foundation e TabPFN-2.5
- **Preparazione:**
  - Lette le condizioni di Derm Foundation (Health AI Developer Foundations) e la licenza di TabPFN-2.5 (v1.1, solo ricerca non commerciale).
  - Cesar ha creato un token di sola lettura su Hugging Face e ha fatto il login sul Mac. Il token non è mai passato dalla chat: il downloader lo legge dal Mac e lo manda solo a huggingface.co.
  - Con il permesso di Cesar: installati `tabpfn` nell'ambiente ML e TensorFlow 2.22 in un **secondo ambiente**, `~/.venvs/neo-helper-tf` (`ml/tf/`). Scaricati Derm Foundation (1,53 GB) e TabPFN (43 MB), impronte verificate.
- **Derm Foundation:**
  - Studiando il grafo del modello ho visto che porta da solo le immagini a 448 × 448 **deformandole**. Lo script `ml/tf/embed_derm_foundation.py` prima ritaglia il quadrato centrale, come per gli altri backbone.
  - Vettori di 6.144 numeri, calcolati sul processore in **8 ore e 41 minuti**. In `neo` è un "backbone esterno": i suoi vettori si leggono come gli altri.
  - Risultati: con logit adjustment 0,755, **3 punti sotto PanDerm**. Con logistica e MLP PanDerm è avanti nel 99% dei rimescolamenti. Con **kNN e prototipi invece vince Derm Foundation** (+0,034 e +0,076).
  - Possibile sovrapposizione con il dataset australiano ⚠️: su rosendahl Derm Foundation è il peggiore dei tre backbone, quindi un vantaggio da memoria non si vede.
- **TabPFN-2.5:**
  - Testa nuova `tabpfn`, solo per vettori fino a 2.000 numeri (PanDerm, DINOv2).
  - Il primo giro si è fermato alla fine: un'impostazione sì/no non si poteva scrivere nella tabella. Corretto con un test, e rilanciato.
  - Risultati: PanDerm 0,790, DINOv2 0,688. È **alla pari con la logistica**, con AUC di malignità un po' peggiore e probabilità meno oneste.
- **Lavori lunghi:** sempre nel pannello Terminale (schede «P4c Derm Foundation» e «P4c TabPFN») con la percentuale. Il Mac è rimasto acceso grazie a `caffeinate`.
- **Documenti:**
  - riassunto [19_riassunto_M2_P4c.md](19_riassunto_M2_P4c.md), con due Word nuovi: `M2_P4c_derm_foundation_tabpfn.docx` e `M2_P4c_schede_del_codice.docx`;
  - README di `ml/` aggiornati nelle tre lingue (`tf/`, `probes`, `head_study`);
  - dashboard rigenerata con il nuovo passo, i test, la storia, le decisioni e i punti aperti. 126 test superati.

### Prossimi passi
1. Cesar legge e unisce la pull request di P4c.
2. Chiusura di P4: scegliere il riferimento per M3 (PanDerm + logit adjustment, con la testa ad attenzione come candidata) ed eventualmente allargare le griglie al bordo.
3. P5: test esterni.

## 2026-12-22 — M2, chiusura del pacchetto P4
- Cesar ha unito la pull request di P4c (#42) e ha deciso di chiudere P4 **senza allargare le griglie** dove il valore migliore è al bordo: nessuna di quelle teste è vicina alle migliori.
- **Tempi su sola CPU (RQ6):** nuovo comando `neo-timing` (`ml/neo/cpu_timing.py`, 4 test).
  - PyTorch su questo Mac usa di serie 4 thread (i core veloci dell'M4). Due giri: 4 thread e 2 thread, per imitare un portatile modesto.
  - PanDerm: 0,13 s per caso con 4 thread, 0,25 s con 2. La testa di riferimento si addestra in 1–2 secondi; la testa ad attenzione in circa 2,5–4,5 minuti (estrapolato da 2 epoche).
  - La ResNet-50 sul processore è più lenta a gruppi di 32 che un'immagine alla volta: ricontrollato senza leggere le immagini, è reale.
  - Limite: l'M4 è molto veloce; un PC economico sarà più lento. Da rimisurare in M5.
- **Riferimento per M3:** PanDerm + logistica con logit adjustment (0,785, probabilità più oneste). Candidata: testa ad attenzione regolarizzata (0,828), da confermare in M3.1.
- **Documenti:**
  - riassunto finale [20_chiusura_M2_P4.md](20_chiusura_M2_P4.md), con due Word nuovi: `M2_P4_chiusura.docx` e `M2_P4_schede_del_codice_finali.docx`;
  - roadmap con M2.4 spuntato, README nelle tre lingue, dashboard (P4 fatto, nuovo passo «Tempi su sola CPU»). 130 test superati.

### Prossimi passi
1. Cesar legge e unisce la pull request di chiusura; l'issue #14 si chiude con il merge.
2. **P5, test esterni:** dataset esterni, i loro vettori con PanDerm e DINOv2, duplicati tra dataset.

## 2026-12-26 — M2, pacchetto P5a: DDI e Derm7pt nel registro
- Cesar ha unito la pull request di chiusura di P4 (#43) e ha approvato il piano di P5 in quattro passi: P5a DDI e Derm7pt, P5b collezioni ISIC, P5c BCN20000 e duplicati tra dataset, P5d PH2 e un dataset asiatico. La valutazione sui test esterni resta in M3.5.
- **Licenze lette per intero:**
  - **DDI:** accordo di Stanford, letto tutto sulla pagina di Stanford AIMI. Solo ricerca personale non commerciale; non si pubblica né si condivide nessuna parte del dataset, neanche il link; niente reidentificazione; Stanford può chiedere di cancellare le copie. Di DDI pubblichiamo solo numeri. ⚠️ L'accordo non parla dei vettori: li teniamo privati come le immagini.
  - **Derm7pt:** CC BY-NC-ND 4.0, dal README dentro lo zip; tutti i diritti al dott. Argenziano.
- **Codice:**
  - due convertitori nuovi, `ml/neo/data/ddi.py` e `ml/neo/data/derm7pt.py`, collegati a `neo-data registry`;
  - vocabolario esteso con `scc`, `other_malignant`, `other_benign` e `other`; fototipo anche in gruppi (`3-4`);
  - corretto `registry.load()`: caricando tutti i registri insieme, prima avrebbe letto come registri anche le tabelle accessorie della stessa cartella (duplicati, artefatti);
  - 9 test nuovi in `test_external_datasets.py`. 139 test superati.
- **Risultati:**
  - **DDI:** 656 immagini, 174 maligne per noi (171 per DDI: differiscono 4 cheratosi attiniche e un nevo di Reed atipico). Nei fototipi V-VI nessun basocellulare e molte maligne fuori dalle 7 classi (micosi fungoide, Kaposi). Tre coppie di quasi duplicati.
  - **Derm7pt:** 1.011 casi, 2.013 immagini (9 casi senza foto clinica). Nessun duplicato, né dentro né con DDI e HAM10000.
  - Vettori dei quattro backbone PyTorch per entrambi, nella scheda del Terminale «P5a vectors», con la percentuale.
- **Documenti:**
  - riassunto [21_riassunto_M2_P5a.md](21_riassunto_M2_P5a.md), con due Word nuovi: `M2_P5a_ddi_derm7pt.docx` e `M2_P5a_schede_del_codice.docx`;
  - README di `ml/` e `ml/data/` nelle tre lingue, roadmap, schede del codice, dashboard (P5 in corso, storia e decisione del 26/12).

### Prossimi passi
1. Cesar legge e unisce la pull request di P5a.
2. **P5b:** programma di download per le collezioni dell'archivio ISIC (HIBA, PAD-UFES-20, BALD, MSKCC Skin Tone, Chilean SK); prima la prova con file e dimensioni vere, poi il permesso. Correggere il DOI di HIBA (l'archivio ISIC dà 10.34970/559884).

## 2026-12-27/28 — M2, pacchetto P5b: sei collezioni ISIC nel registro
- Cesar ha unito la pull request di P5a (#44). Decisione del 27/12: la divisione resta **per lesione** anche dove l'ISIC dà l'ID del paziente; il paziente si tiene come informazione, e il rischio di pazienti condivisi in HAM10000 si dichiara come limite.
- Collezioni scelte, con le due aggiunte decise da Cesar (DERM12345, MSKCC Skin Tone): HIBA (175), PAD-UFES-20, BALD, cheratosi cilene (534), DERM12345, MSKCC Skin Tone. Licenze CC BY, BALD CC BY-NC.
- **Codice:** nuovo `ml/neo/data/isic.py` e sottocomando `neo-data isic` (prova a vuoto, poi `--yes`). L'elenco di ogni collezione è fissato (numero, byte, impronta); ogni immagine si controlla con l'MD5 di S3 e con la dimensione dell'API. 9 test nuovi in `test_isic.py`; 148 test superati.
- **Sorpresa nel download:** da dicembre l'ISIC aggiunge a ogni JPEG due blocchi di licenza (circa 3 kB) che la dimensione dell'API non conta. Il primo download si è fermato; ora i due blocchi si tolgono dal conto.
- **Risultati:** 21.973 immagini (8,54 GB), tutte con la dimensione giusta; sei registri costruiti. Le uniche differenze di malignità con l'ISIC sono le cheratosi attiniche "indeterminate".
- **Vettori** dei quattro backbone PyTorch: circa 66 minuti in tutto.
- **Duplicati** su tutti i nove registri (34.657 immagini): nessuno tra dataset diversi, neanche BALD–HAM10000. Dentro: 16 foto doppie in PAD-UFES-20 (13 con due diagnosi diverse ⚠️), 2 in HIBA, 133 in DERM12345 (quasi tutte dello stesso paziente), in MSKCC quasi solo falsi allarmi su pelle sana.
- **Documenti:** riassunto [22_riassunto_M2_P5b.md](22_riassunto_M2_P5b.md), con due Word nuovi: `M2_P5b_collezioni_isic.docx` e `M2_P5b_schede_del_codice.docx`; README nelle tre lingue, roadmap, schede del codice, dashboard.

- **Decisione di Cesar (28/12, commento nella PR #45):** in PAD-UFES-20 le 13 coppie di foto identiche con diagnosi diverse non si usano; delle altre coppie si tiene una copia sola. Stessa regola, una copia sola, per HIBA e DERM12345.

### Prossimi passi
1. Cesar legge e unisce la pull request di P5b.
2. **P5c:** BCN20000 da Figshare (prova a vuoto, poi il permesso) e i suoi duplicati contro i nove registri.
3. **P5d:** PH2 e un dataset asiatico.

## 2026-12-28 — M2, pacchetto P5c: BCN20000 nel registro
- Cesar ha unito la pull request di P5b (#45) e ha esteso la regola dei duplicati: una copia sola anche in HIBA e DERM12345.
- **Licenza:** l'API di Figshare oggi lascia vuoto il campo; la pagina pubblica dice CC BY 4.0, come il 9/11.
- **Download:** con il permesso di Cesar solo la parte con diagnosi (6,37 GB, MD5 giusti). Il CSV di test conferma che le 6.533 immagini di test non hanno diagnosi: lo zip di test (3,33 GB) resta su Figshare.
- **Codice:** BCN20000 nel catalogo (`sources.py`, gruppo `test` a parte), nuovo convertitore `ml/neo/data/bcn20000.py`, `neo-data registry bcn20000`. 5 test nuovi in `test_bcn20000.py`; 153 test superati.
- **Registro:** 12.413 immagini, 3.576 lesioni, 6.834 maligne per noi; istologia per MEL, BCC e SCC. ⚠️ Non è detto se SCC comprenda l'in situ.
- **Vettori** dei quattro backbone PyTorch: circa un'ora.
- **Duplicati** su dieci registri (47.070 immagini): nessuno tra BCN20000 e gli altri. Dentro: 140 coppie della stessa lesione; 10 file identici sotto due lesioni (tre lesioni registrate due volte, una con melanoma e nevo ⚠️); 5 falsi allarmi dovuti al bordo nero. Vale la regola del 28/12.
- **Documenti:** riassunto [23_riassunto_M2_P5c.md](23_riassunto_M2_P5c.md), due Word nuovi: `M2_P5c_bcn20000.docx` e `M2_P5c_schede_del_codice.docx`; README nelle tre lingue, roadmap, schede del codice, dashboard.

### Prossimi passi
1. Cesar legge e unisce la pull request di P5c.
2. **P5d:** PH2 e un dataset asiatico, con la prova a vuoto prima di ogni download.

## 2026-12-29 / 30 — M2, pacchetto P5c: Derm Foundation su tutti i registri di P5
- Cesar ha chiesto perché mancavano i vettori di Derm Foundation. Esistevano solo per HAM10000, perché in TensorFlow sul Mac gira solo sul processore.
- Calcolati per i nove registri di P5, dal più piccolo al più grande: **37.055 immagini in circa 20 ore e mezza**, 2 secondi a immagine in media. Avanzamento nel pannello Terminale, log in `NEO_DATA_DIR/logs`.
- **Intoppo:** il 30/12 alle 05:01 la shell del terminale si è riavviata insieme all'app e ha chiuso il calcolo di BCN20000 al 3%. Gli otto registri già fatti erano salvi. Rilanciato con `nohup`, staccato dal terminale; lo script salta i registri già fatti.
- Ora tutti i registri di P5 hanno i vettori dei cinque backbone. Tabella dei tempi nel riassunto [23_riassunto_M2_P5c.md](23_riassunto_M2_P5c.md).
- **Word:** `M2_P5c_bcn20000.docx` non è stato ricostruito, per non sovrascrivere quello che Cesar ha già.

### Prossimi passi
1. Cesar legge e unisce la pull request di P5c (#46).
2. **P5d:** PH2 e un dataset asiatico, con la prova a vuoto prima di ogni download.

## 2026-12-31 — M2, pacchetto P5d: DDI-2 nel registro, PH2 in sospeso
- Cesar ha unito la pull request di P5c (#46). Nuovo branch `m2-p5d-ph2-asian`.
- **Dataset asiatico:** l'unico pubblico con licenza chiara e diagnosi istologica è **DDI-2** (Stanford, 665 foto cliniche di 550 pazienti asiatici). Asan e XiangyaDerm hanno condizioni di accesso non chiare. Nessun dataset asiatico dermoscopico pubblico.
- **DDI-2:** Cesar ha chiesto l'accesso su Redivis e l'ha scaricato a mano in `raw/ddi2`. Accordo letto per intero: è lo stesso di DDI, quindi nessuna immagine nei documenti. Tutti i 665 MD5 sono giusti.
- **Codice:** nuovo `ml/neo/data/ddi2.py` e `neo-data registry ddi2`. Lo spinocellulare in situ e la cheratosi attinica vanno in `akiec`, come in DDI e HAM10000. Ogni foto è una lesione; l'ID del paziente resta. Il convertitore trova i file anche quando il nome cambia (`.JPG`, `_cropped`). 5 test nuovi; 158 test superati.
- **Registro:** 665 foto, 550 pazienti, 88 maligne per noi (19 differenze di malignità con DDI-2, tutte scelte nostre). Fototipi da 2 a 5. ⚠️ Non è detto come è stato valutato il fototipo.
- **Vettori** dei cinque backbone: pochi minuti per i PyTorch, 54 minuti per Derm Foundation.
- **Duplicati** su undici registri (47.735 immagini): nessuna coppia tra dataset diversi, nessuna dentro DDI-2.
- **PH2:** il sito ufficiale di Porto non esiste più. Con il permesso di Cesar ho letto la copia archiviata della pagina: solo ricerca e didattica, ridistribuzione vietata. Il link Dropbox degli autori è morto. Le copie di terzi non si usano. Strada possibile: Cesar scrive a Teresa Mendonça (Porto).
- **Documenti:** riassunto [24_riassunto_M2_P5d.md](24_riassunto_M2_P5d.md), due Word nuovi: `M2_P5d_ddi2.docx` e `M2_P5d_schede_del_codice.docx`; README nelle tre lingue, roadmap, schede del codice, dashboard.

### Prossimi passi
1. Cesar legge e unisce la pull request di P5d.
2. Chiudere la Milestone 2 (P6, #36), poi la Milestone 3.

- **Decisione di Cesar, 31/12: PH2 si toglie.** Non si scrive agli autori. Aggiornati roadmap, domande di ricerca (H1c senza PH2), riassunto di P5d e dashboard. Il Word `M2_P5d_ddi2.docx` già consegnato non è stato ricostruito: dice ancora "in sospeso".

## 2026-12-31 — M2, pacchetto P6: data card e chiusura della Milestone 2
- Cesar ha unito la pull request di P5d (#47). Nuovo branch `m2-p6-closing`.
- **Issue #12** aggiornata con il permesso di Cesar: spuntati gli accessi (DDI, Derm7pt, Derm Foundation), aggiunta la nota su PH2 tolto e sui dataset entrati in P5.
- **Data card (resto della #13):** nuovo `ml/neo/data/datacard.py` e `neo-data datacard`. Per ogni registro conta, dal registro stesso, immagini, lesioni, pazienti, modalità, diagnosi e conferma, fototipi e come sono valutati, sesso, età, sedi, centri, paesi, licenze e DOI. Quello che la fonte non dice è "sconosciuto", mai indovinato. 5 test nuovi; **163 test superati**.
- **Cosa dice la data card:**
  - il training non ha fototipi;
  - le pelli V–VI con diagnosi vera sono poco più di 200 immagini;
  - la quota di maligne va dallo 0% al 79% tra i registri;
  - lo spinocellulare manca in HAM10000.
  
  Commento in [25_data_card_M2.md](25_data_card_M2.md).
- **Dashboard:** nella scheda Dati c'è la tabella degli 11 registri e, come esempio, la scheda completa del registro scelto (richiesta di Cesar). Nessuna immagine. Pacchetti P1–P6 tutti "fatto".
- **Risorse:** `02_risorse.md` con dimensioni e licenze verificate. Aggiunti DERM12345 e DDI-2, PH2 barrato. ⚠️ Il DOI di HIBA scritto prima (10.34970/587329) non è quello della collezione usata (10.34970/559884).
- **Roadmap:** Fase 2 spuntata e chiusa. Riassunto di uscita in [26_chiusura_M2.md](26_chiusura_M2.md).
- **Word nuovi:** `M2_P6_chiusura_M2.docx`, `M2_P6_data_card.docx`, `M2_P6_schede_del_codice.docx`.

### Prossimi passi
1. Cesar legge e unisce la pull request di P6. Si chiudono le issue #12, #13 e #36.
2. Chiudere la milestone M2 su GitHub, con il permesso di Cesar.
3. **Milestone 3:** fine-tuning contro il riferimento PanDerm + logistica, calibrazione e "non so", valutazione esterna per registro.

## 2026-12-31 — M3, pacchetto P1: piano del fine-tuning e prova dei tempi
- Cesar ha unito la pull request di P6 (#48) e la Milestone 2 è chiusa. **Milestone 3 divisa in sette pacchetti:** P1 fine-tuning (#15), P2 calibrazione e "non so" (#17), P3 test esterni (#19), P4 America Latina e lesioni acrali (#33), P5 spiegazioni (#18), P6 segmentazione (#16), P7 chiusura. Cesar ha scelto di partire da P1. Nuovo branch `m3-p1-fine-tuning`.
- **Piano scritto e salvato prima di ogni risultato** ([27_piano_M3_P1.md](27_piano_M3_P1.md)): candidati, impostazioni, regola di scelta. Il test ufficiale ISIC 2018 (1.511 immagini, già su disco) serve a confermare; il test di HAM10000 resta chiuso.
- **Codice:** `ml/neo/finetune.py` (ultimi 4 blocchi e LoRA, partenza dalla logistica congelata; `neo-finetune`) e `ml/neo/crop.py` (`neo-crop`). 12 test nuovi; **175 test superati**.
- **Prova del ritaglio sulla lesione:** accuratezza bilanciata +0,014, avanti nell'84% dei rimescolamenti: sotto la soglia del 95%, non entra. AUC maligno +0,011, avanti nel 99,8%: si riprova in P6.
- **Tempi:** PanDerm 0,067 s per immagine con gli ultimi 4 blocchi e 0,122 s con LoRA. Totale stimato 26–31 ore a velocità normale.
- **Intoppi:** DINOv2 con LoRA a gruppi di 32 ha riempito la memoria ed è stato fermato; ora i gruppi sono da 16. Il Risparmio energetico del Mac è attivo con l'alimentatore e raddoppia circa i tempi.
- Issue notate da aggiornare, con il permesso di Cesar: #17 (il test di BCN20000 su Figshare non ha diagnosi) e #19 (cita PH2, manca DDI-2).

### Prossimi passi
1. Cesar decide se spegnere il Risparmio energetico con l'alimentatore e dà l'ok ai calcoli lunghi.
2. Scelta del passo per le due ricette (circa 10–11 ore), poi i modelli finali e il registro di ISIC 2018.
3. A fine pacchetto: riassunto, Word, schede del codice, README, dashboard, pull request.

### 2026-12-31, sera — P1: parte la scelta del passo
- Cesar ha spento il Risparmio energetico con l'alimentatore e ha dato l'ok alla **sola scelta del passo** (ultimi 4 blocchi e LoRA, tre passi ciascuna). Lanciata staccata dall'app, log in `NEO_DATA_DIR/logs/m3p1_search.log`. Circa 68 minuti di addestramento per ogni prova con gli ultimi 4 blocchi, come stimato. I modelli finali aspettano un altro ok.
- **Registro di ISIC 2018:** nuovo `ml/neo/data/isic2018_test.py`, 1.511 immagini, 1.222 lesioni. 4 test nuovi, superati.
- **Correzione:** avevo scritto che ISIC 2018 non ha lesioni in comune con HAM10000 confrontando gli ID, ma i formati sono diversi e il confronto non diceva nulla. Rifatto sulle immagini: nessuna copia.

### 2027-01-01 — P1: risultato della scelta del passo
- Ricerca finita alle 6:28, senza errori: sei prove da 10 epoche in circa 10 ore e mezza. Tabelle in `ml/results/finetune_search_ham10000_panderm_large_{last_blocks,lora}.csv`.
- **Ultimi 4 blocchi:** nessuna epoca migliora la log-loss bilanciata del congelato (0,531). La migliore è 0,595, con il passo più piccolo e una sola epoca.
- **LoRA:** passo 0,0003, 3 epoche. Log-loss 0,502, accuratezza bilanciata 0,833 contro 0,813 del congelato. Dopo la terza epoca impara a memoria.
- È un segnale debole, senza intervallo di confidenza: decidono validazione e ISIC 2018, con la regola già scritta nel [piano](27_piano_M3_P1.md).

### 2027-01-01, pomeriggio — P1: partono i modelli finali
- Cesar ha dato l'ok a **PanDerm e poi DINOv2** con la ricetta migliore.
- **Codice:** nuovo `ml/neo/final_models.py` (`neo-final frozen | train | compare`). Addestra con tre semi, salva solo i pesi cambiati, prevede validazione e ISIC 2018, applica la regola del piano. Il test di HAM10000 non viene mai previsto. 10 test nuovi; **189 test superati**.
- **Modelli congelati** rifatti per avere anche ISIC 2018: in validazione le previsioni di A, B e DINOv2 sono identiche a quelle di M2 (differenza massima 0).
- **DINOv2 con LoRA**, prima misura a macchina libera: 0,167 s per immagine, 10,8 GB.
- Catena lanciata alle 13:26, staccata dall'app: `scripts/m3p1_final.sh` e `logs/m3p1_final.log` in `NEO_DATA_DIR`. Fine stimata verso le 20.

### 2027-01-01, sera — P1: risultati e scelta
- Catena finita alle 19:35 senza errori: nove modelli in circa 6 ore.
- **Scelta secondo la regola: resta PanDerm congelato + logistica.** LoRA è avanti nel 97,8% dei rimescolamenti su ISIC 2018 ma solo nell'85,2% in validazione; serviva il 95% su entrambi. La testa ad attenzione non si conferma (75%).
- LoRA migliora l'AUC maligno su entrambi gli insiemi, ma nella diagnosi più probabile riconosce meno melanomi (da 67,8 a 60,2% su ISIC 2018). Gli ultimi 4 blocchi peggiorano.
- DINOv2 con LoRA migliora molto rispetto a DINOv2 congelato: è il percorso con licenza libera.
- Esito ricontrollato con un calcolo indipendente. Numeri e limiti nel [piano](27_piano_M3_P1.md).

### Prossimi passi
1. Chiudere P1: riassunto, Word, schede del codice, README nelle tre lingue, dashboard, pull request.
2. P2: calibrazione e "non so" sul modello scelto.

### 2027-01-01, notte — P1: chiusura
- Cesar ha chiesto di approfondire **LoRA**, chiudere P1 e andare avanti con P2.
- **Nuova dashboard della M3** (`docs/dashboard/neo_helper_M3.html`, script `tools/build_dashboard_m3.py`), con una scheda che spiega LoRA: schema, cursore del rango, grafico delle epoche, pregi e limiti. Una dashboard per milestone: quelle di M1 e M2 restano come erano alla chiusura ([29_dashboard_M3.md](29_dashboard_M3.md)).
- **Documenti:** riassunto [28_riassunto_M3_P1.md](28_riassunto_M3_P1.md), schede [30_schede_codice_M3.md](30_schede_codice_M3.md), README nelle tre lingue, roadmap.
- **Word nuovi** in `outputs/milestone3/`: `M3_P1_fine_tuning_e_LoRA.docx`, `M3_P1_schede_del_codice.docx`.
- **Due arrotondamenti corretti nel piano:** ultimi 4 blocchi su ISIC 2018 0,727 (non 0,726); vantaggio della testa ad attenzione su ISIC 2018 0,011 (non 0,012). La scelta non cambia.
- **Pull request di P1 aperta:** [#49](https://github.com/Cesar85Hol/neo-helper/pull/49). La unisce Cesar.

### 2027-01-01, notte — P2: piano
- Nuovo branch `m3-p2-calibration`, che parte da quello di P1. Scritto il [piano di P2](31_piano_M3_P2.md) prima di ogni risultato: calibrazione, due soglie con zona "non so", controllo delle immagini insolite. Nessun download e nessun addestramento.
- **In attesa di Cesar:** quota massima di tumori mancati (proposta 5%) e di "non so" (proposta 30%).

## 2027-01-02 — M3, pacchetto P2: calibrazione e "non so"
- Cesar ha unito la pull request di P1 (#49) e ha confermato i limiti di P2: **al massimo il 5% di tumori mancati e il 30% di "non so"**.
- **Codice:** nuovo `ml/neo/calibration.py` (`neo-calibrate`), 12 test nuovi. Salvato prima di vedere i risultati.
- **Tre risposte:** non sospetta sotto 0,13, sospetta sopra 0,73, "non so" in mezzo o se la foto è insolita.
- **Su ISIC 2018, senza ritocchi:** maligne mancate 3,2% [1,2; 5,7], "non so" 23,5%. Obiettivi raggiunti, ma l'intervallo del primo supera il 5%. Ricontrollato con un codice indipendente.
- **Calibrazione:** rimettendo le frequenze vere lo scarto medio del rischio scende dall'8,1 al 3,3%. La temperatura non entra: in validazione guadagna 0,005, serviva 0,01.
- **Foto insolite:** riconosce tutte le foto cliniche ma solo il 32% dei carcinomi squamocellulari. Scatta sul 23–40% delle foto dermoscopiche di altri centri: in P3 i "non so" possono superare il 30%.
- **LoRA** non mostra un vantaggio sui melanomi nemmeno con le soglie.
- **Documenti:** [32_riassunto_M3_P2.md](32_riassunto_M3_P2.md), dashboard M3 con la scheda "Soglie e «non so»", schede, README, Word `M3_P2_calibrazione_e_non_so.docx` e `M3_P2_schede_del_codice.docx`.

### Prossimi passi
1. Push e pull request di P2, con il permesso di Cesar.
2. P3: provare modello e soglie, senza ritoccarli, sul test di HAM10000 e sui test esterni, anche per fototipo.
