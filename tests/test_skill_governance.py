"""Exercise provenance, opt-in navigation and offline monitoring at the CLI boundary."""
import contextlib
import io
import json

from router import catalog
from router.compiler import Compiler
from router.routing import route_config
from tests.support import RepositoryTestCase


class GovernanceTests(RepositoryTestCase):
    def command(self, *args, code=0):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
            result = catalog.main(["--root", str(self.root), *args])
        self.assertEqual(result, code, stream.getvalue())
        return json.loads(stream.getvalue())

    def test_missing_local_provenance_fails(self):
        self.command("check")
        (self.root / "templates/academic/claims.example.json").unlink()
        self.assertIn("claims.example", self.command("check", code=1)["error"])

    def test_provenance_coverage(self):
        self.edit("registry/academic-references.yaml", "source_verification_agent.md", "other_agent.md")
        self.assertIn("Unwatched provenance path", self.command("check", code=1)["error"])

    def test_missing_trial_fails(self):
        (self.root / "evals/skill_admission/p3-holdout.json").unlink()
        self.assertIn("p3-holdout", self.command("check", code=1)["error"])

    def test_candidate_research_is_not_activation(self):
        for key in ("pstack-domain", "pstack-idempotency", "pstack-structure"):
            view = self.command("show", key)
            self.assertEqual((view["activation"], view["host_verification"]), ("none", "not-run"))
            record = view["results"][0]["assessment"]
            self.assertEqual(record["scope"], "method-summary")
            self.assertEqual(record["outcome"], "no-stable-gain")
            self.assertTrue(record["report"].endswith("QA_SKILL_ADMISSION.md"))
        self.assertNotIn("assessment", self.command("suggest", "--query", "幂等")["results"][0])

    def test_local_first_and_no_cross_mode(self):
        args = ("guide", "--project", "academic-research", "--mode", "experiment")
        self.assertEqual(self.command(*args, code=2)["skills"], [])
        view = self.command(*args, "--capability", "github-read")
        self.assertEqual([s["id"] for s in view["skills"]], ["validate-research-experiments"])
        self.assertEqual(view["research_candidates"], [])
        self.command("guide", "--project", "academic-research", "--mode", "curate", code=1)

    def test_reading_pilot_is_explicit(self):
        args = ("guide", "--project", "interactive-reading", "--capability", "github-read")
        self.assertEqual(self.command(*args, "--mode", "curate")["research_candidates"], [])
        pilot = (*args, "--research", "浏览器验收")
        self.assertEqual(self.command(*pilot, "--mode", "read")["research_candidates"], [])
        view = self.command(*pilot, "--mode", "curate")
        self.assertEqual([x["id"] for x in view["research_candidates"]], ["anthropic-webapp-testing"])
        self.assertIn("reading-check", view["delivery_checks"])
        self.assertEqual(view["skills"], [])
        self.assertFalse(view["mutations_authorized"])
        self.assertEqual(self.command("suggest", "--query", "浏览器验收", "--project", "interactive-reading")["results"], [])

    def test_reading_extension_requires_explicit_selection(self):
        args = ("guide", "--project", "interactive-reading", "--mode", "curate",
                "--capability", "github-read", "--research")
        for query in ("只翻译「浏览器验收」", "摘录原文「交付证据」，禁止验证",
                      "不要做浏览器验收，只检查错别字", "整理入站后做浏览器验收，检查手机端计算结果",
                      "对照伴读源材料核验交付证据", "pstack-domain"):
            with self.subTest(query=query):
                self.assertEqual(self.command(*args, query)["research_candidates"], [])
        for query in ("交付前核验", "superpowers-verify"):
            view = self.command(*args, query)
            self.assertEqual([x["id"] for x in view["research_candidates"]], ["superpowers-verify"])

    def test_watch_cli_degraded_and_repeated(self):
        path = "evals/skill_watch/2027-01-01-expanded.json"
        snapshot = self.root / path
        result = self.command("changes", str(snapshot), "--previous", str(snapshot))
        self.assertEqual(result["new_alerts"], [])
        self.assertEqual(len(result["records"]), 14)
        data = json.loads(snapshot.read_text())
        data["sources"].pop("gh-1148788086")
        snapshot.write_text(json.dumps(data))
        self.assertEqual(self.command("changes", str(snapshot), code=2)["counts"]["unverified"], 3)

    def test_invalid_snapshot_cannot_override_evidence(self):
        sample = self.root / "evals/skill_watch/2027-01-01-expanded.json"
        path = self.root / "invalid.json"
        path.write_text(sample.read_text().replace('"archived": false', '"archived": true, "archived": false', 1))
        self.assertIn("Repeated", self.command("changes", str(path), code=1)["error"])
        path.write_text("null")
        self.command("changes", str(sample), "--previous", str(path), code=1)

    def test_every_default_packet_independent_of_catalog(self):
        def packets():
            cc = Compiler(self.root)
            return {(p, m): cc.compile(p, "probe", cc.cfg["capabilities"], m)[1]
                    for p in cc.cfg["routes"] for m in route_config(self.root, p)["modes"]}
        before = packets()
        (self.root / "catalog/skills").rename(self.root / "catalog/offline")
        self.assertEqual(before, packets())
