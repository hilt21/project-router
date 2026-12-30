"""Replay the nine frozen previews with and without the calculator fault."""
import json
import re
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from router.reading import check_handoff
from router.repository import RouterError, sha256_hex

ROOT = Path(__file__).resolve().parents[1]


def replay(browser):
    source = json.loads((ROOT / "templates/reading-source.example.json").read_text())
    archive = ROOT / "evals/context_audit/artifacts.jsonl"
    tested = 0
    with TemporaryDirectory() as tmp:
        directory = Path(tmp)
        for line in archive.read_text().splitlines():
            sample = json.loads(line)
            if sample["task"] != "reading":
                continue
            html = sample["files"]["preview.html"]
            broken, count = re.subn(r"Number\(quantity.value\) \* (2|defectsPerDevice)", "20", html)
            assert count == 1
            for fail, page in [(False, html), (True, broken)]:
                (directory / "preview.html").write_text(page)
                record = {"id": "defect-calculator", "disposition": "rebuilt",
                          "target": "preview.html#defect-calculator", "display": "passed",
                          "display_evidence": ["fixture"], "behavior": "passed",
                          "behavior_evidence": ["fixture"], "artifact_sha256": sha256_hex(page.encode())}
                handoff = {"reading_id": source["reading_id"], "publication": "draft", "expressions": [record]}
                try:
                    result = check_handoff(source, handoff, artifact_root=directory, accept=True, browser=browser)
                except RouterError as exc:
                    if not fail or "Unexpected interaction result" not in str(exc):
                        raise
                else:
                    assert not fail and result["tested_interactions"] == ["defect-calculator"]
            tested += 1
    assert tested == 9
    print(json.dumps({"accepted": tested, "constant_output_rejected": tested}))


if __name__ == "__main__":
    replay(sys.argv[1])
