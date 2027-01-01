#!/usr/bin/env bash
# Build the Word documents from the Markdown notes: one per literature section
# (docs/papers/) and one per milestone summary.
# Usage: tools/build_word.sh                  → every document, in outputs/letteratura/, outputs/milestone2/ and outputs/milestone3/
#        tools/build_word.sh <file.docx> ...   → only the named documents; the others are left untouched
# Document titles stay in Italian: they are content, not code.
set -euo pipefail
cd "$(dirname "$0")/.."

OUT=outputs/letteratura
mkdir -p "$OUT"
P=docs/papers

# build <output-file> <document-title> <markdown-files...>
ONLY=("$@")
build() {
  local out="$1" title="$2"; shift 2
  if [ ${#ONLY[@]} -gt 0 ] && [[ ! " ${ONLY[*]} " == *" $out "* ]]; then
    return 0
  fi
  pandoc "$@" \
    --from gfm --to docx \
    --metadata title="$title" \
    --metadata subtitle="${SUBTITLE:-Neo Helper — riassunti di letteratura}" \
    --metadata date="$(date +%d/%m/%Y)" \
    --metadata lang=it-IT --metadata toc-title="Indice" \
    --toc --toc-depth=2 \
    --resource-path="$P" \
    -o "$OUT/$out"
  echo "✓ $OUT/$out"
}

build "S1_background_clinico.docx" "§1 — Background clinico" \
  "$P/00_background_clinico.md"

build "S2_paper_fondativi.docx" "§2 — Paper fondativi del deep learning in dermatologia" \
  "$P/S2_introduzione.md" \
  "$P/2017_esteva_dermatologist-level.md" \
  "$P/2018_haenssle_man-against-machine.md" \
  "$P/2018_tschandl_ham10000.md" \
  "$P/2019_brinker_136-of-157.md" \
  "$P/2019_tschandl_human-vs-machine-isic2018.md" \
  "$P/2020_tschandl_human-computer-collaboration.md"

build "S3_foundation_model.docx" "§3 — Foundation model e LLM multimodali in dermatologia" \
  "$P/S3_introduzione.md" \
  "$P/2024_kim_monet.md" \
  "$P/2025_yan_panderm.md" \
  "$P/2026_anriot_limits-realistic-settings.md" \
  "$P/2024_zhou_skingpt4.md" \
  "$P/2026_bhagwat_mllm-fitzpatrick.md"

build "S4_bias_e_fairness.docx" "§4 — Bias, equità e shortcut learning" \
  "$P/S4_introduzione.md" \
  "$P/2019_winkler_surgical-markings.md" \
  "$P/2021_groh_fitzpatrick17k.md" \
  "$P/2022_daneshjou_ddi.md" \
  "$P/2022_daneshjou_clear-derm.md"

build "S5_spiegabilita_e_incertezza.docx" "§5 — Spiegabilità, incertezza e collaborazione uomo-AI" \
  "$P/S5_introduzione.md" \
  "$P/2017_selvaraju_gradcam.md" \
  "$P/2018_adebayo_sanity-checks.md" \
  "$P/2020_koh_concept-bottleneck.md" \
  "$P/2019_tschandl_cbir.md" \
  "$P/2024_chanda_xai-dermatologist.md" \
  "$P/2021_angelopoulos_conformal.md" \
  "$P/2024_krakowski_human-ai-meta.md"

build "S6_agenti_e_mcp.docx" "§6 — Agenti, sistemi multi-agente e MCP" \
  "$P/S6_introduzione.md" \
  "$P/2024_anthropic_building-agents.md" \
  "$P/2025_anthropic_multi-agent-research.md" \
  "$P/2024_mcp_specification.md" \
  "$P/2025_tu_amie.md" \
  "$P/2024_kim_mdagents.md" \
  "$P/2026_liu_dermagent.md" \
  "$P/2026_vatsal_agentic-taxonomy.md"

build "S7_challenge_isic.docx" "§7 — Le challenge ISIC dal 2016 al 2024" \
  "$P/S7_introduzione.md" \
  "$P/2019_codella_isic2018.md" \
  "$P/2022_combalia_isic2019.md" \
  "$P/2024_hernandez-perez_bcn20000.md" \
  "$P/2021_rotemberg_isic2020.md" \
  "$P/2020_ha_isic2020-winner.md" \
  "$P/2024_kurtansky_isic2020-context.md" \
  "$P/2025_kurtansky_isic2024.md"

build "S8_prodotti_e_regolatorio.docx" "§8 — Prodotti sul mercato e regole" \
  "$P/S8_introduzione.md" \
  "$P/2020_freeman_smartphone-apps.md" \
  "$P/2024_wongvibulsin_ai-apps.md" \
  "$P/2023_jaklitsch_dermasensor.md" \
  "$P/2024_marsden_derm.md" \
  "$P/2022_malvehy_mdr-dermatology.md" \
  "$P/2026_vankolfschooten_ai-act.md"

build "S9_domande_e_verifiche.docx" "§9 — Domande di ricerca, verifiche e pelli non chiare" \
  docs/07_domande_di_ricerca.md \
  docs/09_pelli_non_chiare.md \
  docs/06_verifiche_M1.md

# --- Milestone 2: summaries (output in outputs/milestone2/) ---
# From package P4 on, each package has its own file named M<milestone>_P<package>_<topic>.docx,
# so the files sort in order and are not confused with one another. From P4b on, every step of a
# package (P4b, P4c, ...) and every in-depth guide gets a new file instead of updating an old one:
# rebuild only the new file (tools/build_word.sh <file.docx>).
OUT=outputs/milestone2
SUBTITLE="Neo Helper — riassunti di milestone"
mkdir -p "$OUT"
P=docs

build "M2_parte1_ambiente_dati_EDA.docx" "Milestone 2, prima parte — ambiente, dati ed EDA" \
  docs/12_riassunto_M2_parte1.md \
  docs/11_eda_ham10000.md

build "M2_schede_del_codice.docx" "Milestone 2 — schede del codice" \
  docs/14_schede_codice_M2.md

build "M2_P4_baseline_congelate.docx" "Milestone 2, pacchetto 4 — baseline con backbone congelati" \
  docs/15_riassunto_M2_P4.md

build "M2_P4b_panderm_in_timm.docx" "Milestone 2, pacchetto 4b — come abbiamo messo PanDerm dentro timm" \
  docs/16_panderm_in_timm.md

build "M2_P4d_piano_teste.docx" "Milestone 2, pacchetto 4d — oltre la testa lineare (piano)" \
  docs/17_piano_P4d_teste.md

build "M2_P4d_teste_risultati.docx" "Milestone 2, pacchetto 4d — oltre la testa lineare (risultati)" \
  docs/18_riassunto_M2_P4d.md

build "M2_P4d_schede_del_codice.docx" "Milestone 2 — schede del codice (aggiornate a P4d)" \
  docs/14_schede_codice_M2.md

build "M2_P4c_derm_foundation_tabpfn.docx" "Milestone 2, pacchetto 4c — Derm Foundation e TabPFN-2.5" \
  docs/19_riassunto_M2_P4c.md

build "M2_P4c_schede_del_codice.docx" "Milestone 2 — schede del codice (aggiornate a P4c)" \
  docs/14_schede_codice_M2.md

build "M2_P4_chiusura.docx" "Milestone 2, pacchetto 4 — chiusura: baseline congelate e tempi su CPU" \
  docs/20_chiusura_M2_P4.md

build "M2_P4_schede_del_codice_finali.docx" "Milestone 2 — schede del codice (fine di P4)" \
  docs/14_schede_codice_M2.md

build "M2_P5a_ddi_derm7pt.docx" "Milestone 2, pacchetto 5a — DDI e Derm7pt nel registro" \
  docs/21_riassunto_M2_P5a.md

build "M2_P5a_schede_del_codice.docx" "Milestone 2 — schede del codice (aggiornate a P5a)" \
  docs/14_schede_codice_M2.md

build "M2_P5b_collezioni_isic.docx" "Milestone 2, pacchetto 5b — sei collezioni ISIC nel registro" \
  docs/22_riassunto_M2_P5b.md

build "M2_P5b_schede_del_codice.docx" "Milestone 2 — schede del codice (aggiornate a P5b)" \
  docs/14_schede_codice_M2.md

build "M2_P5c_bcn20000.docx" "Milestone 2, pacchetto 5c — BCN20000 nel registro" \
  docs/23_riassunto_M2_P5c.md

build "M2_P5c_schede_del_codice.docx" "Milestone 2 — schede del codice (aggiornate a P5c)" \
  docs/14_schede_codice_M2.md

build "M2_P5d_ddi2.docx" "Milestone 2, pacchetto 5d — DDI-2 nel registro, PH2 in sospeso" \
  docs/24_riassunto_M2_P5d.md

build "M2_P5d_schede_del_codice.docx" "Milestone 2 — schede del codice (aggiornate a P5d)" \
  docs/14_schede_codice_M2.md

build "M2_P6_chiusura_M2.docx" "Milestone 2, pacchetto 6 — come siamo usciti dalla M2" \
  docs/26_chiusura_M2.md

build "M2_P6_data_card.docx" "Milestone 2, pacchetto 6 — data card dei registri" \
  docs/25_data_card_M2.md

build "M2_P6_schede_del_codice.docx" "Milestone 2 — schede del codice (finali della M2)" \
  docs/14_schede_codice_M2.md

# --- Milestone 3: summaries (output in outputs/milestone3/) ---
OUT=outputs/milestone3
mkdir -p "$OUT"

build "M3_P1_fine_tuning_e_LoRA.docx" "Milestone 3, pacchetto 1 — fine-tuning, LoRA e scelta del modello" \
  docs/28_riassunto_M3_P1.md

build "M3_P1_schede_del_codice.docx" "Milestone 3 — schede del codice (aggiornate a P1)" \
  docs/30_schede_codice_M3.md

build "M3_P2_calibrazione_e_non_so.docx" "Milestone 3, pacchetto 2 — calibrazione, soglie e non so" \
  docs/32_riassunto_M3_P2.md

build "M3_P2_schede_del_codice.docx" "Milestone 3 — schede del codice (aggiornate a P2)" \
  docs/30_schede_codice_M3.md
