"""Public routing and compiler behavior through the original API."""
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from router import core
from router.cli import main
from tests.support import RepositoryTestCase


class RouterTests(RepositoryTestCase):
    def test_repository_validates(self):
        self.assertEqual(core.validate(self.root)["status"], "passed")

    def test_each_plan_reads_its_own_config_and_locked_registry_once(self):
        reads = Counter()
        original = Path.read_text

        def counted(path, *args, **kwargs):
            reads[path.relative_to(self.root).as_posix()] += 1
            return original(path, *args, **kwargs)

        def compile_plan():
            return core.plan(self.root, "content-studio", "brief", ["web-search"], "wechat")

        with patch.object(Path, "read_text", counted):
            self.assertEqual(compile_plan()["status"], "ready")
            self.edit("skills/verify-delivery/SKILL.md", "交付证据检查", "交付检查")
            with self.assertRaisesRegex(core.RouterError, "lock mismatch"):
                compile_plan()
        self.assertEqual(reads["project-router.yaml"], 2)
        self.assertEqual(reads["registry/skills.yaml"], 2)

    def test_missing_workflow_blocks(self):
        self.edit("routes/new-project.md", "workflows/research.md", "workflows/missing.md")
        with self.assertRaisesRegex(core.RouterError, "Missing file"):
            core.validate(self.root)

    def test_unknown_skill_blocks(self):
        self.edit("routes/new-project.md", "research-open-source", "missing-skill")
        with self.assertRaisesRegex(core.RouterError, "Unknown skill"):
            core.instruction_paths(self.root, "new-project")

    def test_cycle_blocks(self):
        self.edit("rules/shared.md", "includes: []", "includes: [rules/shared.md]")
        with self.assertRaisesRegex(core.RouterError, "Instruction cycle"):
            core.instruction_paths(self.root, "new-project")

    def test_cross_project_workflow_blocks(self):
        self.edit("routes/new-project.md", "workflows/research.md", "workflows/content.md")
        with self.assertRaisesRegex(core.RouterError, "Cross-project workflow"):
            core.validate(self.root)

    def test_cross_project_rule_blocks(self):
        self.edit("rules/research.md", "project_ids: [new-project]", "project_ids: [content-studio]")
        with self.assertRaisesRegex(core.RouterError, "Cross-project rule"):
            core.validate(self.root)

    def test_parent_path_blocks(self):
        with self.assertRaises(core.RouterError):
            core.safe_path(self.root, "../outside.md")

    def test_absolute_path_blocks(self):
        with self.assertRaises(core.RouterError):
            core.safe_path(self.root, "/etc/passwd")

    def test_symlink_blocks(self):
        (self.root / "rules/link.md").symlink_to(self.root / "rules/shared.md")
        with self.assertRaisesRegex(core.RouterError, "Symlink"):
            core.safe_path(self.root, "rules/link.md")

    def test_duplicate_yaml_key_blocks(self):
        with self.assertRaisesRegex(core.RouterError, "Duplicate YAML key"):
            core.parse_yaml("workflow: a\nworkflow: b\n", "example")

    def test_skill_content_drift_blocks(self):
        self.edit("skills/verify-delivery/SKILL.md", "交付证据检查", "交付检查")
        with self.assertRaisesRegex(core.RouterError, "lock mismatch"):
            core.check_lock(self.root)

    def test_added_skill_file_drift_blocks(self):
        (self.root / "skills/verify-delivery/extra.txt").write_text("unexpected")
        with self.assertRaisesRegex(core.RouterError, "lock mismatch"):
            core.check_lock(self.root)

    def test_packet_is_project_scoped(self):
        result = core.plan(self.root, "new-project", "Compare", ["web-search", "github-read"])
        paths = {x["path"] for x in result["documents"]}
        self.assertNotIn("rules/content.md", paths)
        self.assertNotIn("skills/craft-channel-content/SKILL.md", paths)
        self.assertIn("SHA-256:", core.packet(self.root, result))

    def test_missing_tools_do_not_grant_mutations(self):
        result = core.plan(self.root, "new-project", "deploy everything", [])
        self.assertEqual(result["status"], "blocked")
        self.assertFalse(result["mutations_authorized"])

    def test_explicit_mode_uses_current_context(self):
        result = core.plan(self.root, "content-studio", "继续", ["web-search"], "linkedin")
        self.assertEqual(result["mode"], "linkedin")

    def test_image_mentions_do_not_infer_an_action(self):
        for task in ("公众号先别生图", "为公众号写生图提示词", "WeChat: do not generate images"):
            result = core.plan(self.root, "content-studio", task, ["web-search"], "wechat")
            self.assertEqual(result["status"], "ready")
            self.assertEqual(result["intended_actions"], [])
        result = core.plan(self.root, "content-studio", "公众号", ["web-search"], "wechat", generate_images=True)
        self.assertEqual(result["missing_capabilities"], ["image-generation"])

    def test_packet_budget_blocks(self):
        self.edit("project-router.yaml", "max_packet_bytes: 40000", "max_packet_bytes: 10")
        with self.assertRaisesRegex(core.RouterError, "byte budget"):
            core.validate(self.root)

    def test_cli_ready_and_blocked_exit_codes(self):
        from contextlib import redirect_stdout
        from io import StringIO
        with redirect_stdout(StringIO()):
            self.assertEqual(main(["--root", str(self.root), "plan", "--project", "content-studio", "--mode", "wechat", "--task", "微信公众号", "--capability", "web-search"]), 0)
            self.assertEqual(main(["--root", str(self.root), "plan", "--project", "content-studio", "--mode", "wechat", "--task", "微信公众号"]), 2)


if __name__ == "__main__":
    unittest.main()
