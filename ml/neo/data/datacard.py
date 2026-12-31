"""Data card: what every registry contains, counted from the registry itself.

A data card (Gebru et al. 2021, "Datasheets for datasets") says who and what
is in a dataset before anyone trusts a result on it: how many images, lesions
and patients, which diagnoses and how they were confirmed, which skin
phototypes, body sites, centres and countries, and under which licence.

Every number here is counted from the common registry (``neo/data/registry.py``),
so the card always matches the data on disk. Missing values are counted as
"unknown" and never guessed: a registry without phototypes shows 100% unknown.

    neo-data datacard        # print the overview, write data_card.json and data_card.csv
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from neo import paths
from neo.data import registry

UNKNOWN = "unknown"
# Body sites beyond this number are summed into one "other sites" entry.
TOP_SITES = 8


def counts(series: pd.Series) -> dict[str, int]:
    """Value counts with missing values as 'unknown', largest first."""
    values = series.astype("string").fillna(UNKNOWN).str.strip().replace("", UNKNOWN)
    return {str(k): int(v) for k, v in values.value_counts().items()}


def phototype_order(value: str) -> tuple[int, str]:
    """Sort key for phototypes: 1, 1-2, 2, ..., 6, then 'unknown'."""
    return (int(value[0]), value) if value[:1].isdigit() else (99, value)


def fitzpatrick_counts(series: pd.Series) -> dict[str, int]:
    found = counts(series)
    return {key: found[key] for key in sorted(found, key=phototype_order)}


def site_counts(series: pd.Series, top: int = TOP_SITES) -> dict[str, int]:
    """The ``top`` most common sites, the rest summed as 'other sites'; 'unknown' last."""
    found = counts(series.astype("string").str.lower())
    unknown = found.pop(UNKNOWN, 0)
    kept = dict(list(found.items())[:top])
    rest = sum(found.values()) - sum(kept.values())
    if rest:
        kept["other sites"] = rest
    if unknown:
        kept[UNKNOWN] = unknown
    return kept


def age_summary(series: pd.Series) -> dict[str, float | int | None]:
    ages = pd.to_numeric(series, errors="coerce")
    known = ages.dropna()
    return {
        "median": float(known.median()) if len(known) else None,
        "min": float(known.min()) if len(known) else None,
        "max": float(known.max()) if len(known) else None,
        "missing": int(ages.isna().sum()),
    }


def share(part: int, whole: int) -> float:
    return round(part / whole, 4) if whole else 0.0


def describe(frame: pd.DataFrame) -> dict:
    """The data card of one registry (all rows must share one 'source')."""
    sources = frame["source"].dropna().unique()
    if len(sources) != 1:
        raise ValueError(f"describe() needs one registry, got sources {sorted(sources)}")
    images = len(frame)
    patients = frame["patient_id"].dropna()
    malignant = int(frame["malignant"].astype("boolean").fillna(False).sum())
    histology = int((frame["label_source"] == "histology").sum())
    phototype_known = int(frame["fitzpatrick"].notna().sum())
    return {
        "source": str(sources[0]),
        "images": images,
        "lesions": int(frame["lesion_id"].nunique()),
        # None when the source gives no patient identifier at all.
        "patients": int(patients.nunique()) if len(patients) else None,
        "malignant": malignant,
        "malignant_share": share(malignant, images),
        "histology_share": share(histology, images),
        "phototype_share": share(phototype_known, images),
        "ethnicity_recorded": int(frame["ethnicity_self_reported"].notna().sum()),
        "modality": counts(frame["modality"]),
        "diagnosis": counts(frame["diagnosis"]),
        "label_source": counts(frame["label_source"]),
        "fitzpatrick": fitzpatrick_counts(frame["fitzpatrick"]),
        "fitzpatrick_method": counts(frame["fitzpatrick_method"]),
        "sex": counts(frame["sex"]),
        "age": age_summary(frame["age"]),
        "site": site_counts(frame["site"]),
        "centre": counts(frame["centre"]),
        "country": counts(frame["country"]),
        "license": counts(frame["license"]),
        "license_url": sorted(frame["license_url"].dropna().unique().tolist()),
        "source_doi": sorted(frame["source_doi"].dropna().unique().tolist()),
    }


def build(frame: pd.DataFrame | None = None) -> list[dict]:
    """Data cards of every registry, largest first. Loads all registries when ``frame`` is None."""
    frame = registry.load() if frame is None else frame
    cards = [describe(part) for _, part in frame.groupby("source", sort=False)]
    return sorted(cards, key=lambda card: card["images"], reverse=True)


def overview(cards: list[dict]) -> pd.DataFrame:
    """One row per registry: the numbers to compare datasets at a glance."""
    rows = []
    for card in cards:
        rows.append(
            {
                "source": card["source"],
                "images": card["images"],
                "lesions": card["lesions"],
                "patients": card["patients"],
                "modality": ", ".join(card["modality"]),
                "malignant_%": round(100 * card["malignant_share"], 1),
                "histology_%": round(100 * card["histology_share"], 1),
                "phototype_%": round(100 * card["phototype_share"], 1),
                "countries": ", ".join(k for k in card["country"] if k != UNKNOWN) or UNKNOWN,
                "license": "; ".join(card["license"]),
            }
        )
    table = pd.DataFrame(rows)
    table["patients"] = table["patients"].astype("Int64")
    return table


def save(cards: list[dict]) -> tuple[Path, Path]:
    """Write the full cards (JSON) and the overview (CSV) next to the registries."""
    folder = paths.subdir("registry", create=True)
    full = folder / "data_card.json"
    full.write_text(json.dumps(cards, indent=1, ensure_ascii=False))
    table = folder / "data_card.csv"
    overview(cards).to_csv(table, index=False)
    return full, table
