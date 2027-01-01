"""Read the canonical article.yaml and project legacy metadata in memory."""
from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any

import yaml

NAME = "article.yaml"
SCHEMA_VERSION = 1
MAX_ARTICLE_BYTES = 2_000_000
LEGACY_FILES = (
    "paper.json", "study.yaml", "study.md", "README.md", "ROADMAP.md",
    "journal-targets.md", "CHANGELOG.md", "TODO.md", "RESULTS_PLAN.md",
)
DOCUMENT_FIELDS = {
    "README.md": ("overview",),
    "study.md": ("study", "description"),
    "ROADMAP.md": ("roadmap", "plan"),
    "TODO.md": ("roadmap", "todo"),
    "RESULTS_PLAN.md": ("roadmap", "results_plan"),
    "journal-targets.md": ("publication", "strategy"),
    "CHANGELOG.md": ("history",),
}
PUBLICATION_FIELDS = {
    "publication_stage", "public_listing", "public_summary", "doi",
    "preprint_url", "preregistration_url", "publication_url",
}
ID = re.compile(r"^MSC-[A-Z0-9]+(?:-[A-Z0-9]+)*$")


class UniqueLoader(yaml.SafeLoader):
    """Reject duplicate keys and aliases instead of silently overriding facts."""


def _mapping(loader, node, deep=False):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if not isinstance(key, str) or key in result:
            raise ValueError(f"Invalid or duplicate mapping key: {key!r}")
        result[key] = loader.construct_object(value_node, deep=deep)
    return result


UniqueLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping
)


def parse(text: str) -> dict[str, Any]:
    try:
        if any(isinstance(event, yaml.AliasEvent) for event in yaml.parse(text)):
            raise ValueError("YAML aliases are not supported in article metadata")
        result = yaml.load(text, Loader=UniqueLoader)
    except yaml.YAMLError as exc:
        raise ValueError("Invalid YAML syntax") from exc
    if not isinstance(result, dict):
        raise ValueError("Expected a mapping")
    # Keep the data model JSON-compatible, including dates expressed as strings.
    json.dumps(result, allow_nan=False)
    return result


class ArticleDumper(yaml.SafeDumper):
    def ignore_aliases(self, data):
        return True


def _string(dumper, value):
    return dumper.represent_scalar(
        "tag:yaml.org,2002:str", value, style="|" if "\n" in value else None
    )


ArticleDumper.add_representer(str, _string)


def dumps(data: dict[str, Any]) -> str:
    return yaml.dump(data, Dumper=ArticleDumper, allow_unicode=True,
                     sort_keys=False, width=1000)


def read_text(path: Path) -> str:
    # Metadata must be local and ordinary UTF-8 files, not linked to another package.
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_ARTICLE_BYTES:
        raise ValueError(f"Invalid metadata path: {path.name}")
    return path.read_bytes().decode("utf-8")


def assemble(paper: dict, study: dict, documents: dict[str, str], *,
             study_provenance: str = "") -> dict:
    """Combine the old documents without guessing a finding, status or consent."""
    metadata = {k: v for k, v in paper.items()
                if k not in PUBLICATION_FIELDS | {"dependencies", "stage_evidence"}}
    metadata.setdefault("completion_percent", None)
    formal = {k: v for k, v in study.items() if k != "evidence"}
    data = {
        "schema_version": SCHEMA_VERSION,
        "metadata": metadata,
        "overview": documents.get("README.md", ""),
        "study": {"formal": formal, "description": documents.get("study.md", ""),
                  "provenance": study_provenance},
        "dependencies": paper.get("dependencies"),
        "roadmap": {"plan": documents.get("ROADMAP.md", ""),
                    "todo": documents.get("TODO.md"),
                    "results_plan": documents.get("RESULTS_PLAN.md")},
        "publication": {"record": {k: v for k, v in paper.items() if k in PUBLICATION_FIELDS},
                        "strategy": documents.get("journal-targets.md", "")},
        "evidence": {"study": study.get("evidence"), "stage": paper.get("stage_evidence"),
                     "stage_present": "stage_evidence" in paper},
        "history": documents.get("CHANGELOG.md", ""),
    }
    validate(data)
    return data


def paper_record(data: dict) -> dict:
    result = {**data["metadata"], **data["publication"]["record"]}
    result.pop("completion_percent", None)
    if data["dependencies"] is not None:
        result["dependencies"] = data["dependencies"]
    if data["evidence"]["stage_present"]:
        result["stage_evidence"] = data["evidence"]["stage"]
    return result


def study_record(data: dict) -> dict:
    result = dict(data["study"]["formal"])
    if data["evidence"]["study"] is not None:
        result["evidence"] = data["evidence"]["study"]
    return result


def document(data: dict, name: str) -> str | None:
    result = data
    for part in DOCUMENT_FIELDS[name]:
        result = result[part]
    return result


def validate(data: dict, ident: str | None = None) -> None:
    if set(data) != {"schema_version", "metadata", "overview", "study", "dependencies",
                     "roadmap", "publication", "evidence", "history"}:
        raise ValueError("Invalid article sections")
    if type(data["schema_version"]) is not int or data["schema_version"] != SCHEMA_VERSION:
        raise ValueError("Unsupported article schema")
    sections = {
        "study": {"formal", "description", "provenance"},
        "roadmap": {"plan", "todo", "results_plan"},
        "publication": {"record", "strategy"},
        "evidence": {"study", "stage", "stage_present"},
    }
    for key, fields in sections.items():
        if not isinstance(data[key], dict) or set(data[key]) != fields:
            raise ValueError(f"Invalid article section: {key}")
    m, s = data["metadata"], data["study"]["formal"]
    if not isinstance(m, dict) or not isinstance(s, dict):
        raise ValueError("Invalid metadata or formal study record")
    completion = m.get("completion_percent")
    if completion is not None and (type(completion) is not int or not 0 <= completion <= 100):
        raise ValueError("Invalid completion_percent: expected integer 0..100 or null")
    article = m.get("id")
    if not isinstance(article, str) or not ID.fullmatch(article):
        raise ValueError("Invalid article ID")
    if (ident is not None and article != ident) or s.get("paper_id") != article:
        raise ValueError("Article/study ID mismatch")
    if not isinstance(m.get("title"), str) or not m["title"].strip():
        raise ValueError("Article title required")
    if not isinstance(data["publication"]["record"], dict):
        raise ValueError("Invalid publication record")
    if set(data["publication"]["record"]) - PUBLICATION_FIELDS:
        raise ValueError("Unknown publication field")
    if set(m) & (PUBLICATION_FIELDS | {"dependencies", "stage_evidence"}):
        raise ValueError("Metadata duplicated outside canonical sections")
    if "evidence" in s:
        raise ValueError("Study evidence duplicated")
    if type(data["evidence"]["stage_present"]) is not bool:
        raise ValueError("Invalid stage-evidence marker")
    if not data["evidence"]["stage_present"] and data["evidence"]["stage"] is not None:
        raise ValueError("Contradictory stage evidence")
    if data["dependencies"] is not None and not isinstance(data["dependencies"], dict):
        raise ValueError("Invalid dependency record")
    for name in DOCUMENT_FIELDS:
        value = document(data, name)
        if name in {"TODO.md", "RESULTS_PLAN.md"} and value is None:
            continue
        if not isinstance(value, str):
            raise ValueError(f"Invalid migrated document: {name}")
    if not isinstance(data["study"]["provenance"], str):
        raise ValueError("Invalid study provenance")
    if not data["roadmap"]["plan"].strip():
        raise ValueError("Execution plan must not be empty")


def load_article(folder: Path) -> dict:
    path = folder / NAME
    if any(part.is_symlink() for part in (folder, *folder.parents)):
        raise ValueError("Unsafe article directory")
    result = parse(read_text(path))
    validate(result, folder.name)
    return result


def read_paper(folder: Path) -> dict:
    if (folder / NAME).exists() or (folder / NAME).is_symlink():
        return paper_record(load_article(folder))
    return parse(read_text(folder / "paper.json"))


def read_study(folder: Path) -> dict:
    if (folder / NAME).exists() or (folder / NAME).is_symlink():
        return study_record(load_article(folder))
    return parse(read_text(folder / "study.yaml"))


def read_document(folder: Path, name: str) -> str | None:
    if (folder / NAME).exists() or (folder / NAME).is_symlink():
        return document(load_article(folder), name)
    path = folder / name
    return read_text(path) if path.exists() or path.is_symlink() else None
