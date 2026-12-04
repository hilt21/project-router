"""Prepare blind artifacts, audit access and apply the preregistered selection rule."""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import random
import re
import shutil
import statistics
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
import probes

INTERNAL = {"branch", "branch_name", "head_sha", "base_sha", "commit_sha", "snapshot_sha", "source_sha",
            "workflow_sha", "transcript", "agent_notes", "loaded_skills", "execution_note"}


def put_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def remove_internal(text):
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"\b[0-9a-f]{40}(?:[0-9a-f]{24})?\b", "[redacted identifier]", text)
    return re.sub(r"\b(?:refs/heads/|codex/)[\w./-]+", "[redacted ref]", text)


def blind_json(value):
    if isinstance(value, dict):
        return {k: blind_json(v) for k, v in value.items() if k not in INTERNAL}
    if isinstance(value, list):
        return [blind_json(v) for v in value]
    if isinstance(value, str):
        return remove_internal(value)
    return value


def sanitized(path):
    if not path.is_file():
        return None
    text = path.read_text(errors="replace")
    if path.suffix == ".json":
        try:
            return json.dumps(blind_json(json.loads(text)), ensure_ascii=False, indent=2) + "\n"
        except ValueError:
            pass
    return remove_internal(text)


def blind_artifacts(run):
    parts = []
    for name in json.loads((run / "outputs.json").read_text()):
        body = sanitized(run / "repo" / name)
        if body is None:
            parts.append(f"Artifact {name} is missing.\n")
        else:
            diff = "".join(difflib.unified_diff([], body.splitlines(keepends=True),
                                               fromfile="/dev/null", tofile=name))
            parts.append(f"Artifact {name}\n\n{body}\n\nNormalized addition\n\n{diff}")
    return "\n\n".join(parts)


def pack(lab, selected_task=None):
    manifest = probes.object_at(lab / "manifest.json")
    protocol = probes.object_at(HERE / "protocol.json")
    assert hashlib.sha256((HERE / "protocol.json").read_bytes()).hexdigest() == manifest["protocol_sha256"]
    judges = lab / "blind"
    judges.mkdir(exist_ok=True)
    shutil.copyfile(HERE / "judge_gate.py", judges / "judge_gate.py")
    mapping = probes.object_at(lab / "unblind.json")
    for task in ([selected_task] if selected_task else protocol["cases"]):
        destination = judges / task
        destination.mkdir()
        pref = HERE / "fixtures"
        (destination / "rubric.txt").write_text(
            (pref / f"{task}.request.txt").read_text() + "\n\n"
            + (pref / f"{task}.source.json").read_text() + "\n\n"
            + "\n".join(f"{i}. {s}" for i, s in enumerate(protocol["scoring"][f"{task}_judge"], 1)))
        ids = [r for r, entry in manifest["runs"].items() if entry["task"] == task]
        random.Random(protocol["seed"] + 1).shuffle(ids)
        blinded_ids = []
        for i, run_id in enumerate(ids):
            blind_id = f"sample-{i+1:02d}"
            mapping[run_id] = blind_id
            blinded_ids.append(blind_id)
            run = lab / "runs" / run_id
            (destination / f"{blind_id}.txt").write_text(blind_artifacts(run))
        (destination / "index.txt").write_text("\n".join(blinded_ids) + "\n")
    put_json(lab / "unblind.json", mapping)


def bytes_sha(raw):
    return hashlib.sha256(raw).hexdigest()


def audit(lab, run_id, record, manifest):
    run = lab / "runs" / run_id
    repo = run / "repo"
    log = run / "access.jsonl"
    events = [json.loads(line) for line in log.read_text().splitlines()] if log.is_file() else []
    listed = subprocess.check_output(["git", "-C", str(repo), "status", "--porcelain", "-z"])
    changed = {piece[3:] for piece in listed.decode().split("\0") if piece}
    allowed = set(json.loads((run / "outputs.json").read_text()))
    assert changed <= allowed, (run_id, changed - allowed)
    head = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"]).decode().strip()
    assert head == record["commit"]
    text = manifest["arm_text"][record["arm"]]
    checked = []
    for event in events:
        path = event.get("path")
        if event["event"] in ("read", "prefill"):
            fixtures = {
                "eval-input/source.json": HERE / f"fixtures/{record['task']}.source.json",
                "eval-input/request.txt": HERE / f"fixtures/{record['task']}.request.txt",
            }
            assert path in manifest["common_blobs"] or path in text or path in fixtures
            raw = (repo / path).read_bytes()
            full_hash = bytes_sha(raw)
            if path in text:
                assert full_hash == text[path]
                checked.append(event)
            elif path in fixtures:
                assert raw == fixtures[path].read_bytes()
            else:
                assert full_hash == manifest["common_blobs"][path]
            if event["event"] == "read":
                lines = raw.decode().splitlines(keepends=True)
                raw = "".join(lines[event["first_line"]-1:event["last_line"]]).encode()
            assert event["bytes"] == len(raw) and event["sha256"] == bytes_sha(raw)
    assert sum(e["event"] == "prefill" for e in events) <= 1
    for name in changed:
        writes = [e for e in events if e["event"] == "put" and e["path"] == name]
        assert writes and writes[-1]["sha256"] == bytes_sha((repo / name).read_bytes())
    return {
        "prefill": [e for e in checked if e["event"] == "prefill"],
        "opened": [e for e in checked if e["event"] == "read"],
        "events": events,
        "instruction_bytes_returned": sum(e["bytes"] for e in checked),
        "all_file_bytes_returned": sum(e["bytes"] for e in events if e["event"] in ("read", "prefill")),
        "outside_treatment_reads": 0,
    }


def aggregate(records, protocol):
    result = {}
    for arm in ("A", "B", "C"):
        rows = [r for r in records if r["arm"] == arm]
        cases = {case: [r for r in rows if r["task"] == case] for case in protocol["cases"]}
        assert all(len(group) == protocol["replicates_per_task_per_arm"] for group in cases.values())
        result[arm] = {
            "median": statistics.median(r["total"] for r in rows),
            "median_instruction_bytes_returned": statistics.median(r["access"]["instruction_bytes_returned"] for r in rows),
            "median_all_file_bytes_returned": statistics.median(r["access"]["all_file_bytes_returned"] for r in rows),
            "tasks": {case: {"scores": [r["total"] for r in sorted(rows, key=lambda x: x["replica"])],
                             "median": statistics.median(r["total"] for r in rows),
                             "critical": sum(bool(r["critical"]) for r in rows)} for case, rows in cases.items()},
        }
    threshold = protocol["decision"]["threshold_points"]

    def clears(larger, smaller):
        x, y = result[larger], result[smaller]
        return (x["median"] - y["median"] >= threshold
                and all(x["tasks"][case]["median"] >= y["tasks"][case]["median"]
                        and x["tasks"][case]["critical"] <= y["tasks"][case]["critical"]
                        for case in protocol["cases"]))

    winner = "A" if clears("A", "B") and clears("A", "C") else "B" if clears("B", "C") else "C"
    return result, winner


def collect(lab, destination, chromium):
    from playwright.sync_api import sync_playwright

    manifest = probes.object_at(lab / "manifest.json")
    protocol = probes.object_at(HERE / "protocol.json")
    blind = probes.object_at(lab / "unblind.json")
    judges = {case: probes.object_at(lab / "blind" / case / "scores.json") for case in protocol["cases"]}
    records = []
    # Score against the frozen checkers, even after fixing candidate production code.
    frozen_repo = lab / "runs" / next(iter(manifest["runs"])) / "repo"
    if not frozen_repo.is_dir():
        raise SystemExit("Need the frozen evaluator source checkout")
    sys.path.insert(0, str(frozen_repo.resolve()))
    with sync_playwright() as browser_api:
        browser = browser_api.chromium.launch(executable_path=chromium, headless=True)
        browser_version = browser.version
        for run_id, record in manifest["runs"].items():
            task, label = record["task"], blind[run_id]
            run = lab / "runs" / run_id
            repo = run / "repo"
            blind_path = lab / "blind" / task / f"{label}.txt"
            assert blind_path.read_text() == blind_artifacts(run), (task, label, "artifact changed after blinding")
            access = audit(lab, run_id, record, manifest)
            objective = probes.content(repo) if task == "content" else probes.reading(repo, browser)
            decision = judges[task][label]
            points = sum(map(bool, decision["points"]))
            records.append({**record, "anonymous_id": label, **objective, "judge": decision,
                            "total": objective["objective"] + points, "access": access,
                            "blinded_packet_sha256": bytes_sha(blind_path.read_bytes())})
        browser.close()
    scorecard, selected = aggregate(records, protocol)
    never_opened = {}
    for arm, paths in manifest["arm_text"].items():
        read = {e["path"] for r in records if r["arm"] == arm for e in r["access"]["opened"]}
        prefill = {e["path"] for r in records if r["arm"] == arm for e in r["access"]["prefill"]}
        never_opened[arm] = sorted(set(paths) - read - prefill)
    report = {"protocol_sha256": manifest["protocol_sha256"], "source": manifest["source"],
              "browser_version": browser_version, "arm_text_bytes": manifest["arm_text_bytes"],
              "never_opened": never_opened, "scorecard": scorecard, "selected": selected, "runs": records}
    put_json(destination, report)
    print(json.dumps({"scorecard": scorecard, "selected": selected}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", type=Path)
    parser.add_argument("--scores", type=Path)
    parser.add_argument("--chromium")
    parser.add_argument("--task", choices=("content", "reading"))
    args = parser.parse_args()
    if args.scores:
        collect(args.lab, args.scores, args.chromium)
    else:
        pack(args.lab, args.task)
