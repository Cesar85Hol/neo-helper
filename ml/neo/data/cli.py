"""Command line for datasets: ``neo-data``.

    neo-data list                         # datasets in the catalogue and what is on disk
    neo-data download ham10000            # dry run: show files and sizes, download nothing
    neo-data download ham10000 --yes      # really download
    neo-data isic hiba bald               # ISIC Archive collections: dry run (P5b)
    neo-data isic all --yes               # download every pinned ISIC collection
    neo-data registry ham10000            # extract the images and build the data registry
    neo-data duplicates ham10000          # look for duplicate images
    neo-data split ham10000               # create the train / validation / test split by lesion
    neo-data artifacts ham10000           # score image artifacts (MONET concepts, dark corners)
    neo-data embed ham10000               # image vectors of every frozen backbone, saved once
    neo-data tokens ham10000 --backbones panderm_large --keep-tokens   # P4d: patch tokens too
    neo-data datacard                     # data card of every registry (P6)

Downloads are a dry run unless ``--yes`` is given.
"""

from __future__ import annotations

import argparse
from functools import partial

import pandas as pd

from neo import paths
from neo.data import (
    artifacts,
    bcn20000,
    datacard,
    ddi,
    ddi2,
    derm7pt,
    duplicates,
    ham10000,
    isic,
    isic2018_test,
    registry,
    split,
)
from neo.data.download import download_file, free_space, human_size, is_complete
from neo.data.sources import SOURCES, get_source

# Datasets that have a converter to the common registry.
REGISTRY_BUILDERS = {
    ham10000.KEY: ham10000.build_registry,
    ddi.KEY: ddi.build_registry,  # package P5a: external test, clinical photos, all skin types
    derm7pt.KEY: derm7pt.build_registry,  # package P5a: external test, clinical + dermoscopic
    bcn20000.KEY: bcn20000.build_registry,  # package P5c: external test, dermoscopic, Barcelona
    ddi2.KEY: ddi2.build_registry,  # package P5d: external test, clinical photos, Asian patients
    isic2018_test.KEY: isic2018_test.build_registry,  # package M3-P1: confirms the model choice
    # package P5b: ISIC Archive collections, one registry each
    **{key: partial(isic.build_registry, key) for key in isic.COLLECTIONS},
}


def cmd_list(_: argparse.Namespace) -> int:
    print(f"Data folder: {paths.data_dir()}")
    for source in SOURCES.values():
        folder = paths.subdir(source.folder) / source.key
        print(f"\n{source.key}: {source.title}")
        print(f"  licence {source.license}; DOI {source.doi}; {source.version}")
        for group in source.groups():
            files = source.select([group])
            present = sum(1 for f in files if (folder / f.name).is_file())
            size = human_size(sum(f.size for f in files))
            print(f"  group '{group}': {len(files)} file(s), {size}, {present} on disk")
    return 0


def cmd_download(args: argparse.Namespace) -> int:
    source = get_source(args.dataset)
    groups = args.groups.split(",") if args.groups else None
    files = source.select(groups)
    folder = paths.subdir(source.folder) / source.key

    print(f"{source.title}")
    print(f"Licence:     {source.license} ({source.license_url})")
    print(f"Source:      {source.landing_page} — {source.version}")
    print(f"Destination: {folder}")
    print("Files:")
    to_fetch = 0
    for remote in files:
        done = is_complete(remote, folder)
        to_fetch += 0 if done else remote.size
        status = "on disk, checksum OK" if done else "to download"
        print(f"  {human_size(remote.size):>10}  {remote.name}  [{status}]")
    print(f"To download: {human_size(to_fetch)}; free disk space: {human_size(free_space(folder))}")
    other = [g for g in source.groups() if g not in (groups or ["core"])]
    if other:
        print(f"Other groups not selected (use --groups): {', '.join(other)}")

    if to_fetch == 0:
        print("Nothing to download.")
        return 0
    if not args.yes:
        print("Dry run: nothing was downloaded. Add --yes to download.")
        return 0
    if to_fetch > free_space(folder):
        print("Not enough free disk space.")
        return 1
    for remote in files:
        download_file(remote, folder)
    print("Done.")
    return 0


def cmd_registry(args: argparse.Namespace) -> int:
    if args.dataset not in REGISTRY_BUILDERS:
        print(f"No registry converter for '{args.dataset}'. Available: {sorted(REGISTRY_BUILDERS)}")
        return 1
    path = REGISTRY_BUILDERS[args.dataset]()
    frame = registry.load(args.dataset)
    print(f"Registry written: {path}")
    print(f"{len(frame)} images, {frame['lesion_id'].nunique()} lesions")
    print(frame["diagnosis"].value_counts().to_string())
    return 0


def cmd_duplicates(args: argparse.Namespace) -> int:
    frame = registry.load(args.dataset)
    print(f"Comparing {len(frame)} images (threshold {args.threshold} grey levels)...")
    pairs = duplicates.find_pairs(frame, threshold=args.threshold)
    counts = duplicates.summarise(pairs)
    print(f"Duplicate pairs found:              {counts['pairs']}")
    print(f"  identical files (same checksum):  {counts['exact']}")
    print(f"  inside the same lesion:           {counts['same_lesion']}")
    print(f"  linking two different lesions:    {counts['across_lesions']}")
    print(f"  linking two different diagnoses:  {counts['across_diagnoses']}")
    path = paths.subdir("registry", create=True) / f"{args.dataset}_duplicates.csv"
    pairs.to_csv(path, index=False)
    print(f"Pairs written: {path}")
    if counts["across_lesions"]:
        print("WARNING: pairs across lesions can leak between training and test.")
    return 0


def cmd_split(args: argparse.Namespace) -> int:
    frame = registry.load(args.dataset)
    path = split.split_path(args.dataset)
    if path.exists() and not args.overwrite:
        print(f"Split already published, not changed: {path}")
        parts = split.load(args.dataset)
        split.check(parts, frame)
    else:
        parts = split.split_by_lesion(frame)
        path = split.save(parts, args.dataset, overwrite=args.overwrite)
        print(f"Split written: {path} (seed {split.DEFAULT_SEED})")
    print("Checks passed: every image once, no lesion in two parts, all classes in every part.")
    print(split.summary(parts, frame).to_string())
    return 0


def cmd_artifacts(args: argparse.Namespace) -> int:
    # Imported here: loading the model libraries is slow and other commands do not need them.
    from neo import concepts

    frame = registry.load(args.dataset)
    root = paths.data_dir()
    print(f"Measuring dark corners on {len(frame)} images...")
    scores = frame[["uid"]].copy()
    scores["dark_corners_pixels"] = artifacts.dark_corner_shares([root / f for f in frame["file"]])
    print("Scoring MONET concepts (image vectors are computed once, then read from disk)...")
    model, processor, device = concepts.load_monet(args.device)
    vectors = concepts.cached_image_vectors(frame, args.dataset, model, processor, device)
    monet = concepts.score_concepts(vectors, concepts.ARTIFACTS, model, processor, device)
    scores = pd.concat([scores, monet], axis=1)
    path = paths.subdir("registry", create=True) / f"{args.dataset}_artifact_scores.csv"
    scores.to_csv(path, index=False)
    dark = scores["dark_corners_pixels"] > artifacts.DEFAULT_THRESHOLD
    print(f"Scores written: {path}")
    print(f"Images with dark corners: {int(dark.sum())} ({dark.mean():.1%})")
    print("MONET scores rank images; check each concept by eye before using a threshold.")
    return 0


def cmd_embed(args: argparse.Namespace) -> int:
    # Imported here: loading the model libraries is slow and other commands do not need them.
    import time

    from neo import backbones

    frame = registry.load(args.dataset)
    keys = args.backbones.split(",") if args.backbones else sorted(backbones.BACKBONES)
    for key in keys:
        backbones.get_backbone(key)  # fail early on a wrong name
    for key in keys:
        vectors_path, _ = backbones.vectors_paths(key, args.dataset)
        print(f"{key}: {len(frame)} images -> {vectors_path}")
        start = time.perf_counter()
        vectors = backbones.cached_vectors(key, frame, args.dataset, args.device, progress=True)
        seconds = time.perf_counter() - start
        print(f"  vectors {vectors.shape[0]} x {vectors.shape[1]} in {seconds:.0f} s")
    return 0


def cmd_tokens(args: argparse.Namespace) -> int:
    import time

    from neo import backbones

    frame = registry.load(args.dataset)
    keys = args.backbones.split(",")
    for key in keys:
        if backbones.get_backbone(key).family != "vit":
            raise SystemExit(f"{key} is not a vision transformer: it has no patch tokens.")
    for key in keys:
        files = backbones.tokens_paths(key, args.dataset)
        print(f"{key}: {len(frame)} images -> {files['summary'].name}", end="")
        print(f" and {files['tokens'].name}" if args.keep_tokens else "")
        start = time.perf_counter()
        summary = backbones.cached_tokens(
            key, frame, args.dataset, args.device, keep_tokens=args.keep_tokens, progress=True
        )
        seconds = time.perf_counter() - start
        print(
            f"  class token + patch mean {summary.shape[0]} x {summary.shape[1]} in {seconds:.0f} s"
        )
    return 0


def cmd_datacard(_: argparse.Namespace) -> int:
    cards = datacard.build()
    with pd.option_context("display.width", 200, "display.max_columns", None):
        print(datacard.overview(cards).to_string(index=False))
    full, table = datacard.save(cards)
    print(f"\n{len(cards)} registries, {sum(c['images'] for c in cards)} images")
    print(f"Data card written: {full}")
    print(f"Overview written:  {table}")
    return 0


def cmd_isic(args: argparse.Namespace) -> int:
    keys = sorted(isic.COLLECTIONS) if "all" in args.collections else args.collections
    return isic.run(keys, args.yes)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="neo-data", description="Datasets of Neo Helper.")
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("list", help="Show the catalogue and what is on disk.").set_defaults(
        run=cmd_list
    )

    download = commands.add_parser("download", help="Download a dataset (dry run by default).")
    download.add_argument("dataset", choices=sorted(SOURCES))
    download.add_argument("--groups", help="Comma-separated file groups (default: core).")
    download.add_argument("--yes", action="store_true", help="Really download.")
    download.set_defaults(run=cmd_download)

    isic_cmd = commands.add_parser(
        "isic", help="Download ISIC Archive collections (dry run by default)."
    )
    isic_cmd.add_argument("collections", nargs="+", choices=[*sorted(isic.COLLECTIONS), "all"])
    isic_cmd.add_argument("--yes", action="store_true", help="Really download.")
    isic_cmd.set_defaults(run=cmd_isic)

    build = commands.add_parser("registry", help="Extract images and build the data registry.")
    build.add_argument("dataset", choices=sorted(REGISTRY_BUILDERS))
    build.set_defaults(run=cmd_registry)

    dup = commands.add_parser("duplicates", help="Look for duplicate images in a registry.")
    dup.add_argument("dataset", choices=sorted(REGISTRY_BUILDERS))
    dup.add_argument("--threshold", type=float, default=duplicates.DEFAULT_THRESHOLD)
    dup.set_defaults(run=cmd_duplicates)

    parts = commands.add_parser("split", help="Create or check the split by lesion.")
    parts.add_argument("dataset", choices=sorted(REGISTRY_BUILDERS))
    parts.add_argument("--overwrite", action="store_true", help="Replace a published split.")
    parts.set_defaults(run=cmd_split)

    audit = commands.add_parser("artifacts", help="Score image artifacts in a registry.")
    audit.add_argument("dataset", choices=sorted(REGISTRY_BUILDERS))
    audit.add_argument("--device", default="auto", help="auto, cpu, mps or cuda.")
    audit.set_defaults(run=cmd_artifacts)

    embed = commands.add_parser("embed", help="Compute the image vectors of the backbones.")
    embed.add_argument("dataset", choices=sorted(REGISTRY_BUILDERS))
    embed.add_argument("--backbones", help="Comma-separated backbone keys (default: all).")
    embed.add_argument("--device", default="auto", help="auto, cpu, mps or cuda.")
    embed.set_defaults(run=cmd_embed)

    tokens = commands.add_parser(
        "tokens", help="Class token + patch mean of vision transformers (optionally all tokens)."
    )
    tokens.add_argument("dataset", choices=sorted(REGISTRY_BUILDERS))
    tokens.add_argument("--backbones", required=True, help="Comma-separated ViT backbone keys.")
    tokens.add_argument("--device", default="auto", help="auto, cpu, mps or cuda.")
    tokens.add_argument(
        "--keep-tokens",
        action="store_true",
        help="Also save every token (float16, ~4 GB per ViT-L).",
    )
    tokens.set_defaults(run=cmd_tokens)

    commands.add_parser(
        "datacard", help="Count what every registry contains (images, phototypes, sites, licences)."
    ).set_defaults(run=cmd_datacard)

    args = parser.parse_args(argv)
    return args.run(args)


if __name__ == "__main__":
    raise SystemExit(main())
