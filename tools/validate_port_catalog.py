#!/usr/bin/env python3
"""Validate the machine-readable Ren'Py Vita port directory and README ownership list."""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

REPOSITORY_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
TITLE_ID_RE = re.compile(r"^[A-Z0-9]{9}$")
OWNED_OWNER = "SilverCrow2323"


class CatalogError(ValueError):
    """The port directory contains ambiguous or unsupported metadata."""


def _https_url(value: object, label: str) -> None:
    if (
        not isinstance(value, str)
        or not value
        or value != value.strip()
        or any(unicodedata.category(char) in {"Cc", "Cf", "Cs"} for char in value)
    ):
        raise CatalogError(f"{label} must be a clean HTTPS URL")
    try:
        parsed = urlsplit(value)
        _ = parsed.port
    except ValueError as exc:
        raise CatalogError(f"{label} is malformed: {exc}") from exc
    if (
        parsed.scheme.lower() != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.fragment
    ):
        raise CatalogError(f"{label} must use HTTPS without credentials or fragments")


def validate_catalog(data: object) -> dict:
    if not isinstance(data, dict) or type(data.get("schema_version")) is not int or data["schema_version"] != 1:
        raise CatalogError("catalog must be an object with schema_version 1")
    runtime = data.get("runtime")
    if not isinstance(runtime, dict) or not isinstance(runtime.get("name"), str):
        raise CatalogError("runtime identity is required")
    _https_url(runtime.get("upstream_url"), "runtime upstream_url")
    if not isinstance(runtime.get("relationship"), str) or not runtime["relationship"].strip():
        raise CatalogError("runtime relationship is required")
    if data.get("compatibility_policy") != "not-assessed-by-hub":
        raise CatalogError("the hub must not imply unverified gameplay compatibility")

    records = data.get("records")
    if not isinstance(records, list) or not records:
        raise CatalogError("records must be a non-empty array")
    seen_repositories: set[str] = set()
    seen_title_ids: set[str] = set()
    for index, record in enumerate(records):
        label = f"records[{index}]"
        if not isinstance(record, dict):
            raise CatalogError(f"{label} must be an object")
        for field in ("title", "repository", "ownership", "title_id", "title_id_source", "evidence_source"):
            if not isinstance(record.get(field), str) or not record[field].strip():
                raise CatalogError(f"{label}.{field} is required")
        repository = record["repository"]
        if not REPOSITORY_RE.fullmatch(repository):
            raise CatalogError(f"{label}.repository is invalid")
        folded_repository = repository.casefold()
        if folded_repository in seen_repositories:
            raise CatalogError(f"{label}.repository is duplicated")
        seen_repositories.add(folded_repository)

        title_id = record["title_id"]
        if not TITLE_ID_RE.fullmatch(title_id):
            raise CatalogError(f"{label}.title_id must be nine uppercase letters or digits")
        if title_id in seen_title_ids:
            raise CatalogError(f"{label}.title_id is duplicated")
        seen_title_ids.add(title_id)

        owner, _slug = repository.split("/", 1)
        ownership = record["ownership"]
        if ownership == "owned":
            if owner != OWNED_OWNER:
                raise CatalogError(f"{label}: owned ports must belong to {OWNED_OWNER}")
        elif ownership == "external-collaboration":
            if owner == OWNED_OWNER:
                raise CatalogError(f"{label}: external collaboration must retain its upstream owner")
            if record.get("maintainer") != owner:
                raise CatalogError(f"{label}: external collaboration must identify its maintainer")
        else:
            raise CatalogError(f"{label}.ownership is unsupported")

        source_path = Path(record["title_id_source"])
        if source_path.is_absolute() or ".." in source_path.parts or "\\" in record["title_id_source"]:
            raise CatalogError(f"{label}.title_id_source must remain inside its repository")
        _https_url(record.get("source_url"), f"{label}.source_url")
        if record.get("base_game_url") is not None:
            _https_url(record["base_game_url"], f"{label}.base_game_url")
        if record.get("compatibility_status") != "not-assessed-by-hub":
            raise CatalogError(f"{label}: compatibility requires independent test evidence")

    return data


def validate_readme_directory(readme: str, catalog: dict) -> list[str]:
    heading = "## Available Ren'Py Vita Ports"
    start = readme.find(heading)
    if start < 0:
        raise CatalogError(f"README is missing the {heading!r} section")
    end = readme.find("\n## ", start + len(heading))
    section = readme[start:] if end < 0 else readme[start:end]
    actual = re.findall(
        r"https://github\.com/SilverCrow2323/([A-Za-z0-9_.-]+)",
        section,
    )
    expected = [
        record["repository"].split("/", 1)[1]
        for record in catalog["records"]
        if record["ownership"] == "owned"
    ]
    if Counter(actual) != Counter(expected):
        raise CatalogError(
            "README available-port links differ from the owned catalog records "
            f"(expected {sorted(expected)}, found {sorted(actual)})"
        )
    return expected


def load_and_validate(root: Path) -> dict:
    catalog_path = root / "catalog" / "ports.json"
    try:
        data = json.loads(catalog_path.read_text(encoding="utf-8"))
        readme = (root / "README.md").read_text(encoding="utf-8")
    except (OSError, json.JSONDecodeError) as exc:
        raise CatalogError(f"cannot read port catalog or README: {exc}") from exc
    catalog = validate_catalog(data)
    validate_readme_directory(readme, catalog)
    return catalog


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args(argv)
    try:
        catalog = load_and_validate(args.root)
    except CatalogError as exc:
        print(f"[port-catalog] ERROR: {exc}", file=sys.stderr)
        return 1
    owned = sum(item["ownership"] == "owned" for item in catalog["records"])
    external = len(catalog["records"]) - owned
    print(f"[port-catalog] OK: {owned} owned ports, {external} external collaboration")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
