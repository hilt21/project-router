"""Check content platform boundaries; semantic quality is reviewed in cloud probes."""
import subprocess
import sys
import unittest
from pathlib import Path

from router import core
from router.content import check_content
from scripts.check_wechat_title import count_title_characters, is_publishable_title

ROOT = Path(__file__).resolve().parents[1]


class ContentTests(unittest.TestCase):
    def plan(self, mode=None, images=False):
        return core.plan(ROOT, "content-studio", "公众号 LinkedIn 先别生图", ["web-search"], mode, images)

    def test_content_modes_keep_bounded_channel_guidance(self):
        path = "routes/content-studio.md"
        self.assertLess(len(core.read_text(ROOT, path).encode()), 2400)
        for mode in ("wechat", "linkedin", "dual"):
            with self.subTest(mode=mode):
                result = self.plan(mode)
                self.assertEqual((result["mode"], result["status"]), (mode, "ready"))
                self.assertEqual(result["delivery_checks"], ["content-check", "receipt-check"])
                self.assertEqual(result["skills"], [])
                self.assertEqual([d["path"] for d in result["documents"]], [path])

    def test_host_must_resolve_platform_from_context(self):
        result = self.plan()
        self.assertEqual((result["mode"], result["status"]), ("select-channel", "needs-input"))
        self.assertNotIn("content-check", result["delivery_checks"])

    def test_visual_brief_does_not_require_or_authorize_generation(self):
        result = self.plan("wechat")
        self.assertEqual(result["missing_capabilities"], [])
        self.assertEqual(result["intended_actions"], [])
        self.assertFalse(result["mutations_authorized"])
        self.assertEqual(self.plan("wechat", images=True)["missing_capabilities"], ["image-generation"])

    def test_non_content_projects_do_not_load_content_rules(self):
        for project, mode in (("new-project", "research"), ("academic-research", "math")):
            paths = core.instruction_paths(ROOT, project, mode)
            self.assertNotIn("routes/content-studio.md", paths)

    def test_title_cap_checks_candidates_and_final_title_only_on_wechat(self):
        post = {"channel": "wechat", "title": "可发布", "title_candidates": ["才" * 21]}
        data = {"schema_version": 1, "stage": "draft", "posts": [post]}
        with self.assertRaisesRegex(core.RouterError, "WeChat image-post titles"):
            check_content(data)
        post["title_candidates"] = []
        post["title"] = "含标点在内的一行标题" * 4
        with self.assertRaisesRegex(core.RouterError, "WeChat image-post titles"):
            check_content(data)
        post.update(channel="linkedin", body="word " * 100)
        self.assertEqual(check_content(data)["status"], "passed")

    def test_length_counts_per_channel_and_respects_a_requested_range(self):
        post = {"channel": "wechat", "body": "这 " * 50}
        data = {"schema_version": 1, "stage": "draft", "posts": [post]}
        self.assertEqual(check_content(data)["channels"]["wechat"]["body_length"], 50)
        post["body_range"] = [150, 250]
        with self.assertRaisesRegex(core.RouterError, "body length 50"):
            check_content(data)
        post.update(channel="linkedin", body="word " * 150)
        self.assertEqual(check_content(data)["channels"]["linkedin"]["body_length"], 150)

    def test_evidence_copy_needs_distinct_attributed_observation_limit_and_editorial_judgment(self):
        seen = "这位访问者说，他先后坐进品牌不同的两辆车。"
        limit = "这段观感只来自一次短期访问。"
        judgment = "我更在意的，是产品体验如何改变客户衡量高端服务的标准。"
        post = {"channel": "wechat", "body": seen + limit + judgment, "claims": [
            {"role": "source-observation", "excerpt": seen, "source_id": "interview", "locator": "Rides"},
            {"role": "scope-limit", "excerpt": limit},
        ]}
        data = {"schema_version": 1, "stage": "draft", "posts": [post], "sources": [{"id": "interview"}]}
        with self.assertRaisesRegex(core.RouterError, "editorial judgment"):
            check_content(data, evidence_copy=True)
        post["claims"].append({"role": "editorial-judgment", "excerpt": seen})
        with self.assertRaisesRegex(core.RouterError, "non-overlapping"):
            check_content(data, evidence_copy=True)
        post["claims"][-1]["excerpt"] = judgment
        self.assertEqual(check_content(data, evidence_copy=True)["status"], "passed")
        post["claims"][0]["source_id"] = "unlisted"
        with self.assertRaisesRegex(core.RouterError, "listed source"):
            check_content(data, evidence_copy=True)

    def test_wechat_title_count_boundary_and_punctuation(self):
        example = "企业AI用户的冰火两重天"
        exactly_twenty = example + "12345678"
        too_long = exactly_twenty + "，"
        self.assertEqual(count_title_characters(example), 12)
        self.assertEqual(count_title_characters(exactly_twenty), 20)
        self.assertEqual(count_title_characters(too_long), 21)
        self.assertTrue(is_publishable_title(exactly_twenty))
        self.assertFalse(is_publishable_title(too_long))
        self.assertFalse(is_publishable_title(""))
        self.assertFalse(is_publishable_title("标题\n第二行"))
        self.assertFalse(is_publishable_title("   "))

    def test_wechat_title_cli_rejects_over_limit_candidate(self):
        result = subprocess.run(
            [
                sys.executable, str(ROOT / "scripts/check_wechat_title.py"),
                "企业AI用户的冰火两重天",
                "企业AI用户的冰火两重天12345678，",
            ],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("PASS 12/20", result.stdout)
        self.assertIn("FAIL 21/20", result.stdout)


if __name__ == "__main__":
    unittest.main()
