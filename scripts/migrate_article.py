"""Stage a lossless ARC 1.x to 2.0 article metadata conversion.

Default: read-only preview. --apply is explicit and refuses partial or
ambiguous conversion. Remove old inputs only after consumer migration.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
import posixpath
import re
from pathlib import Path
from urllib.parse import urlsplit

from article_metadata import (
    NAME, DOCUMENT_FIELDS, LEGACY_FILES, assemble, document, dumps, load_article,
    paper_record, parse, read_text, study_record, validate,
)


def legacy_targets(root: Path, folders: list[Path]) -> dict[str, str]:
    """Map only local legacy files actually present in selected manuscript packages."""
    redirects = {}
    for folder in folders:
        if not folder.is_dir() or any(part.is_symlink() for part in (folder, *folder.parents)):
            raise ValueError("Unsafe article directory")
        for name in LEGACY_FILES:
            path = folder / name
            if path.exists() or path.is_symlink():
                read_text(path)  # Reject unsafe or unreadable sources before planning.
                redirects[path.relative_to(root).as_posix()] = (
                    folder / NAME).relative_to(root).as_posix()
    return redirects


def rebind_record(paper: dict, redirects: dict[str, str]) -> dict:
    """Rewrite exact active locators, not notes, evidence, historical URLs or identifiers."""
    result = deepcopy(paper)
    if isinstance(result.get("study_plan"), str):
        result["study_plan"] = redirects.get(result["study_plan"], result["study_plan"])
    dependencies = result.get("dependencies")
    if isinstance(dependencies, dict):
        for kind in ("tools", "equipment", "datasets"):
            for item in dependencies.get(kind, []):
                if isinstance(item, dict) and isinstance(item.get("contract_path"), str):
                    item["contract_path"] = redirects.get(item["contract_path"], item["contract_path"])
    return result


# A link destination is distinct from visible text, examples and external history URLs.
_INLINE_LINK = re.compile(r"(?P<lead>\[[^\]\n]+\]\(\s*)(?P<dest><[^>\n]+>|[^()\s]+)")
_REFERENCE_LINK = re.compile(r"(?m)^(?P<lead> {0,3}\[[^\]\n]+\]:[ \t]*)(?P<dest><[^>\n]+>|[^()\s]+)")
_CODE_OR_LINK = re.compile(r"`[^`\n]*`|" + _INLINE_LINK.pattern)


def rebind_document(content: str, folder_relative: str, redirects: dict[str, str]) -> str:
    """Update actual Markdown links to absorbed metadata; keep labels and quoted examples."""
    def replace(match):
        if match.group("dest") is None:
            return match.group(0)  # Inline code, not a link.
        original = match.group("dest")
        wrapped = original.startswith("<") and original.endswith(">")
        raw = original[1:-1] if wrapped else original
        try:
            url = urlsplit(raw)
        except ValueError:
            return match.group(0)
        if url.scheme or url.netloc or not url.path or url.path.startswith("/") or "\\" in url.path:
            return match.group(0)
        path = posixpath.normpath(posixpath.join(folder_relative, url.path))
        target = redirects.get(path)
        if target is None:
            return match.group(0)
        destination = posixpath.relpath(target, folder_relative)
        # Markdown anchors belong to the deleted document, not the new YAML.
        # The visible label is retained; fragments/queries are not copied as broken anchors.
        if wrapped:
            destination = "<" + destination + ">"
        return match.group("lead") + destination

    lines = []
    fence = None
    for line in content.splitlines(keepends=True):
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if marker:
            symbol = marker.group(1)
            if fence is None:
                fence = symbol
            elif symbol[0] == fence[0] and len(symbol) >= len(fence):
                fence = None
            lines.append(line)
        elif fence is not None or line.startswith(("    ", "\t")):
            lines.append(line)
        else:
            lines.append(_REFERENCE_LINK.sub(replace, _CODE_OR_LINK.sub(replace, line)))
    return "".join(lines)


def prepare(folder: Path, v2_record: dict | None = None, *, compare_existing: bool = False,
            root: Path | None = None, redirects: dict[str, str] | None = None) -> tuple[dict, list[Path]]:
    if not folder.is_dir() or any(part.is_symlink() for part in (folder, *folder.parents)):
        raise ValueError("Unsafe article directory")
    if ((folder / NAME).exists() or (folder / NAME).is_symlink()) and not compare_existing:
        raise ValueError("article.yaml already exists; refusing to overwrite")
    if root is None:
        root = folder.parent.parent if folder.parent.name == "manuscripts" else folder.parent.parent.parent
    if redirects is None:
        redirects = legacy_targets(root, [folder])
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
        match = re.fullmatch(r"Plan: \[[^\]\n]+\]\(([^()\n]+)\)", old_plan)
        if not match:
            raise ValueError("Invalid legacy roadmap pointer")
        target = Path(match.group(1))
        if target.is_absolute() or ".." in target.parts or target.suffix != ".md" or target == Path("ROADMAP.md"):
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
    relative = folder.relative_to(root).as_posix()
    documents = {name: rebind_document(content, relative, redirects)
                 for name, content in documents.items()}
    record = rebind_record(paper, redirects)
    data = assemble(record, study, documents, study_provenance=provenance)
    validate(data, folder.name)
    # Verify the serialized JSON-compatible YAML, not merely in-memory structure.
    restored = parse(dumps(data))
    validate(restored, folder.name)
    if compare_existing:
        existing = load_article(folder)
        if "completion_percent" in existing["metadata"]:
            restored["metadata"]["completion_percent"] = existing["metadata"]["completion_percent"]
        else:
            restored["metadata"].pop("completion_percent", None)
        if existing != restored:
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
    redirects = legacy_targets(root, folders)
    candidates = []
    for folder in folders:
        existing = (folder / NAME).exists() or (folder / NAME).is_symlink()
        if existing:
            current = load_article(folder)
            has_legacy = any((folder / f).exists() for f in LEGACY_FILES)
            if args.remove_legacy and not has_legacy:
                # A canonical-only package is not rewritten by this migration.
                # Detect links to files scheduled for deletion elsewhere before
                # writing any package or registry.
                relative = folder.relative_to(root).as_posix()
                record = paper_record(current)
                indexed = registry.get(folder.name, {})
                if (rebind_record(record, redirects) != record
                        or rebind_record(indexed, redirects) != indexed
                        or any(rebind_document(value, relative, redirects) != value
                               for name in DOCUMENT_FIELDS
                               if isinstance(value := document(current, name), str))):
                    raise ValueError(f"{folder.name}: canonical metadata references legacy files; reconcile before removal")
            if not args.remove_legacy or not has_legacy:
                continue
        candidates.append((folder, *prepare(folder, registry.get(folder.name),
                                            compare_existing=existing, root=root, redirects=redirects)))
    print(f"{'APPLY' if args.apply else 'DRY_RUN'}: {len(candidates)} articles, "
          f"{sum(len(paths) for _, _, paths in candidates)} legacy files")
    # Validate registry projection even in dry-run; never silently replace a
    # scientific disagreement between index and article.
    if registry:
        for folder, data, _ in candidates:
            if folder.name in registry:
                new = rebind_record(registry[folder.name], redirects)
                record = paper_record(data)
                for key, value in new.items():
                    if record.get(key) != value:
                        raise ValueError(f"Registry/article mismatch: {folder.name}/{key}")
                registry[folder.name] = new
        registry_data["papers"] = sorted(registry.values(), key=lambda row: row["id"])
    if args.apply:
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
