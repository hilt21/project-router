"""Release records, channel pointers and rollback in an isolated repository."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

from router import core
from tests.support import RepositoryTestCase


class ReleaseTests(RepositoryTestCase):
    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.root), *args], text=True, stderr=subprocess.DEVNULL).strip()

    def test_release_and_rollback(self):
        # Offline git integration: real source commits, immutable records, pointer rollback.
        # Preserve valid installation dependencies. Use isolated test versions
        # instead of deleting the channels required by the copied bootstraps.
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("add", ".")
        self.git("commit", "-m", "source A")
        source_a = self.git("rev-parse", "HEAD")
        core.create_release(self.root, "v99.0.1", source_a)
        core.promote(self.root, "v99.0.1", "stable")
        self.edit("routes/new-project.md", "title: 新项目脑暴", "title: 新项目调研")
        with self.assertRaisesRegex(core.RouterError, "differ"):
            core.create_release(self.root, "v99.0.2", source_a)
        self.git("add", ".")
        self.git("commit", "-m", "source B")
        source_b = self.git("rev-parse", "HEAD")
        core.create_release(self.root, "v99.0.2", source_b)
        core.promote(self.root, "v99.0.2", "stable")
        self.assertEqual(core.read_channel(self.root, "stable")["commit_sha"], source_b)
        core.promote(self.root, "v99.0.1", "stable")
        self.assertEqual(core.read_channel(self.root, "stable")["commit_sha"], source_a)
        with self.assertRaisesRegex(core.RouterError, "immutable"):
            core.create_release(self.root, "v99.0.1", source_b)

    def test_modified_channel_record_blocks(self):
        record = {"schema_version": 1, "repository": "hilt21/project-router", "version": "v0.1.0", "commit_sha": "1" * 40, "routes": core.config(self.root)["routes"]}
        (self.root / "channels").mkdir(exist_ok=True)
        (self.root / "releases").mkdir(exist_ok=True)
        (self.root / "releases/v0.1.0.json").write_text(json.dumps(record))
        record["commit_sha"] = "2" * 40
        (self.root / "channels/stable.json").write_text(json.dumps(record))
        with self.assertRaisesRegex(core.RouterError, "differs"):
            core.read_channel(self.root, "stable")

    def test_older_route_map_can_be_promoted(self):
        record = {"schema_version": 1, "repository": "hilt21/project-router", "version": "v0.0.1", "commit_sha": "1" * 40, "routes": {"new-project": "routes/new-project.md"}}
        (self.root / "releases").mkdir(exist_ok=True)
        (self.root / "releases/v0.0.1.json").write_text(json.dumps(record))
        core.promote(self.root, "v0.0.1", "stable")
        self.assertEqual(core.read_channel(self.root, "stable")["routes"], record["routes"])

    def test_release_history_guard(self):
        import importlib.util
        import os
        spec = importlib.util.spec_from_file_location("release_guard", self.root / "scripts/check_release_history.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        shutil.rmtree(self.root / "channels", ignore_errors=True)
        shutil.rmtree(self.root / "releases", ignore_errors=True)
        (self.root / "releases").mkdir()
        record = self.root / "releases/v0.1.0.json"
        record.write_text("{}")
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("add", ".")
        self.git("commit", "-m", "initial record")
        base = self.git("rev-parse", "HEAD")
        record.write_text('{"modified": true}')
        self.git("add", ".")
        self.git("commit", "-m", "invalid change")
        previous = Path.cwd()
        try:
            os.chdir(self.root)
            self.assertEqual(module.check(base), ["releases/v0.1.0.json"])
        finally:
            os.chdir(previous)


if __name__ == "__main__":
    unittest.main()
