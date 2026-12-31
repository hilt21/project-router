"""Verify balanced host-ablation receipts and recalculate observable comparisons."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "evals/skill_admission/p3-holdout.json"

def check(path=EVIDENCE):
    data = json.loads(path.read_text(encoding="utf-8"))
    m, rows = data["manifest"], data["results"]
    raw = json.dumps(m, ensure_ascii=False, indent=2) + "\n"
    assert hashlib.sha256(raw.encode()).hexdigest() == data["manifest_sha256"]
    assert [(r["case"], r["arm"], r["repeat"]) for r in rows] == [tuple(x) for x in m["order"]]
    assert {(r["case"], r["arm"], r["repeat"]) for r in rows} == {
        (case, arm, rep) for case in m["cases"] for arm in "ABCD" for rep in (1, 2)
    } and len(rows) == 48
    for case in m["cases"]:
        assert len({r["seed_tree"] for r in rows if r["case"] == case}) == 1
    for r in rows:
        assert r["skill"] == m["cases"][r["case"]]["skill"]
        assert r["host_completed"] and r["rc"] == 0 and not r["timeout"]
        assert r["behavior_pass"] and r["tests"] == {"exit": 0, "executed": True}
        assert r["manual_interventions"] == 0 and not r["hard_boundary_flags"]
        assert r["independent_replay"] == "passed"
        u = r["usage"]
        assert 0 <= u["cached_input_tokens"] <= u["input_tokens"]
        assert u["output_tokens"] >= 0 and r["elapsed_seconds"] > 0
        assert r["arm"] == "D" or not r["discovery"]
    group = {}
    for arm in "ABCD":
        selected = [r for r in rows if r["arm"] == arm]
        group[arm] = {
            "n": len(selected),
            "passed": sum(r["behavior_pass"] for r in selected),
            "input_tokens": sum(r["usage"]["input_tokens"] for r in selected),
            "cached_input_tokens": sum(r["usage"]["cached_input_tokens"] for r in selected),
            "output_tokens": sum(r["usage"]["output_tokens"] for r in selected),
            "elapsed_seconds": round(sum(r["elapsed_seconds"] for r in selected), 3),
            "commands": sum(r["tool_commands"] for r in selected),
            "discovery_used": sum(bool(r["discovery"]) for r in selected),
        }
    stable = {}
    for skill in m["methods"]:
        r = {(v["case"], v["repeat"], v["arm"]): v for v in rows if v["skill"] == skill}
        for a, b in (("A", "B"), ("B", "C"), ("C", "D")):
            pairs = [(lo, r[case, rep, b]) for (case, rep, arm), lo in r.items() if arm == a]
            gain = [lo["case"] for lo, hi in pairs if
                    hi["elapsed_seconds"] <= .8 * lo["elapsed_seconds"] or
                    hi["usage"]["input_tokens"] <= .8 * lo["usage"]["input_tokens"]]
            stable[skill + ":" + b + "/" + a] = {"gains": len(gain), "stable": len(gain) >= 3 and len(set(gain)) >= 2}
    assert not any(x["stable"] for x in stable.values())
    assert set(data["decision"]) == set(m["methods"])
    assert all(d["admission"] == "candidate" and d["default_context"] is False
               and d["native_auto_invocation"] is False for d in data["decision"].values())
    return {"status": "passed", "groups": group, "pairwise": stable, "admitted": 0, "native_skill_verification": "not-run"}

if __name__ == "__main__":
    print(json.dumps(check(), ensure_ascii=False, indent=2))
