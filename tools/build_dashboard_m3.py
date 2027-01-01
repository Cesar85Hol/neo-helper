"""Collect the facts of milestone 3 and write them into the M3 dashboard.

There is one dashboard per milestone. This one (docs/dashboard/neo_helper_M3.html)
holds texts written by hand in Italian, English and Spanish, plus the facts this
script collects: modules and tests added in milestone 3, test results, weights
trained by each fine-tuning recipe, result tables, commits. Only the part between
the FACTS markers is replaced. Run it at the end of every work package:

    UV_PROJECT_ENVIRONMENT="$HOME/.venvs/neo-helper-ml" \\
        uv run --project ml python tools/build_dashboard_m3.py

It runs the whole test suite. New files must be known to git (``git add``) to be
counted as part of the milestone.
"""

from __future__ import annotations

import json
import subprocess
from datetime import datetime

import pandas as pd
from build_dashboard_m2 import (
    END,
    ROOT,
    START,
    collect_code,
    collect_git,
    collect_tests,
)
from neo import backbones, final_models, finetune

DASHBOARD = ROOT / "docs" / "dashboard" / "neo_helper_M3.html"
RESULTS = ROOT / "ml" / "results"
M2_END = "a6e439e"  # merge of the last pull request of milestone 2
METRICS = ("balanced_accuracy", "malignant_auc", "balanced_log_loss")


def added_files() -> set[str]:
    """Code and test files that did not exist at the end of milestone 2."""
    command = [
        "git",
        "diff",
        "--name-only",
        "--diff-filter=A",
        M2_END,
        "--",
        "ml/neo",
        "ml/tests",
    ]
    run = subprocess.run(command, cwd=ROOT, check=True, capture_output=True, text=True)
    return set(run.stdout.split())


def collect_recipes() -> dict:
    """Weights trained by each recipe, counted on PanDerm's architecture (random weights)."""
    facts = {}
    for recipe in finetune.RECIPES:
        model = backbones.build("panderm_large", pretrained=False)
        facts["backbone_weights"] = sum(p.numel() for p in model.parameters())
        facts["blocks"] = len(model.blocks)
        layer = model.blocks[0].attn.qkv
        facts["layer_in"], facts["layer_out"] = layer.in_features, layer.out_features
        finetune.apply_recipe(model, recipe)
        facts[recipe] = sum(p.numel() for p in model.parameters() if p.requires_grad)
    facts["rank"] = finetune.LORA_RANK
    facts["learning_rate"], facts["epochs"] = final_models.CHOSEN["lora"]
    return facts


def collect_search() -> list[dict]:
    """Held-out loss of LoRA after every epoch, for each learning rate."""
    table = pd.read_csv(RESULTS / "finetune_search_ham10000_panderm_large_lora.csv")
    columns = ["learning_rate", "epoch", "balanced_log_loss", "balanced_accuracy"]
    return table[columns].round(4).to_dict(orient="records")


def collect_results() -> dict:
    metrics = pd.read_csv(RESULTS / "final_models_metrics.csv")
    paired = pd.read_csv(RESULTS / "final_models_paired.csv")
    metrics = metrics[metrics["metric"].isin(METRICS)].astype(object)
    paired = paired[paired["metric"] == "balanced_accuracy"]
    return {
        "metrics": metrics.where(metrics.notna(), None).to_dict(orient="records"),
        "paired": paired.to_dict(orient="records"),
        "choice": json.loads((RESULTS / "final_models_choice.json").read_text()),
    }


def collect_answers() -> dict:
    """Package P2: answers, calibration, sets of diagnoses, unusual images."""
    answers = pd.read_csv(RESULTS / "calibration_answers.csv")
    curves = pd.read_csv(RESULTS / "calibration_curves.csv")
    return {
        "answers": answers.round(8).to_dict(orient="records"),
        "quality": pd.read_csv(RESULTS / "calibration_quality.csv")
        .round(8)
        .to_dict("records"),
        "curves": curves.round(8).to_dict(orient="records"),
        "sets": pd.read_csv(RESULTS / "calibration_sets.csv")
        .round(8)
        .to_dict("records"),
        "unseen": pd.read_csv(RESULTS / "calibration_unseen.csv")
        .round(8)
        .to_dict("records"),
        "summary": json.loads((RESULTS / "calibration_summary.json").read_text()),
    }


def main() -> int:
    code, new = collect_code(), added_files()
    tests = collect_tests(set(code["known"]))
    tests["files"] = {n: f for n, f in tests["files"].items() if f["file"] in new}
    facts = {
        "generated": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "modules": [m for m in code["modules"] if m["file"] in new],
        "tests": tests,
        "git": collect_git("M3"),
        "recipes": collect_recipes(),
        "search": collect_search(),
        "results": collect_results(),
        "p2": collect_answers(),
    }
    payload = json.dumps(facts, ensure_ascii=False, separators=(",", ":"), default=str)
    html = DASHBOARD.read_text()
    if START not in html or END not in html:
        raise SystemExit(f"Markers {START} and {END} not found in {DASHBOARD}")
    before, rest = html.split(START, 1)
    after = rest.split(END, 1)[1]
    safe = payload.replace("</", "<\\/")
    DASHBOARD.write_text(f"{before}{START}{safe}{END}{after}")
    print(f"Dashboard updated: {DASHBOARD.relative_to(ROOT)}")
    print(f"  new modules: {len(facts['modules'])}, tests: {tests['totals']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
