"""Stage a lossless ARC 1.x to 2.0 article metadata conversion.

Default: read-only preview. --apply is explicit and refuses partial or
ambiguous conversion. Remove old inputs only after consumer migration.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from article_metadata import (
    NAME, DOCUMENT_FIELDS, LEGACY_FILES, assemble, document, dumps, load_article,
    paper_record, parse, read_text, study_record, validate,
)


def prepare(folder: Path, v2_record: dict | None = None, *, compare_existing: bool = False) -> tuple[dict, list[Path]]:
    if not folder.is_dir() or any(part.is_symlink() for part in (folder, *folder.parents)):
        raise ValueError("Unsafe article directory")
    if ((folder / NAME).exists() or (folder / NAME).is_symlink()) and not compare_existing:
        raise ValueError("article.yaml already exists; refusing to overwrite")
    paper_path, study_path = folder / "paper.json", folder / "study.yaml"
    paper = parse(read_text(paper_path)) if paper_path.exists() else v2_record
    if not isinstance(paper, dict):
        raise ValueError("Missing canonical paper record")
    raw_study = read_text(study_path)
    study = parse(raw_study)
    # Preserve YAML comments as source provenance; no raw duplicate of the data.
    provenance = "\n".join(line for line in raw_study.splitlines()
                           if line.lstrip().startswith("#"))
    documents = {}
    for name in DOCUMENT_FIELDS:
        path = folder / name
        if path.exists() or path.is_symlink():
            documents[name] = read_text(path)
        elif name not in {"TODO.md", "RESULTS_PLAN.md"}:
            raise ValueError(f"Missing legacy document: {name}")
    # Resolve a one-line legacy pointer as an explicit reference, not a copied file.
    # A pointer to an absorbed document is rewritten to the corresponding section.
    old_plan = documents["ROADMAP.md"].strip()
    if old_plan.startswith("Plan:"):
        import re
        match = re.fullmatch(r"Plan: \[[^\]\n]+\]\(([^()\n]+)\)", old_plan)
        if not match:
            raise ValueError("Invalid legacy roadmap pointer")
        target = Path(match.group(1))
        if target.is_absolute() or ".." in target.parts or target == Path("ROADMAP.md"):
            raise ValueError("Unsafe legacy roadmap pointer")
        for part in (folder / target, *(folder / target).parents):
            if part == folder:
                break
            if part.is_symlink():
                raise ValueError("Unsafe legacy roadmap pointer")
        target_text = read_text(folder / target)
        if not target_text.strip() or target_text.strip().startswith("Plan:"):
            raise ValueError("Empty or chained roadmap pointer")
        if target.as_posix() in DOCUMENT_FIELDS:
            # Retain exact plan content once, under its original field;
            # keep the alias in the plan as a section reference.
            destination = ".".join(DOCUMENT_FIELDS[target.as_posix()])
            documents["ROADMAP.md"] = f"Plan: article.yaml section {destination}\n"
    record = dict(paper)
    previous = record.get("study_plan")
    if isinstance(previous, str) and Path(previous).name in LEGACY_FILES:
        record["study_plan"] = str(Path(previous).with_name(NAME).as_posix())
    data = assemble(record, study, documents, study_provenance=provenance)
    validate(data, folder.name)
    # Verify the serialized JSON-compatible YAML, not merely in-memory structure.
    restored = parse(dumps(data))
    validate(restored, folder.name)
    if compare_existing and load_article(folder) != restored:
        raise ValueError("Legacy and article.yaml differ; reconcile before removing old files")
    if paper_record(restored) != record or study_record(restored) != study:
        raise ValueError("Structured metadata round-trip mismatch")
    for name, value in documents.items():
        if document(restored, name) != value:
            raise ValueError(f"Document round-trip mismatch: {name}")
    paths = [folder / name for name in LEGACY_FILES if (folder / name).exists()]
    return restored, paths


def apply(folder: Path, data: dict, paths: list[Path], remove: bool) -> None:
    target = folder / NAME
    # Exclusive creation; old sources remain until successful read-back.
    if target.exists():
        if load_article(folder) != data:
            raise ValueError("Existing article differs")
    else:
        with target.open("x", encoding="utf-8", newline="") as stream:
            stream.write(dumps(data))
        try:
            if load_article(folder) != data:
                raise ValueError("Written metadata mismatch")
        except Exception:
            target.unlink()
            raise
    if remove:
        for path in paths:
            path.unlink()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--remove-legacy", action="store_true",
                        help="Remove verified legacy inputs only after readers are migrated")
    args = parser.parse_args()
    if args.remove_legacy and not args.apply:
        parser.error("--remove-legacy requires --apply")
    root = args.root.resolve()
    folders = sorted(set(root.glob("manuscripts/MSC-*")) | set(root.glob("papers/*/MSC-*")))
    registry = {}
    schema = json.loads((root / "program.json").read_text()).get("schema_version") if (root / "program.json").is_file() else None
    if schema in (2, 3):
        candidates_registry = [root / rel for rel in
                               ("config/papers-v2.json", "docs/metadata/papers.json", "portfolio/papers.json")
                               if (root / rel).is_file()]
        if len(candidates_registry) > 1:
            raise ValueError("Ambiguous paper registry")
        if candidates_registry:
            registry_file = candidates_registry[0]
            registry_data = json.loads(read_text(registry_file))
            registry = {row["id"]: row for row in registry_data["papers"]}
            if len(registry) != len(registry_data["papers"]):
                raise ValueError("Duplicate registry IDs")
    candidates = []
    for folder in folders:
        existing = (folder / NAME).exists() or (folder / NAME).is_symlink()
        if existing:
            load_article(folder)
            if not args.remove_legacy or not any((folder / f).exists() for f in LEGACY_FILES):
                continue
        candidates.append((folder, *prepare(folder, registry.get(folder.name),
                                            compare_existing=existing)))
    print(f"{'APPLY' if args.apply else 'DRY_RUN'}: {len(candidates)} articles, "
          f"{sum(len(paths) for _, _, paths in candidates)} legacy files")
    if args.apply:
        # Plan registry projection before writing any file; do not silently
        # replace a scientific disagreement between index and article.
        if registry:
            for folder, data, _ in candidates:
                if folder.name in registry:
                    old = registry[folder.name]
                    record = paper_record(data)
                    new = dict(old)
                    for key, value in old.items():
                        observed = record.get(key)
                        if key == "study_plan" and isinstance(value, str) and Path(value).name in LEGACY_FILES:
                            value = Path(value).with_name(NAME).as_posix()
                        if observed != value:
                            raise ValueError(f"Registry/article mismatch: {folder.name}/{key}")
                        new[key] = value
                    registry[folder.name] = new
            registry_data["papers"] = sorted(registry.values(), key=lambda row: row["id"])
        # No legacy deletion until every article was written and read back.
        for folder, data, paths in candidates:
            apply(folder, data, paths, False)
        if registry:
            from _generator_io import write_batch
            write_batch(root, {registry_file: json.dumps(registry_data, ensure_ascii=False, indent=2) + "\n"})
        if args.remove_legacy:
            for folder, data, paths in candidates:
                apply(folder, data, paths, True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
