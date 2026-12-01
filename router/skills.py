"""Validate the active skill registry and its file inventory."""
from __future__ import annotations

import hashlib
from pathlib import Path

from .repository import ID, RouterError, config, document, load_json, load_yaml, safe_path, strings


def registry(root: Path, cfg=None) -> dict:
    cfg = cfg or config(root)
    data = load_yaml(root, cfg["registry"])
    if data.get("schema_version") != 1 or not isinstance(data.get("skills"), dict):
        raise RouterError("Invalid skill registry")
    for name, entry in data["skills"].items():
        if not isinstance(name, str) or not ID.fullmatch(name) or len(name) > 64:
            raise RouterError(f"Invalid skill ID: {name}")
        if not isinstance(entry, dict) or entry.get("source") != "local" or entry.get("activation") != "document":
            raise RouterError(f"Unsupported skill source or activation: {name}")
        if entry.get("path") != f"skills/{name}/SKILL.md" or not entry.get("license"):
            raise RouterError(f"Invalid skill path or license: {name}")
        if set(strings(entry, "required_capabilities")) - set(cfg["capabilities"]):
            raise RouterError(f"Unknown skill capability: {name}")
        meta, body = document(root, entry["path"])
        desc = meta.get("description")
        if meta.get("name") != name or not isinstance(desc, str) or not 1 <= len(desc) <= 1024 or not body.strip():
            raise RouterError(f"Invalid skill metadata: {name}")
        if len(body.splitlines()) > 500:
            raise RouterError(f"Skill exceeds 500 lines: {name}")
    return data["skills"]


def skill_lock(root: Path) -> dict:
    return _file_inventory(root, registry(root))


def _file_inventory(root: Path, skills: dict) -> dict:
    entries = {}
    for name, entry in sorted(skills.items()):
        folder = safe_path(root, entry["path"]).parent
        files = {}
        for file in sorted(folder.rglob("*")):
            relative = file.relative_to(root).as_posix()
            safe_path(root, relative)
            if file.is_file():
                files[relative] = hashlib.sha256(file.read_bytes()).hexdigest()
        entries[name] = {"path": entry["path"], "activation": entry["activation"], "files": files}
    return {"schema_version": 1, "skills": entries}


def check_lock(root: Path) -> None:
    locked_registry(root, config(root))


def locked_registry(root: Path, cfg: dict) -> dict:
    expected = load_json(root, cfg["lockfile"])
    skills = registry(root, cfg)
    if expected != _file_inventory(root, skills):
        raise RouterError("Skill lock mismatch; review changes before running lock --write")
    return skills
