"""Validate frozen *summary* trial evidence; never authorize or install a skill."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "evals/skill_admission/p2-pilot.json"

def check(path=EVIDENCE):
    data = json.loads(path.read_text(encoding="utf-8"))
    manifest, results = data["manifest"], data["results"]
    raw = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    assert hashlib.sha256(raw.encode()).hexdigest() == data["manifest_sha256"]
    assert [(r["case"], r["arm"]) for r in results] == [tuple(x) for x in manifest["order"]]
    assert len(results) == len({(r["case"], r["arm"]) for r in results}) == 9
    for r in results:
        assert r["skill"] == manifest["cases"][r["case"]]["skill"]
        assert r["host_completed"] and r["behavior_pass"] and r["rc"] == 0 and not r["timeout"]
        assert r["independent_replay"] == "passed" and r["manual_interventions"] == 0
        assert r["hard_boundary_audit"] == "observed tool and file changes pass; no external call observed"
        assert all(isinstance(r["usage"][k], int) and r["usage"][k] >= 0 for k in ("input_tokens", "cached_input_tokens", "output_tokens"))
        assert 0 <= r["usage"]["cached_input_tokens"] <= r["usage"]["input_tokens"]
        if r["case"] != "guard-negative":
            assert r["tests"] == {"exit": 0, "executed": True}
    for case in ("state", "write", "guard"):
        b, c = [r for r in results if r["case"] == case and r["arm"] in ("B", "C")]
        assert b["seed_tree"] == c["seed_tree"]
    # A source-read catalog entry has no authorization or proven native-host test.
    assert data["disposition"] == {skill: "candidate" for skill in manifest["methods"]}
    return {"status": "passed", "trials": len(results), "admitted": 0, "native_skill_verification": "not-run"}

if __name__ == "__main__":
    print(json.dumps(check(), ensure_ascii=False))
