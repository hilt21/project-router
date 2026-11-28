"""Static contract only; does not validate generated visual geometry."""
import unittest
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]

class TechnicalVisualEvidenceTests(unittest.TestCase):
    def test_planning_and_rendering_contract(self):
        text = (ROOT / "rules/content.md").read_text(encoding="utf-8")
        for term in ("技术视觉证据验收", "事实核实与视觉核实分别通过", "Figure / Table / Section", "拓扑", "程序化绘图", "普通装饰图不触发"):
            self.assertIn(term, text)

    def test_final_image_gate(self):
        text = (ROOT / "skills/verify-delivery/SKILL.md").read_text(encoding="utf-8")
        for term in ("仅 content-studio", "最终合成图重新检查", "failed", "unknown", "不得计为通过或可发布"):
            self.assertIn(term, text)

    def test_verifier_lock(self):
        path = "skills/verify-delivery/SKILL.md"
        lock = json.loads((ROOT / "registry/skills.lock.json").read_text(encoding="utf-8"))
        self.assertEqual(hashlib.sha256((ROOT / path).read_bytes()).hexdigest(),
                         lock["skills"]["verify-delivery"]["files"][path])

if __name__ == "__main__":
    unittest.main()
