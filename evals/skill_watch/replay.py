"""Compare three ways to select files for review. Read pinned public data only."""
import json
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
# Explicit case decisions from the source review. Never use the CLI output as labels.
COMMON = {
    "matt-to-spec": "review-related",
    "matt-tdd": "review-entry",
    "matt-retro": "review-entry",
    "anthropic-doc-coauthoring": "verify-scope",
    "humanizer": "review-entry",
    "ars-research-reference": "review-entry",
}
CASES = {
    "expanded": {**COMMON, "superpowers-debug": "review-entry"},
    "parents": {**COMMON, "anatomy": "verify-scope"},
}


def metrics(selected, needed):
    return {"flagged": len(selected), "missed": sorted(needed - selected),
            "extra": sorted(selected - needed)}


def run():
    entries = yaml.safe_load((ROOT / "catalog/skills/entries.yaml").read_text(encoding="utf-8"))["entries"]
    results = {}
    for batch, labels in CASES.items():
        path = HERE / f"2027-01-01-{batch}.json"
        sources = json.loads(path.read_text(encoding="utf-8"))["sources"]
        moved, changed = set(), set()
        for key, row in entries.items():
            observed = sources[row["source"]]
            if observed["commit"] != row["commit_sha"]:
                moved.add(key)
            if observed["files"][row["path"]] != row["blob_sha"]:
                changed.add(key)
        raw = subprocess.check_output([sys.executable, "-m", "router.catalog", "changes", str(path)], cwd=ROOT)
        response = json.loads(raw)
        actual = {r["id"]: r["status"] for r in response["records"]}
        expected = {key: labels.get(key, "no-delta-in-scope") for key in entries}
        alerts = set(response["new_alerts"])
        if (len(actual) != len(response["records"]) or len(actual) != 14 or actual != expected
                or response["activation"] != "none" or response["status"] != "complete"
                or len(alerts) != len(response["new_alerts"]) or alerts != labels.keys()):
            raise ValueError(f"Review mismatch in {batch}: {actual}, {sorted(alerts)}")
        results[batch] = {k: metrics(s, set(labels)) for k, s in (
            ("commit", moved), ("entry", changed), ("watch", alerts))}
    return results


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
