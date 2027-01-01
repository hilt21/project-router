"""Replay pinned observations offline, including incomplete and adversarial responses."""
import copy
import json
import unittest
from collections import Counter
from urllib.error import HTTPError

from evals.skill_watch.replay import run
from router import catalog
from router.repository import RouterError
from router.skill_watch import compare, inventory
from scripts.observe_skill_sources import observe
from tests.support import ROOT


class WatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, entries = catalog.validate(ROOT)
        cls.records = inventory(ROOT, entries["entries"])
        cls.example = json.loads((ROOT / "evals/skill_watch/2027-01-01-expanded.json").read_text())

    def setUp(self):
        self.current = copy.deepcopy(self.example)
        self.source = self.records["matt-to-spec"]["source"]
        self.repo = self.current["sources"][self.source]

    def result(self, key="matt-to-spec"):
        result = compare(self.records, self.current, self.example)
        return next(x for x in result["records"] if x["id"] == key)

    def test_frozen_scope_and_decisions(self):
        roles = Counter(role for r in self.records.values() for role, _ in r["paths"].values())
        self.assertEqual(roles, {"entry": 14, "license": 14, "related": 58})
        result = compare(self.records, self.current)
        self.assertEqual(result["counts"], {"review-entry": 5, "review-related": 1,
                                            "verify-scope": 1, "no-delta-in-scope": 7})
        self.assertEqual(len(result["new_alerts"]), 7)
        self.assertEqual(self.result()["status"], "review-related")
        self.assertEqual(self.result("anthropic-doc-coauthoring")["changes"][0]["reason"], "unresolved")
        self.assertEqual(self.result("ars-research-reference")["status"], "review-entry")
        self.assertEqual(result["activation"], "none")

    def test_alerts_ignore_commit_churn_but_not_further_changes(self):
        self.repo["commit"] = "1" * 40
        result = compare(self.records, self.current, self.example)
        self.assertEqual((len(result["records"]), result["new_alerts"]), (14, []))
        path = self.result()["changes"][0]["path"]
        self.repo["files"][path] = "2" * 40
        self.assertEqual(compare(self.records, self.current, self.example)["new_alerts"], ["matt-to-spec"])
        self.repo["files"][path] = "NOT_FOUND"
        self.assertEqual(self.result()["status"], "verify-scope")
        del self.repo["files"][path]
        self.assertEqual(self.result()["status"], "unverified")

    def test_identity_scope_and_partial_reads(self):
        self.repo["repository"] = "mattpocock/new-name"
        self.assertEqual(self.result()["flags"], ["renamed"])
        self.repo.update(repository="someone/skills", archived=True)
        self.assertEqual(self.result()["flags"], ["owner-changed", "archived"])
        self.repo["id"] += 1
        self.assertEqual(self.result()["status"], "unverified")
        del self.current["sources"][self.source]
        self.assertEqual(compare(self.records, self.current)["status"], "partial")

    def test_previous_evidence_cannot_mask_outage(self):
        self.current["sources"][self.source] = {"error": "HTTP 503"}
        row = self.result()
        self.assertEqual(row["status"], "unverified")
        self.assertIsNone(row["observed"])
        self.assertEqual(row["previous_observation"]["commit"], self.repo["commit"])
        self.assertEqual(row["previous_observation"]["status"], "review-related")
        self.assertEqual(compare(self.records, self.current, self.current)["new_alerts"], [])

    def test_historical_review_decisions(self):
        for result in run().values():
            self.assertEqual(result["watch"], {"flagged": 7, "missed": [], "extra": []})
            self.assertEqual(result["entry"]["missed"], ["anthropic-doc-coauthoring", "matt-to-spec"])

    def test_conflicting_observations_never_clear_review(self):
        change = self.result()["changes"][0]
        self.repo["files"][change["path"]] = change["reviewed_blob"]
        row = self.result()
        self.assertEqual(row["status"], "unverified")
        self.assertEqual(row["changes"][0]["reason"], "conflicting-evidence")
        self.assertIn(row["id"], compare(self.records, self.current, self.example)["new_alerts"])
        partial = copy.deepcopy(self.example)
        del partial["sources"][self.source]["files"]["LICENSE"]
        self.assertEqual(compare(self.records, self.current, partial)["status"], "partial")
        self.repo["commit"] = self.records[row["id"]]["reviewed"]
        self.assertEqual(self.result()["status"], "no-delta-in-scope")
        self.repo["files"][change["path"]] = "NOT_FOUND"
        self.assertEqual(compare(self.records, self.current)["status"], "partial")

    def test_identity_type_and_timezone(self):
        self.repo["id"] = float(self.repo["id"])
        self.assertEqual(self.result()["flags"], ["identity-mismatch"])
        self.current["observed_at"] = "2027-01-01T11:30:00"
        with self.assertRaises(RouterError):
            compare(self.records, self.current)

    def test_old_sample_is_incomplete_for_expanded_scope(self):
        old = json.loads((ROOT / "evals/skill_watch/2027-01-01.json").read_text())
        result = compare(self.records, old)
        self.assertEqual(result["counts"]["unverified"], 1)
        ars = next(r for r in result["records"] if r["id"] == "ars-research-reference")
        self.assertEqual(sum(c["reason"] == "unknown" for c in ars["changes"]), 2)
        changes = self.result(ars["id"])["changes"]
        self.assertTrue(any(c["path"].endswith("/announce-ars-loaded.sh") for c in changes))

    def test_license_and_chronology(self):
        self.repo["commit"] = "3" * 40
        self.repo["files"]["LICENSE"] = "3" * 40
        self.assertEqual(self.result()["status"], "verify-scope")
        earlier = dict(self.example, observed_at="2027-01-01T08:00:00+08:00")
        later = dict(self.example, observed_at="2027-01-01T01:00:00Z")
        with self.assertRaises(RouterError):
            compare(self.records, earlier, later)

    def test_observer_replay_and_incomplete_trees(self):
        responses = {}
        for source, row in self.current["sources"].items():
            prefix = "/repositories/" + source[3:]
            responses[prefix] = dict(id=row["id"], full_name=row["repository"], archived=row["archived"],
                                     private=False, default_branch="test/branch")
            tree = "d" * 40
            responses[prefix + "/commits/test%2Fbranch"] = dict(sha=row["commit"], commit={"tree": {"sha": tree}})
            items = [dict(path=k, sha=v, type="blob", mode="100644")
                     for k, v in row["files"].items() if v != "NOT_FOUND"]
            responses[f"{prefix}/git/trees/{tree}?recursive=1"] = dict(sha=tree, truncated=False, tree=items)
        calls = []
        def fetch(path):
            calls.append(path)
            return responses[path]

        self.assertEqual(observe(self.records, fetch)["sources"], self.current["sources"])
        self.assertEqual(len(calls), 21)
        first = calls[2]
        for fault in ({"truncated": True}, {"tree": None}, {"sha": "e" * 40}):
            old = responses[first]
            responses[first] = dict(old, **fault)
            self.assertEqual(compare(self.records, observe(self.records, fetch))["status"], "partial")
            responses[first] = old
        responses[first]["tree"][0]["mode"] = "120000"
        self.assertEqual(compare(self.records, observe(self.records, fetch))["status"], "partial")

    def test_rate_limit_stops_scan(self):
        calls = []
        def limited(path):
            calls.append(path)
            raise HTTPError(path, 429, "stop", {}, None)

        report = compare(self.records, observe(self.records, limited))
        self.assertEqual(len(calls), 1)
        self.assertEqual(report["counts"], {"unverified": 14})
