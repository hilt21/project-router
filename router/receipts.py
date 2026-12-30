"""Check delivery evidence and format feedback drafts."""
from __future__ import annotations

import json
import re
from datetime import datetime

from . import design
from .acceptance import check_completion
from .repository import DIGEST, ID, SHA, RouterError, require

SECRET = re.compile(r"(?:gh[pousr]_[A-Za-z0-9]{20,}|sk-(?:proj-)?[A-Za-z0-9_-]{20,}|Bearer\s+[A-Za-z0-9._-]{16,})", re.I)
FEEDBACK_CATEGORIES = ("routing", "quality", "environment", "conflict", "preference", "unknown")
FEEDBACK_SCOPES = ("project", "shared-candidate")
FEEDBACK_TRIGGERS = ("correction", "durable-constraint", "observed-failure", "verified-learning")


def feedback_next(data: dict, repository: str) -> dict:
    """Resolve the action after the host supplies its intent and authorization decisions."""
    trigger = data.get("trigger")
    require(trigger in (*FEEDBACK_TRIGGERS, "none", "unknown"), "Invalid feedback intent")
    result = {"status": "passed", "action": "none", "mutations_authorized": False}
    if trigger in ("none", "unknown"):
        return result
    project, sha = data.get("project_id"), data.get("snapshot_sha")
    require(isinstance(project, str) and ID.fullmatch(project)
            and isinstance(sha, str) and SHA.fullmatch(sha), "Feedback needs the project and pinned snapshot")
    lookup, url = data.get("issue_lookup", "unknown"), data.get("issue_url")
    require(lookup in ("not-found", "found", "unknown"), "Invalid issue lookup")
    if lookup == "found":
        require(isinstance(url, str) and re.fullmatch(
            rf"https://github\.com/{re.escape(repository)}/issues/[1-9][0-9]*", url),
            "Existing issue needs a URL in the router repository")
        return {**result, "action": "link-existing", "issue_url": url}
    require(url is None, "Only a confirmed lookup can identify an existing issue")
    require(type(data.get("write_authorized", False)) is bool, "Invalid authorization input")
    if data.get("write_authorized") and lookup == "not-found":
        return {**result, "action": "request-host-write"}
    return {**result, "action": "draft", "deduplication": lookup}


def validate_receipt(data: dict, root=None, artifact_root=None, *, scope=None, browser=None) -> dict:
    if data.get("schema_version") != 1:
        raise RouterError("Invalid receipt schema")
    for key in ("run_id", "project_id", "mode", "status", "created_at"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise RouterError(f"Missing receipt {key}")
    if not ID.fullmatch(data["project_id"]):
        raise RouterError("Invalid receipt project_id")
    status = data["status"]
    if status not in {"complete", "partial", "blocked", "failed", "unknown"}:
        raise RouterError("Invalid receipt status")
    try:
        when = datetime.fromisoformat(data["created_at"].replace("Z", "+00:00"))
    except ValueError as exc:
        raise RouterError("Invalid receipt time") from exc
    if when.tzinfo is None:
        raise RouterError("Receipt time must include timezone")
    sha = data.get("snapshot_sha")
    if not (isinstance(sha, str) and SHA.fullmatch(sha)) and not (sha is None and status == "unknown"):
        raise RouterError("Full SHA required; unknown source requires unknown status")
    for key in ("source_readback", "skills", "verification", "unverified"):
        if not isinstance(data.get(key), list):
            raise RouterError(f"Receipt {key} must be a list")
    for entry in data["source_readback"]:
        if not isinstance(entry, dict) or not entry.get("path") or not DIGEST.fullmatch(str(entry.get("sha256", ""))) or not entry.get("tool"):
            raise RouterError("Invalid source readback entry")
    for entry in data["skills"]:
        if not isinstance(entry, dict) or not ID.fullmatch(str(entry.get("id", ""))) or entry.get("activation") not in {"document", "native", "unavailable"}:
            raise RouterError("Invalid receipt skill")
    for check in data["verification"]:
        if not isinstance(check, dict) or not check.get("check") or check.get("status") not in {"passed", "failed", "not-run", "unknown"}:
            raise RouterError("Invalid verification entry")
        if check.get("kind") not in {"tool-readback", "artifact-check", "human-check", "self-report"}:
            raise RouterError("Invalid evidence kind")
        evidence = check.get("evidence", [])
        if not isinstance(evidence, list) or any(not isinstance(x, str) or not x.strip() for x in evidence):
            raise RouterError("Invalid evidence references")
        if check["status"] == "passed" and (not evidence or check["kind"] == "self-report"):
            raise RouterError("Passing checks need observable evidence beyond self-report")
    if status == "complete" and (not data["source_readback"] or not data["verification"] or any(c["status"] != "passed" for c in data["verification"])):
        raise RouterError("Complete receipt needs source readback and passing checks")
    if SECRET.search(json.dumps(data)):
        raise RouterError("Potential credential in receipt; redact before sharing")
    design.validate_receipt(data, root, artifact_root)
    result = {"status": "passed", "layer": "receipt-structure", "authenticity": "not-verified"}
    if status == "complete":
        result.update(check_completion(data, root, artifact_root, scope, browser))
    return result


def feedback_body(receipt: dict, category: str, observation: str, expected: str, scope: str,
                  root=None, artifact_root=None, *, task_scope=None, browser=None) -> str:
    validate_receipt(receipt, root, artifact_root, scope=task_scope, browser=browser)
    if category not in FEEDBACK_CATEGORIES:
        raise RouterError("Invalid feedback category")
    if scope not in FEEDBACK_SCOPES:
        raise RouterError("Invalid feedback scope")
    if not observation.strip() or not expected.strip():
        raise RouterError("Observation and expected behavior are required")
    if SECRET.search(observation + expected):
        raise RouterError("Potential credential in feedback")
    return (f"## Context\n\nProject: `{receipt['project_id']}`\n\nSource SHA: `{receipt.get('snapshot_sha') or 'unknown'}`\n\n"
            f"Run: `{receipt['run_id']}`\n\nCategory: `{category}`\n\nScope: `{scope}`\n\n"
            f"## Observed\n\n{observation.strip()}\n\n## Expected\n\n{expected.strip()}\n\n## Evidence\n\n" +
            "\n".join(f"- {e}" for c in receipt["verification"] for e in c.get("evidence", [])) +
            "\n\n## Change proposal\n\nReproduce first. Add a counterexample and compare the candidate with the current release. No automatic global promotion.\n")
