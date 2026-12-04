"""Validate expression coverage and the separation of display, behavior and publication."""
from __future__ import annotations

from pathlib import Path
from urllib.parse import urlsplit

from .repository import ID, require, safe_path, strings

KINDS = {"diagram", "table", "card", "code", "interaction"}
PLACED = {"retained", "rebuilt", "merged", "partial"}
UNPLACED = {"unrecoverable", "excluded"}


def _index(items, label: str) -> dict:
    require(isinstance(items, list), f"{label} needs an expressions list")
    index = {}
    for item in items:
        expression_id = item.get("id") if isinstance(item, dict) else None
        require(isinstance(expression_id, str) and ID.fullmatch(expression_id) and expression_id not in index,
                f"{label} contains an invalid or duplicate expression ID")
        index[expression_id] = item
    return index


def _check_observation(record: dict, key: str) -> None:
    status = record.get(key, "not-run")
    require(status in ("passed", "failed", "not-run", "unknown"), f"Invalid {key} status")
    if status == "passed":
        require(bool(strings(record, f"{key}_evidence")), f"Passing {key} needs its own evidence")


def _check_target(target, artifact_root: Path | None) -> None:
    require(isinstance(target, str) and target.strip(), "Placed expression needs a target")
    url = urlsplit(target)
    require(not url.scheme and not url.netloc, "Expression target must be a local artifact or site-relative path")
    if url.path and artifact_root is not None:
        require(safe_path(artifact_root, url.path.lstrip("/")).is_file(), "Expression target file is missing")


def check_handoff(source: dict, delivery: dict, *, draft_only: bool = False,
                  artifact_root: Path | None = None) -> dict:
    reading_id = source.get("reading_id")
    require(isinstance(reading_id, str) and ID.fullmatch(reading_id) and delivery.get("reading_id") == reading_id,
            "Handoff and expression inventory must share a reading ID")
    scope = _index(source.get("expressions"), "Source")
    actual = _index(delivery.get("expressions"), "Delivery")
    require(scope.keys() == actual.keys(), "Handoff must cover exactly the scoped expression IDs")
    state = delivery.get("publication")
    require(state in ("draft", "written", "saved", "published"), "Invalid publication state")
    require(not draft_only or state == "draft", "Draft scope excludes site writes and publication")
    _check_observation(delivery, "publication_readback")
    if state == "published":
        url = urlsplit(delivery.get("public_url", ""))
        require(url.scheme == "https" and bool(url.hostname) and url.hostname not in ("chatgpt.com", "chat.openai.com")
                and delivery.get("publication_readback") == "passed", "Published delivery needs public readback")
    else:
        require("public_url" not in delivery and delivery.get("publication_readback") != "passed",
                "Publication evidence cannot be used for a draft, write, or saved version")
    targets = {}
    for expression_id, record in actual.items():
        kind, disposition = scope[expression_id].get("kind"), record.get("disposition")
        require(isinstance(kind, str) and kind in KINDS, "Invalid source expression kind")
        require(isinstance(disposition, str) and disposition in PLACED | UNPLACED, "Invalid expression disposition")
        if disposition in UNPLACED | {"merged", "partial"}:
            require(isinstance(record.get("reason"), str) and bool(record["reason"].strip()),
                    "Expression disposition needs a reason")
        if disposition in PLACED:
            target = record.get("target")
            _check_target(target, artifact_root)
            targets.setdefault(target, []).append(record)
        else:
            require("target" not in record and record.get("display") != "passed" and record.get("behavior") != "passed",
                    "Unplaced expression cannot include a target or passed checks")
        _check_observation(record, "display")
        _check_observation(record, "behavior")
        if kind != "interaction" or record.get("static_fallback") is True:
            require(record.get("behavior") != "passed", "Only a tested live interaction can pass behavior")
    for records in targets.values():
        if len(records) > 1:
            require(sum(record["disposition"] == "merged" for record in records) >= len(records) - 1,
                    "Shared component targets require an explicit equivalent merge")
        else:
            require(records[0]["disposition"] != "merged", "Merged expression needs another scoped record at its target")
    return {"status": "passed", "layer": "expression-handoff", "coverage": len(scope),
            "publication": state, "authenticity": "not-verified"}
