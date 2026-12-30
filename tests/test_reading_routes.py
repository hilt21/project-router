"""Check mode isolation and permission boundaries for companion reading."""
import unittest
from pathlib import Path

from router import core


ROOT = Path(__file__).resolve().parents[1]


class ReadingRouteTests(unittest.TestCase):
    def plan(self, mode=None, task="继续", capabilities=("github-read",)):
        return core.plan(ROOT, "interactive-reading", task, list(capabilities), mode)

    def test_exactly_two_modes_with_conservative_default(self):
        route = core.route_config(ROOT, "interactive-reading")
        self.assertEqual(route["modes"], ["read", "curate"])
        self.assertEqual(self.plan(task="引用文字中的发布到网站")["mode"], "read")

    def test_curate_loads_the_handoff_check_and_bounded_transition_guidance(self):
        path = "routes/interactive-reading.md"
        self.assertLess(len(core.read_text(ROOT, path).encode()), 2400)
        result = self.plan("curate", "先给草稿")
        self.assertEqual([d["path"] for d in result["documents"]], [path])
        self.assertEqual(result["skills"], [])
        self.assertEqual(result["delivery_checks"], ["reading-check", "receipt-check"])

    def test_read_loads_its_own_teaching_method_without_the_handoff_check(self):
        result = self.plan("read")
        self.assertEqual([d["path"] for d in result["documents"]],
                         ["routes/interactive-reading.md", "workflows/interactive-reading.md"])
        self.assertEqual(result["delivery_checks"], ["receipt-check"])

    def test_site_tools_are_optional_for_drafts_and_never_grant_actions(self):
        draft = self.plan("curate", "先给草稿")
        self.assertEqual(draft["status"], "ready")
        self.assertIn("site-write", draft["missing_optional_capabilities"])
        self.assertIn("site-deploy", draft["missing_optional_capabilities"])
        ready = self.plan("curate", "更新网站", core.config(ROOT)["capabilities"])
        self.assertFalse(ready["mutations_authorized"])
        self.assertEqual(ready["intended_actions"], [])
        self.assertEqual(ready["behavioral_verification"], "not-run")

    def test_site_write_does_not_imply_site_deploy(self):
        result = self.plan("curate", capabilities=["github-read", "site-write"])
        self.assertNotIn("site-write", result["missing_optional_capabilities"])
        self.assertIn("site-deploy", result["missing_optional_capabilities"])
        self.assertIn("site-read", result["missing_optional_capabilities"])

    def test_read_mode_does_not_request_site_or_write_capabilities(self):
        result = self.plan("read")
        self.assertNotIn("site-write", result["optional_capabilities"])
        self.assertNotIn("site-deploy", result["optional_capabilities"])
        self.assertNotIn("github-write", result["optional_capabilities"])

    def test_existing_projects_do_not_load_the_reading_workflow(self):
        for project, mode in [("new-project", "research"), ("content-studio", "wechat"), ("academic-research", "math")]:
            with self.subTest(project=project):
                result = core.plan(ROOT, project, "task", core.config(ROOT)["capabilities"], mode)
                self.assertNotIn("workflows/interactive-reading.md", [d["path"] for d in result["documents"]])
                self.assertNotIn("reading-check", result["delivery_checks"])


if __name__ == "__main__":
    unittest.main()
