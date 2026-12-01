"""Receipt structure, observable evidence and feedback drafts."""
import unittest

from router import core
from tests.support import RepositoryTestCase


class ReceiptTests(RepositoryTestCase):
    def setUp(self):
        super().setUp()
        self.receipt = core.load_json(self.root, "templates/receipt.example.json")

    def test_self_report_cannot_pass(self):
        self.receipt["verification"] = [{"check": "looks good", "status": "passed", "kind": "self-report", "evidence": ["I checked"]}]
        with self.assertRaisesRegex(core.RouterError, "observable evidence"):
            core.validate_receipt(self.receipt)

    def test_empty_evidence_cannot_pass(self):
        self.receipt["verification"][0]["status"] = "passed"
        with self.assertRaisesRegex(core.RouterError, "observable evidence"):
            core.validate_receipt(self.receipt)

    def test_complete_needs_readback(self):
        self.receipt["status"] = "complete"
        with self.assertRaisesRegex(core.RouterError, "source readback"):
            core.validate_receipt(self.receipt)

    def test_unknown_source_stays_unknown(self):
        self.receipt["snapshot_sha"] = None
        self.receipt["status"] = "unknown"
        self.assertEqual(core.validate_receipt(self.receipt)["authenticity"], "not-verified")
        self.receipt["status"] = "complete"
        with self.assertRaisesRegex(core.RouterError, "unknown source"):
            core.validate_receipt(self.receipt)

    def test_secret_pattern_blocks(self):
        self.receipt["unverified"] = ["ghp_" + "a" * 30]
        with self.assertRaisesRegex(core.RouterError, "credential"):
            core.validate_receipt(self.receipt)

    def test_feedback_uses_whitelist(self):
        self.receipt["private_transcript"] = "Do not publish this text"
        body = core.feedback_body(self.receipt, "routing", "Observed a wrong route", "Select the right route", "project")
        self.assertNotIn("Do not publish", body)
        self.assertIn("new-project", body)

    def test_receipt_time_needs_timezone(self):
        self.receipt["created_at"] = "2026-10-24T12:00:00"
        with self.assertRaisesRegex(core.RouterError, "timezone"):
            core.validate_receipt(self.receipt)


if __name__ == "__main__":
    unittest.main()
