"""Offline common ARC document contract; does not modify files."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def audit(root: Path = ROOT, strict: bool = False):
    errors, gaps = [], []
    standard = read_json(root / "config/arc-standard.json")
    legacy = read_json(root / "config/arc-standard-legacy.json")
    policy = read_json(root / "config/documentation-policy.json")
    exact, glob = policy["exact_limits"], policy["glob_limits"]
    for path, limit in standard["root_limits"].items():
        if (root / path).is_file() and exact.get(path) != limit:
            errors.append(f"COMMON BUDGET: {path} must be {limit}")
    for pattern, limit in standard["glob_limits"].items():
        if glob.get(pattern) != limit:
            errors.append(f"COMMON BUDGET: {pattern} must be {limit}")
    source = read_json(root / "config/pages-policy.json")["source_dir"]
    if glob.get(f"{source}/**/*.md") != standard["page_limit"]:
        errors.append("COMMON BUDGET: Pages")
    articles = f"{source}/articles.md"
    if (root / articles).is_file() and exact.get(articles) != standard["generated_articles_limit"]:
        errors.append("COMMON BUDGET: generated article catalogue")
    if legacy.get("standard_version") != standard["version"]:
        errors.append("LEGACY VERSION mismatch")
    exceptions = legacy["missing"]
    schema = read_json(root / "program.json").get("schema_version")
    required = set(standard["package_files"])
    if schema == 3:
        required.update(standard["v3_files"])
    packages = sorted(set(root.glob("manuscripts/MSC-*")) | set(root.glob("papers/*/MSC-*")))
    for folder in packages:
        if not folder.is_dir() or folder.is_symlink():
            errors.append(f"INVALID PACKAGE: {folder.relative_to(root)}")
            continue
        rel = folder.relative_to(root).as_posix()
        allowed = set(exceptions.get(rel, []))
        for filename in sorted(required):
            path = folder / filename
            if path.is_file() and not path.is_symlink() and path.stat().st_size:
                continue
            entry = f"{rel}/{filename}"
            gaps.append(entry)
            if strict or filename not in allowed:
                errors.append(f"MISSING PACKAGE FILE: {entry}")
    return sorted(errors), sorted(gaps)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--report", action="store_true")
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    errors, gaps = audit(args.root, args.strict)
    if args.report:
        for gap in gaps:
            print("LEGACY/STRUCTURAL GAP:", gap)
    for error in errors:
        print("ERROR:", error)
    print(f"{'FAIL' if errors else 'PASS'}: ARC standard; {len(gaps)} structural gaps")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
