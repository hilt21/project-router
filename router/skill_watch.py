"""Compare observed GitHub file identities with the reviewed scope. No network or writes."""
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import PurePosixPath

from .repository import REPOSITORY, SHA, load_json, load_yaml, require, safe_path


def read_snapshot(path):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            require(key not in obj, f"Repeated observation field: {key}")
            obj[key] = value
        return obj

    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    require(isinstance(data, dict), "Expected a skill observation snapshot")
    return data


def _sha(value):
    return isinstance(value, str) and SHA.fullmatch(value) is not None


def inventory(root, entries):
    """Use existing source receipts for entry and license pins. Watch only declared extras."""
    config = load_yaml(root, "catalog/skills/watch.yaml")
    readings = load_json(root, "catalog/skills/reviews/source-readings.json")["entries"]
    require(config["schema_version"] == 1 and set(config["entries"]) == set(entries),
            "Watch scope must cover every candidate")
    records = {}
    for key, entry in entries.items():
        spec = config["entries"][key]
        require(spec["reviewed"] == entry["commit_sha"] and set(spec) <= {"reviewed", "related", "license"},
                f"Recheck watch scope at the reviewed commit: {key}")
        receipt = readings[key]
        license_read = receipt.get("license_read")
        licenses = spec.get("license", {})
        if license_read:
            require(not licenses, f"Redundant license pin: {key}")
            licenses = {license_read["path"]: license_read["blob_sha"]}
        require(licenses, f"Declare a license path even if unresolved: {key}")
        paths = {}
        for role, files in (("entry", {entry["path"]: entry["blob_sha"]}),
                            ("license", licenses), ("related", spec.get("related", {}))):
            for path, pin in files.items():
                safe_path(root, path)
                require(path not in paths and str(PurePosixPath(path)) == path and
                        (_sha(pin) or pin == "NOT_FOUND"), f"Invalid watch path or pin: {key}/{path}")
                paths[path] = (role, pin)
        if entry.get("provenance"):
            origin = load_yaml(root, entry["provenance"])
            require(origin["source"]["repository"] == receipt["repository"]
                    and origin["source"]["commit_sha"] == entry["commit_sha"],
                    f"Different provenance baseline: {key}")
            for item in origin["mechanisms"]:
                path = item["source_path"]
                require(path in paths and _sha(paths[path][1]),
                        f"Unwatched provenance path: {key}/{path}")
        records[key] = dict(source=entry["source"], repository=receipt["repository"],
                            reviewed=entry["commit_sha"], paths=paths)
    return records


def _compare(row, observed, previous=None):
    if not isinstance(observed, dict) or "error" in observed:
        return "unverified", ["source-unavailable"], []
    if type(observed.get("id")) is not int or observed["id"] != int(row["source"][3:]):
        return "unverified", ["identity-mismatch"], []
    name = observed.get("repository")
    if not (isinstance(name, str) and REPOSITORY.fullmatch(name)
            and _sha(observed.get("commit")) and type(observed.get("archived")) is bool
            and isinstance(observed.get("files"), dict)):
        return "unverified", ["invalid-observation"], []
    flags, changes = [], []
    if name != row["repository"]:
        flags.append("owner-changed" if name.split("/")[0] != row["repository"].split("/")[0]
                     else "renamed")
    if observed["archived"]:
        flags.append("archived")
    # A commit fixes file identities. Missing evidence may be filled in, but
    # two different known values for the same commit and path cannot both hold.
    prior = {}
    if previous and previous.get("commit") == observed["commit"]:
        prior = previous["files"]
    for path, (role, old) in row["paths"].items():
        new = observed["files"].get(path)
        before = prior.get(path)
        if ((_sha(new) or new == "NOT_FOUND") and
                ((observed["commit"] == row["reviewed"] and old != new) or
                 ((_sha(before) or before == "NOT_FOUND") and before != new))):
            reason = "conflicting-evidence"
        elif new == "NOT_FOUND":
            reason = "unresolved" if old == new else "missing-or-moved"
        elif not _sha(new):
            reason, new = "unknown", None
        elif old == new:
            continue
        else:
            reason = "appeared" if old == "NOT_FOUND" else "changed"
        changes.append(dict(path=path, role=role, reason=reason, reviewed_blob=old, observed_blob=new))
    if any(c["reason"] in ("unknown", "conflicting-evidence") for c in changes):
        status = "unverified"
    elif flags or any(c["role"] == "license" or c["reason"] in ("missing-or-moved", "unresolved")
                      for c in changes):
        status = "verify-scope"
    elif any(c["role"] == "entry" for c in changes):
        status = "review-entry"
    else:
        status = "review-related" if changes else "no-delta-in-scope"
    return status, flags, changes


def _instant(value):
    instant = datetime.fromisoformat(value)
    require(instant.tzinfo is not None or value == instant.date().isoformat(),
            "Observation timestamp needs a UTC offset or a calendar date")
    # Day-only receipts represent the beginning of that UTC day.
    return instant if instant.tzinfo else instant.replace(tzinfo=timezone.utc)


def compare(records, snapshot, previous=None):
    """Compute a view relative to reviewed pins, with alerts relative to the previous observation."""
    for obj in (snapshot, previous):
        if obj is not None:
            require(isinstance(obj, dict) and type(obj.get("schema_version")) is int
                    and obj["schema_version"] == 1 and isinstance(obj.get("sources"), dict),
                    "Expected a skill observation snapshot")
            _instant(obj["observed_at"])
    if previous is not None:
        require(_instant(previous["observed_at"]) <= _instant(snapshot["observed_at"]), "Previous snapshot is newer")
    counts, rows, alerts = Counter(), [], []
    for key, row in records.items():
        source = row["source"]
        observed = snapshot["sources"].get(source)
        old = previous["sources"].get(source) if previous is not None else None
        prior = _compare(row, old) if previous is not None else None
        # A partial snapshot can still contain known values for individual paths.
        usable = prior and (prior[0] != "unverified" or prior[2])
        status, flags, changes = _compare(row, observed, old if usable else None)
        counts[status] += 1
        current = observed if isinstance(observed, dict) else {}
        record = dict(id=key, source=source, status=status, flags=flags, changes=changes,
                      repository=row["repository"], observed_repository=current.get("repository"),
                      reviewed=row["reviewed"], observed=current.get("commit"))
        rows.append(record)
        if status == "no-delta-in-scope":
            continue
        if previous is not None:
            if status == "unverified" and prior[0] != "unverified":
                record["previous_observation"] = dict(observed_at=previous["observed_at"],
                                                      repository=old["repository"], commit=old["commit"],
                                                      status=prior[0])
            if (prior == (status, flags, changes)
                    and (old.get("repository") if isinstance(old, dict) else None) == record["observed_repository"]):
                continue
        alerts.append(key)
    return dict(schema_version=1, observed_at=snapshot["observed_at"], activation="none",
                status="partial" if counts["unverified"] else "complete", counts=dict(counts),
                new_alerts=alerts, records=rows)
