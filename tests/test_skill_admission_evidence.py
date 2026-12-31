"""Evidence receipts cannot silently become activation claims."""
import json
import tempfile
import unittest
from pathlib import Path

from evals.skill_admission import check_p2, check_p3


class SkillAdmissionEvidenceTests(unittest.TestCase):
    def test_frozen_evidence(self):
        self.assertEqual(check_p2.check()["trials"], 9)
        result = check_p3.check()
        self.assertEqual([g["passed"] for g in result["groups"].values()], [12] * 4)
        self.assertEqual(result["admitted"], 0)

    def test_tampered_preregistration(self):
        data = json.loads(check_p3.EVIDENCE.read_text())
        data["manifest"]["gates"] = "invented after the experiment"
        with tempfile.TemporaryDirectory() as d:
            evidence = Path(d) / "evidence.json"
            evidence.write_text(json.dumps(data))
            with self.assertRaises(AssertionError):
                check_p3.check(evidence)

    def test_promotion_and_missing_trial_rejected(self):
        data = json.loads(check_p3.EVIDENCE.read_text())
        with tempfile.TemporaryDirectory() as d:
            evidence = Path(d) / "evidence.json"
            data["decision"]["pstack-domain"]["admission"] = "active"
            evidence.write_text(json.dumps(data))
            with self.assertRaises(AssertionError):
                check_p3.check(evidence)
            data["decision"]["pstack-domain"]["admission"] = "candidate"
            data["results"].pop()
            evidence.write_text(json.dumps(data))
            with self.assertRaises(AssertionError):
                check_p3.check(evidence)
