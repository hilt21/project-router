"""Exercise real CLI entry points without executing any external candidate."""
import contextlib
import hashlib
import io
import json
import unittest

from evals.check_skill_discovery import replay
from router import catalog, cli
from router.compiler import Compiler
from router.disclosure import disclose
from router.repository import RouterError
from tests.support import ROOT, RepositoryTestCase


class DiscoveryTests(unittest.TestCase):
    def test_replay(self):
        result = replay(ROOT)
        self.assertEqual(result["status"], "passed", result)
        self.assertFalse(result["mismatches"], result)

    def test_rank_limit_negation_boundaries_and_filters(self):
        _, entries = catalog.load(ROOT)

        def ids(query, **options):
            return [x["id"] for x in catalog.suggest(entries, query, **options)["results"]]

        many = "PRD TDD Playwright implicit state machine 重复写入"
        self.assertEqual(ids(many, limit=1), ids(many)[:1])
        self.assertEqual(len(ids(many)), 3)
        self.assertEqual(ids("只读查询，检查重复写入"), [])
        self.assertEqual(ids("不要分析隐式状态机，定位根因"), ["superpowers-debug"])
        self.assertEqual(ids("今天不上线，只改简介"), [])
        self.assertEqual(ids("Find implicit state machines"), ["pstack-domain"])
        self.assertEqual(ids("notplaywright abctdd"), [])
        self.assertEqual(ids("重试同步", project="new-project"), [])
        self.assertEqual(ids("重复写入", stage="publish"), [])
        self.assertEqual(ids("pstack-domain"), ["pstack-domain"])
        for n in (0, 6):
            with self.assertRaises(RouterError):
                ids(many, limit=n)


class DisclosureTests(RepositoryTestCase):
    def command(self, main, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = main(["--root", str(self.root), *args])
        return code, json.loads(out.getvalue())

    def test_candidate_roundtrip_has_no_instructions(self):
        code, result = self.command(catalog.main, "suggest", "--query", "重复写入")
        self.assertEqual(code, 0)
        row, = result["results"]
        self.assertEqual(set(row), {"id", "purpose", "avoid", "matched"})
        self.assertEqual(row["id"], "pstack-idempotency")
        code, details = self.command(catalog.main, "show", row["id"])
        self.assertEqual(code, 0)
        self.assertEqual(details["activation"], "none")
        self.assertEqual(details["host_verification"], "not-run")
        item, = details["results"]
        self.assertIn("/blob/" + item["commit_sha"] + "/pstack/", item["url"])
        self.assertNotIn("text", item)
        self.assertEqual(self.command(catalog.main, "show", "verify-delivery")[0], 1)
        self.assertEqual(self.command(catalog.main, "suggest", "--query", "  ")[0], 1)

    def test_invalid_signal_is_rejected(self):
        self.edit("catalog/skills/entries.yaml", "signals:\n    - PRD", "signals:\n    - ' '")
        self.assertEqual(self.command(catalog.main, "check")[0], 1)

    def active(self, mode="math", *, skill=None, digest=None, tools=True):
        args = ["--project", "academic-research", "--mode", mode, "--task", "review"]
        if tools:
            args.extend(["--capability", "github-read"])
        if skill:
            return self.command(cli.main, "skill-read", *args, "--skill", skill, "--plan-sha256", digest)
        return self.command(cli.main, "skill-index", *args)

    def test_index_read_roundtrip_and_refusals(self):
        code, index = self.active()
        self.assertEqual(code, 0)
        self.assertEqual([x["id"] for x in index["skills"]], ["audit-mathematical-rigor"])
        self.assertTrue(all("text" not in x for x in index["skills"]))
        digest = index["plan_sha256"]
        code, result = self.active(skill="audit-mathematical-rigor", digest=digest)
        self.assertEqual(code, 0)
        doc, = result["skills"]
        self.assertEqual(hashlib.sha256(doc["text"].encode()).hexdigest(), doc["sha256"])
        self.assertEqual(doc["text"], (self.root / doc["path"]).read_text())
        self.assertFalse(result["mutations_authorized"])
        self.assertEqual(result["behavioral_verification"], "not-run")
        for skill in ("pstack-domain", "research-open-source", "write-academic-manuscript",
                      "capture-router-feedback", "verify-delivery", "../BOOTSTRAP.md"):
            code, error = self.active(skill=skill, digest=digest)
            self.assertEqual(code, 1)
            self.assertIn("outside current plan", error["error"])
        code, error = self.active("scope", skill="scope-academic-research", digest=digest)
        self.assertEqual(code, 1)
        self.assertIn("Plan changed", error["error"])
        path = self.root / "routes/academic-research.md"
        path.write_text(path.read_text() + "Updated rule.\n")
        self.assertEqual(self.active(skill="audit-mathematical-rigor", digest=digest)[0], 1)

    def test_unready_never_discloses(self):
        for mode, tools, status in [("math", False, "blocked"), ("select-stage", True, "needs-input")]:
            for skill in (None, "audit-mathematical-rigor"):
                code, result = self.active(mode, tools=tools, skill=skill, digest="0" * 64)
                self.assertEqual((code, result["status"], result["skills"]), (2, status, []))

    def test_lock_and_read_time_drift(self):
        compiler = Compiler(self.root)
        plan, _ = compiler.compile("academic-research", "review", ["github-read"], "math")
        digest = disclose(compiler, plan)["plan_sha256"]
        path = self.root / "skills/audit-mathematical-rigor/SKILL.md"
        path.write_bytes(path.read_bytes() + b"\n")
        with self.assertRaisesRegex(RouterError, "after compilation"):
            disclose(compiler, plan, "audit-mathematical-rigor", digest)
        code, result = self.active()
        self.assertEqual(code, 1)
        self.assertIn("lock mismatch", result["error"])
