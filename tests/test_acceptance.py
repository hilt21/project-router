"""Adversarial delivery records, checked against independent scope and files."""
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from router.acceptance import check_content_scope
from router.content import check_content
from router.reading import check_handoff
from router.repository import RouterError, sha256_hex

TEMPLATES = Path(__file__).resolve().parents[1] / "templates"


class ScopeTests(unittest.TestCase):
    def test_draft_and_topics_need_their_actual_deliverables(self):
        for stage in ("draft", "topics"):
            with self.subTest(stage=stage), self.assertRaises(RouterError):
                check_content({"schema_version": 1, "stage": stage, "posts": [{"channel": "wechat"}]})
        post = {"channel": "wechat", "title_candidates": ["为何值得关注"]}
        self.assertEqual(check_content({"schema_version": 1, "stage": "topics", "posts": [post]})["status"], "passed")

    def test_requested_channels_stage_title_range_and_evidence_are_not_self_selected(self):
        scope = json.loads((TEMPLATES / "content-scope.example.json").read_text())
        scope["evidence_copy"] = False
        post = {"channel": "wechat", "body": "甲" * 55}
        data = {"schema_version": 1, "stage": "draft", "posts": [post]}
        with self.assertRaisesRegex(RouterError, "channels"):
            check_content_scope(scope, data)
        data["posts"].append({"channel": "linkedin", "body": "word " * 110})
        with self.assertRaisesRegex(RouterError, "title"):
            check_content_scope(scope, data)
        post["title"] = "标题"
        self.assertEqual(check_content_scope(scope, data)["task_scope"], "checked")
        with self.assertRaisesRegex(RouterError, "stage"):
            check_content_scope(dict(scope, stage="topics"), data)
        with self.assertRaisesRegex(RouterError, "ledger"):
            check_content_scope(dict(scope, evidence_copy=True), data)
        post.update(body_range=[1, 5], body="甲")
        with self.assertRaisesRegex(RouterError, "range"):
            check_content_scope(scope, data)

    def test_brief_sparse_or_downgraded(self):
        data = json.loads((TEMPLATES / "content-visual-plan.example.json").read_text())
        post = data["posts"][0]
        image = post["images"][0]
        scope = dict(project_id="content-studio", mode="wechat", stage=data["stage"],
                     channels={"wechat": {"images": [{"image_id": "bench-chart",
                        "purpose": "technical-evidence", "panels": [{"source": "Synthetic bench log",
                        "locator": "Table 1"}]}, post["images"][1]]}})
        self.assertEqual(check_content_scope(scope, data)["status"], "passed")
        image["technical_panels"][0]["locator"] = "Table 2"
        with self.assertRaisesRegex(RouterError, "panels"):
            check_content_scope(scope, data)
        image.pop("technical_panels")
        image["purpose"] = "decorative"
        with self.assertRaisesRegex(RouterError, "purpose"):
            check_content_scope(scope, data)
        image["composition"] = " "
        with self.assertRaisesRegex(RouterError, "composition"):
            check_content(data)

    def test_empty_image_is_not_a_delivered_asset(self):
        data = json.loads((TEMPLATES / "content-image-generation.example.json").read_text())
        image = data["posts"][0]["images"][0]
        image["generation"]["artifact_sha256"] = sha256_hex(b"")
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / image["generation"]["artifact_path"]).touch()
            with self.assertRaisesRegex(RouterError, "empty"):
                check_content(data, artifact_root=root)

    def test_data_flag_must_be_boolean(self):
        data = json.loads((TEMPLATES / "content-image-generation.example.json").read_text())
        data["posts"][0]["images"][0]["technical_panels"][0].update(exact_data="true", method="generated")
        with self.assertRaisesRegex(RouterError, "exact_data"):
            check_content(data)


class ReadingTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.page = self.root / "index.html"
        self.source = {"reading_id": "one", "expressions": [{"id": "a", "kind": "interaction"}]}
        self.record = {"id": "a", "disposition": "retained", "target": "index.html#a"}
        self.data = {"reading_id": "one", "expressions": [self.record], "publication": "draft"}

    def test_missing_target_and_aliased_fragments(self):
        for target in ("#a", "?x", "index.html#a"):
            self.record["target"] = target
            with self.subTest(target=target), self.assertRaises(RouterError):
                check_handoff(self.source, self.data, artifact_root=self.root)
        self.page.write_text('<div id="a">Chart</div>')
        self.source["expressions"].append({"id": "b", "kind": "diagram"})
        self.data["expressions"].append(dict(self.record, id="b", target="./index.html#%61"))
        with self.assertRaisesRegex(RouterError, "explicit equivalent merge"):
            check_handoff(self.source, self.data, artifact_root=self.root)

    def test_empty_and_unverifiable_fragment_fail_even_with_matching_hash(self):
        self.source["expressions"][0]["kind"] = "diagram"
        self.record.update(target="preview.txt#none", display="passed", display_evidence=["observed"])
        for content, message in [(b"", "Empty"), (b"caption", "requires HTML")]:
            (self.root / "preview.txt").write_bytes(content)
            self.record["artifact_sha256"] = sha256_hex(content)
            with self.assertRaisesRegex(RouterError, message):
                check_handoff(self.source, self.data, artifact_root=self.root, accept=True)

    def test_coverage_is_not_interaction_acceptance(self):
        self.page.write_text('<section id="a">20</section>')
        self.record.update(display="passed", display_evidence=["observed"], behavior="passed",
                           behavior_evidence=["declared"], artifact_sha256=sha256_hex(self.page.read_bytes()))
        self.assertEqual(check_handoff(self.source, self.data)["behavioral_verification"], "not-run")
        for patch, error in [({}, "source probe"), ({"static_fallback": "true"}, "flag"),
                             ({"behavior_evidence": [" "]}, "evidence"), ({"static_fallback": True}, "fallback"),
                             ({"artifact_sha256": "b" * 64}, "Stale")]:
            data = dict(self.data, expressions=[{**self.record, **patch}])
            with self.subTest(patch=patch), self.assertRaisesRegex(RouterError, error):
                check_handoff(self.source, data, artifact_root=self.root, accept=True)
