"""Compare a recorded baseline, legacy search on new entries and bounded discovery."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from router import catalog
from router.repository import load_json, load_yaml, require, sha256_hex


def score(cases, answers):
    true = returned = needed = exact = false_alarms = 0
    for case, answer in zip(cases, answers, strict=True):
        expected = set(case["expected"])
        true += len(expected.intersection(answer))
        returned += len(answer)
        needed += len(expected)
        exact += expected == set(answer)
        false_alarms += int(not expected and bool(answer))
    return dict(exact=exact, false_alarms=false_alarms, correct=true, returned=returned, needed=needed,
                precision=true / returned if returned else None, recall=true / needed if needed else None)


def size(response):
    return len((json.dumps(response, ensure_ascii=False, indent=2) + "\n").encode())


def replay(root):
    path = "evals/skill-discovery.yaml"
    suite = load_yaml(root, path)
    recorded = load_json(root, "evals/skill-discovery-baseline.json")
    require(recorded["commit"] == suite["baseline"] and
            recorded["query_file_sha256"] == sha256_hex((root / path).read_bytes()), "Baseline mismatch")
    sources, entries = catalog.validate(root)
    cases = suite["cases"]
    original, legacy, new, sizes, details = [], [], [], [], []
    for case in cases:
        query = case["query"]
        original.append(recorded["nonempty"].get(query, []))
        legacy.append([r["id"] for r in catalog.search(sources, entries, query=query)["results"]])
        summary = catalog.suggest(entries, query)
        ids = [r["id"] for r in summary["results"]]
        new.append(ids)
        sizes.append(size(summary))
        details.append(sum(size(catalog.search(sources, entries, entry_id=k)) for k in ids))
    old, control, trial = (score(cases, rows) for rows in (original, legacy, new))
    matched = [i for i, ids in enumerate(new) if ids]
    within_budget = all(sizes[i] < details[i] for i in matched) and max(map(len, new)) <= 3
    passed = (trial["recall"] > control["recall"] and trial["precision"] >= (control["precision"] or 0)
              and not trial["false_alarms"] and within_budget)
    return dict(status="passed" if passed else "failed", host_verification="not-run", cases=len(cases),
                baseline=old, expanded_find=control, suggest=trial,
                mismatches=[c["query"] for c, ids in zip(cases, new) if set(c["expected"]) != set(ids)],
                max_results=max(map(len, new)), max_bytes=max(sizes),
                matched_summary_bytes=sum(sizes[i] for i in matched), matched_show_bytes=sum(details),
                query_bytes=sizes)


if __name__ == "__main__":
    result = replay(ROOT)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(0 if result["status"] == "passed" else 2)
