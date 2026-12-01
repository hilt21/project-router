"""Create release records and promote their channel pointers."""
from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from .channels import VERSION, read_channel, validate_route_map
from .repository import ID, SHA, RouterError, config, load_json, safe_path
from .validation import validate


def create_release(root: Path, version: str, commit: str) -> dict:
    if not VERSION.fullmatch(version) or not SHA.fullmatch(commit):
        raise RouterError("Use a semantic version and full lowercase commit SHA")
    try:
        resolved = subprocess.check_output(["git", "-C", str(root), "rev-parse", f"{commit}^{{commit}}"], stderr=subprocess.DEVNULL, text=True).strip()
    except subprocess.CalledProcessError as exc:
        raise RouterError("Release source commit unavailable locally") from exc
    if resolved != commit:
        raise RouterError("Release source commit mismatch")
    governed = ["project-router.yaml", "pyproject.toml", "AGENTS.md", ".github", "bootstrap", "router", "routes", "rules", "workflows", "skills", "registry", "tests", "evals", "BOOTSTRAP.md", "docs/PROTOCOL.md", "templates", "feedback", "scripts"]
    diff = subprocess.check_output(["git", "-C", str(root), "diff", commit, "--", *governed], text=True)
    untracked = subprocess.check_output(["git", "-C", str(root), "ls-files", "--others", "--exclude-standard", "--", *governed], text=True)
    if diff or untracked:
        raise RouterError("Governed files differ from release commit")
    validate(root)
    path = safe_path(root, f"releases/{version}.json")
    if path.exists():
        raise RouterError("Release already exists; versions are immutable")
    data = {"schema_version": 1, "repository": config(root)["repository"], "version": version, "commit_sha": commit,
            "routes": config(root)["routes"], "created_at": datetime.now(timezone.utc).isoformat(), "maturity": "preview",
            "verification": {"static": "passed", "work_fresh_chat": "not-run", "work_compaction": "not-run", "private_repository": "not-run"}}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return data


def promote(root: Path, version: str, channel: str) -> dict:
    if not VERSION.fullmatch(version) or not ID.fullmatch(channel):
        raise RouterError("Invalid release or channel")
    data = load_json(root, f"releases/{version}.json")
    if data.get("repository") != config(root)["repository"] or not SHA.fullmatch(str(data.get("commit_sha", ""))):
        raise RouterError("Invalid release record")
    if data.get("version") != version or data.get("schema_version") != 1:
        raise RouterError("Release metadata mismatch")
    validate_route_map(root, data.get("routes"))
    path = safe_path(root, f"channels/{channel}.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return read_channel(root, channel)
