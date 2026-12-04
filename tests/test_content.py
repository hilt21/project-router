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

    def paths(self, mode):
        return {d["path"] for d in self.plan(mode)["documents"]}

    def test_wechat_does_not_load_linkedin_rules(self):
        paths = self.paths("wechat")
        self.assertIn("rules/content-wechat.md", paths)
        self.assertNotIn("rules/content-linkedin.md", paths)

    def test_linkedin_does_not_load_wechat_rules(self):
        paths = self.paths("linkedin")
        self.assertIn("rules/content-linkedin.md", paths)
        self.assertNotIn("rules/content-wechat.md", paths)

    def test_dual_is_ready_and_shares_one_common_fact_workflow(self):
        result = self.plan("dual")
        paths = [d["path"] for d in result["documents"]]
        self.assertEqual(result["status"], "ready")
        self.assertIn("rules/content-wechat.md", paths)
        self.assertIn("rules/content-linkedin.md", paths)
        self.assertEqual(paths.count("workflows/content.md"), 1)
        self.assertEqual(paths.count("rules/content.md"), 1)

    def test_host_must_resolve_platform_from_context(self):
        result = self.plan()
        self.assertEqual((result["mode"], result["status"]), ("select-channel", "needs-input"))
        self.assertNotIn("rules/content-linkedin.md", self.paths(None))

    def test_visual_brief_does_not_require_or_authorize_generation(self):
        result = self.plan("wechat")
        self.assertEqual(result["missing_capabilities"], [])
        self.assertEqual(result["intended_actions"], [])
        self.assertFalse(result["mutations_authorized"])
        self.assertEqual(self.plan("wechat", images=True)["missing_capabilities"], ["image-generation"])

    def test_non_content_projects_do_not_load_content_rules(self):
        for project, mode in (("new-project", "research"), ("academic-research", "math")):
            paths = core.instruction_paths(ROOT, project, mode)
            self.assertFalse(any(p.startswith("rules/content") for p in paths))

    def test_title_cap_checks_candidates_and_final_title_only_on_wechat(self):
        post = {"channel": "wechat", "title": "可发布", "title_candidates": ["才" * 21]}
        data = {"schema_version": 1, "stage": "draft", "posts": [post]}
        with self.assertRaisesRegex(core.RouterError, "WeChat image-post titles"):
            check_content(data)
        post["title_candidates"] = []
        post["title"] = "含标点在内的一行标题" * 4
        with self.assertRaisesRegex(core.RouterError, "WeChat image-post titles"):
            check_content(data)
        post["channel"] = "linkedin"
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
