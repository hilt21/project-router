"""Read-only consistency checks for research records; never establish scientific truth."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .repository import DIGEST, ID, SHA, RouterError, require, safe_path, sha256_hex

STAGES = {"scope", "literature", "math", "experiment", "write", "review", "submission"}
CHECKS = {"coverage", "reference-existence", "claim-support", "mathematical-rigor",
          "experiment-validity", "novelty-scope", "originality", "journal-compliance", "review-resolution"}
GLOBAL_CHECKS = {"coverage", "originality", "journal-compliance", "review-resolution"}
CLAIM_CHECKS = {
    "external-fact": {"reference-existence", "claim-support"},
    "mathematical": {"mathematical-rigor"},
    "experimental": {"experiment-validity"},
    "novelty": {"novelty-scope"},
    "interpretation": {"claim-support"},
}
STATUSES = {"passed", "failed", "unknown", "not-run", "not-applicable"}


def mapping(value, name):
    require(isinstance(value, dict), f"{name} must be an object")
    return value


def rows(value, name):
    require(isinstance(value, list), f"{name} must be an array")
    return value


def nonempty(value, name):
    require(isinstance(value, str) and bool(value.strip()), f"Missing {name}")
    return value


def identifiers(value, name):
    result = rows(value, name)
    require(all(isinstance(x, str) and ID.fullmatch(x) for x in result), f"Invalid {name}")
    require(len(result) == len(set(result)), f"Duplicate {name}")
    return result


def read_object(path):
    def unique_pairs(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, f"Duplicate JSON key in {path.name}: {key}")
            result[key] = value
        return result
    try:
        value = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_pairs)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise RouterError(f"Cannot read research record: {path.name}") from exc
    return mapping(value, path.name)


def record_header(record, research_id, label):
    require(record.get("schema_version") == 1, f"Unsupported {label} schema")
    require(record.get("research_id") == research_id, f"Research ID mismatch: {label}")


def binding_map(value, name):
    value = mapping(value, name)
    require(all(isinstance(k, str) and ID.fullmatch(k) and isinstance(v, str) and DIGEST.fullmatch(v)
                for k, v in value.items()), f"Invalid {name}")
    return value


@dataclass
class ClaimLedger:
    artifact_id: str
    coverage: dict
    claims: dict
    active: dict


def _read_passport(passport_path, root, research_id):
    passport_path = passport_path.absolute()
    require(passport_path.is_relative_to(root), "Passport escapes research root")
    passport = read_object(safe_path(root, passport_path.relative_to(root).as_posix()))
    record_header(passport, research_id, "passport")
    require(passport.get("project_id") == "academic-research", "Academic project ID required")
    require(isinstance(passport.get("workflow_sha"), str) and SHA.fullmatch(passport["workflow_sha"]),
            "Invalid passport workflow SHA")
    require(passport.get("stage") in STAGES, "Invalid academic stage")
    require(passport.get("stage_status") in {"planned", "partial", "complete", "blocked", "unknown"},
            "Invalid academic stage status")
    rows(passport.get("pending_decisions"), "pending_decisions")
    nonempty(passport.get("next_step"), "next_step")
    return passport


def _inspect_artifacts(passport, root):
    artifacts = {}
    for entry in rows(passport.get("artifacts"), "artifacts"):
        entry = mapping(entry, "artifact")
        artifact_id = entry.get("id")
        require(isinstance(artifact_id, str) and ID.fullmatch(artifact_id), "Invalid artifact ID")
        require(artifact_id not in artifacts, "Duplicate artifact ID")
        require(isinstance(entry.get("sha256"), str) and DIGEST.fullmatch(entry["sha256"]), "Invalid artifact digest")
        path = safe_path(root, entry.get("path"))
        try:
            actual = sha256_hex(path.read_bytes())
        except OSError:
            actual = None
        artifacts[artifact_id] = {**entry, "current": actual == entry["sha256"]}
    return artifacts


def _evidence_refs(value, label, artifacts):
    refs = rows(value, label)
    for ref in refs:
        ref = mapping(ref, label)
        require(isinstance(ref.get("artifact_id"), str) and ref["artifact_id"] in artifacts,
                f"Unknown evidence artifact: {label}")
        nonempty(ref.get("locator"), f"{label} locator")
    return refs


def _read_claims(passport, root, research_id, artifacts):
    claims_id = passport.get("claim_ledger")
    require(isinstance(claims_id, str) and claims_id in artifacts, "Unknown claim ledger artifact")
    claim_ledger = read_object(safe_path(root, artifacts[claims_id]["path"]))
    record_header(claim_ledger, research_id, "claim ledger")
    coverage = mapping(claim_ledger.get("coverage"), "claim coverage")
    require(coverage.get("semantic_extraction") in {"unknown", "human-attested"}, "Invalid semantic coverage label")
    candidates = rows(coverage.get("unregistered_candidates"), "unregistered_candidates")
    require(all(isinstance(x, str) and x.strip() for x in candidates), "Invalid unregistered candidate")

    claims = {}
    for claim in rows(claim_ledger.get("claims"), "claims"):
        claim = mapping(claim, "claim")
        claim_id = claim.get("id")
        require(isinstance(claim_id, str) and ID.fullmatch(claim_id) and claim_id not in claims, "Invalid or duplicate claim ID")
        require(claim.get("kind") in CLAIM_CHECKS, "Invalid claim kind")
        require(isinstance(claim.get("critical"), bool), "Claim critical must be boolean")
        require(claim.get("disposition", "active") in {"active", "withdrawn"}, "Invalid claim disposition")
        if claim.get("disposition") == "withdrawn":
            nonempty(claim.get("withdrawal_reason"), "withdrawal_reason")
        nonempty(claim.get("text"), "claim text")
        _evidence_refs([claim.get("manuscript")], "claim manuscript", artifacts)
        _evidence_refs(claim.get("evidence"), "claim evidence", artifacts)
        claims[claim_id] = claim
    active_claims = {key: claim for key, claim in claims.items() if claim.get("disposition", "active") == "active"}
    return ClaimLedger(claims_id, coverage, claims, active_claims)


def _check_pass_bindings(audit, current, ledger, evidence, bindings):
    if audit["status"] not in {"passed", "not-applicable"}:
        return
    required_inputs = {ledger.artifact_id}
    # Historical audits bind an earlier claim population. They remain
    # stale records; new evidence must not retroactively alter their
    # schema requirements. Current passes still bind every input.
    if current and audit["status"] == "passed":
        bound_claims = ledger.active.values()
        if audit["check"] not in GLOBAL_CHECKS:
            bound_claims = [ledger.claims[key] for key in audit["claim_ids"]]
        for claim in bound_claims:
            required_inputs.add(claim["manuscript"]["artifact_id"])
            required_inputs.update(ref["artifact_id"] for ref in claim["evidence"])
        required_inputs.update(ref["artifact_id"] for ref in evidence)
    require(required_inputs <= set(bindings), "Audit omits required input bindings")


def _read_audits(passport, root, research_id, ledger, artifacts):
    audit_pointer = mapping(passport.get("audit_ledger"), "audit_ledger")
    require(isinstance(audit_pointer.get("sha256"), str) and DIGEST.fullmatch(audit_pointer["sha256"]),
            "Invalid audit ledger digest")
    audit_path = safe_path(root, audit_pointer.get("path"))
    audit_ledger = read_object(audit_path)
    record_header(audit_ledger, research_id, "audit ledger")
    audit_current = sha256_hex(audit_path.read_bytes()) == audit_pointer["sha256"]
    audits, superseded = {}, set()
    for audit in rows(audit_ledger.get("audits"), "audits"):
        audit = mapping(audit, "audit")
        audit_id = audit.get("id")
        require(isinstance(audit_id, str) and ID.fullmatch(audit_id) and audit_id not in audits, "Invalid or duplicate audit ID")
        require(audit.get("check") in CHECKS, "Unknown academic check")
        require(audit.get("status") in STATUSES, "Invalid audit status")
        require(audit.get("kind") in {"tool-readback", "artifact-check", "human-check", "self-report"}, "Invalid evidence kind")
        targets = identifiers(audit.get("claim_ids"), "audit claim_ids")
        require(set(targets) <= ledger.claims.keys(), "Audit references an unknown claim")
        evidence = _evidence_refs(audit.get("evidence"), "audit evidence", artifacts)
        nonempty(audit.get("reason"), "audit reason")
        findings = rows(audit.get("blocking_findings"), "blocking_findings")
        limitations = rows(audit.get("limitations"), "limitations")
        require(all(isinstance(x, str) and x.strip() for x in findings + limitations), "Invalid audit finding")
        bindings = binding_map(audit.get("input_bindings"), "audit input_bindings")
        require(set(bindings) <= set(artifacts), "Audit binds an unknown artifact")
        current = audit_current and all(artifacts[x]["current"] and artifacts[x]["sha256"] == digest
                                        for x, digest in bindings.items())
        previous = identifiers(audit.get("supersedes", []), "supersedes")
        for old in previous:
            require(old in audits and old not in superseded, "Superseded audit must be an active earlier record")
            require(audits[old]["check"] == audit["check"] and set(audits[old]["claim_ids"]) <= set(targets),
                    "Superseding audit must preserve check and claim scope")
            superseded.add(old)
        _check_pass_bindings(audit, current, ledger, evidence, bindings)
        if audit["status"] == "passed":
            require(audit["kind"] != "self-report" and bool(evidence), "Passing audit requires observable evidence")
            require(not findings, "Passing audit cannot retain blocking findings")
        audits[audit_id] = {**audit, "current": current}
    return audits, superseded, audit_current


def _submission_blockers(passport, ledger, relevant):
    blockers = []
    active_claims = ledger.active
    if not active_claims:
        blockers.append("empty-claim-registry")
    if ledger.coverage["unregistered_candidates"]:
        blockers.append("unregistered-claim-candidates")
    if passport["pending_decisions"]:
        blockers.append("pending-research-decisions")
    for audit in relevant:
        if audit["blocking_findings"] or audit["status"] in {"failed", "unknown", "not-run"}:
            blockers.append(f"unresolved-audit:{audit['id']}")
    for check in sorted(CHECKS):
        applicable = [key for key, claim in active_claims.items()
                      if check in GLOBAL_CHECKS or check in CLAIM_CHECKS[claim["kind"]]]
        candidates_for_check = [a for a in relevant if a["check"] == check and a["current"]]
        if not applicable and check not in GLOBAL_CHECKS:
            if not any(a["status"] == "not-applicable" for a in candidates_for_check):
                blockers.append(f"missing-not-applicable-record:{check}")
            continue
        if any(a["status"] == "not-applicable" for a in candidates_for_check):
            blockers.append(f"not-applicable-conflicts-with-claims:{check}")
        for claim_id in applicable:
            if not active_claims[claim_id]["evidence"]:
                blockers.append(f"claim-without-evidence:{claim_id}")
            if not any(a["status"] == "passed" and (check in GLOBAL_CHECKS or claim_id in a["claim_ids"])
                       for a in candidates_for_check):
                blockers.append(f"missing-current-pass:{check}:{claim_id}")
    return blockers


def check_records(passport_path: Path, research_root: Path, research_id: str,
                  snapshot_sha: str, submission=False) -> dict:
    """Validate explicit local files and surface stale checks without editing any record."""
    require(isinstance(research_id, str) and ID.fullmatch(research_id), "Invalid research ID")
    require(isinstance(snapshot_sha, str) and SHA.fullmatch(snapshot_sha), "Full workflow SHA required")
    root = research_root.absolute()
    passport = _read_passport(passport_path, root, research_id)
    submission = submission or passport["stage"] == "submission"
    artifacts = _inspect_artifacts(passport, root)
    ledger = _read_claims(passport, root, research_id, artifacts)
    audits, superseded, audit_current = _read_audits(passport, root, research_id, ledger, artifacts)

    issues = []
    if passport["workflow_sha"] != snapshot_sha:
        issues.append("workflow-snapshot-mismatch")
    issues.extend(f"artifact-stale-or-missing:{key}" for key, item in artifacts.items() if not item["current"])
    if not audit_current:
        issues.append("audit-ledger-stale")
    active = [audit for key, audit in audits.items() if key not in superseded]
    relevant = [a for a in active if a["check"] in GLOBAL_CHECKS or not a["claim_ids"]
                or set(a["claim_ids"]) & ledger.active.keys()]
    for audit in relevant:
        if not audit["current"]:
            issues.append(f"audit-stale:{audit['id']}")
    if ledger.coverage["semantic_extraction"] == "human-attested" and not any(
            a["check"] == "coverage" and a["kind"] == "human-check" and a["status"] == "passed" and a["current"]
            for a in relevant):
        issues.append("unsubstantiated-human-coverage-attestation")
    if submission:
        issues.extend(_submission_blockers(passport, ledger, relevant))
    blockers = list(dict.fromkeys(issues))
    return {
        "status": "blocked" if blockers else "passed", "layer": "academic-record-consistency",
        "research_id": research_id, "workflow_sha": passport["workflow_sha"],
        "stage": passport["stage"], "stage_status": passport["stage_status"],
        "submission_status": ("blocked" if blockers else "eligible-for-human-review") if submission else "not-checked",
        "registered_claims": len(ledger.claims), "critical_claims": sum(c["critical"] for c in ledger.claims.values()),
        "active_claims": len(ledger.active), "withdrawn_claims": len(ledger.claims) - len(ledger.active),
        "semantic_extraction": ledger.coverage["semantic_extraction"], "scientific_truth": "not-verified",
        "blockers": blockers,
        "artifacts": [{"id": x["id"], "current": x["current"]} for x in artifacts.values()],
        "audits": [{"id": a["id"], "check": a["check"], "status": a["status"],
                    "validity": "current" if a["current"] else "stale", "superseded": key in superseded}
                   for key, a in audits.items()],
        "mutations_authorized": False,
    }
