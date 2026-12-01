"""An unexpected success in a negative control must be visible to CLI callers."""
import json
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO

import yaml

from router import core
from router.cli import main
from tests.support import RepositoryTestCase


class EvaluationTests(RepositoryTestCase):
    def test_all_declared_routing_cases_run(self):
        declared = []
        for path in (self.root / "evals").glob("*routing.yaml"):
            suite = core.load_yaml(self.root, path.relative_to(self.root).as_posix())
            declared.extend(case["id"] for case in suite["cases"])
        result = core.evaluate(self.root)
        self.assertCountEqual([case["id"] for case in result["cases"]], declared)
        self.assertGreaterEqual(len(core.load_yaml(self.root, "evals/routing.yaml")["cases"]), 20)
        self.assertGreaterEqual(len(declared), 60)
        self.assertEqual(result["status"], "passed", result)
        self.assertEqual(result["behavioral_verification"], "not-run")

    def test_unexpected_success_reports_failed_case_and_continues(self):
        for suite in (self.root / "evals").glob("*routing.yaml"):
            suite.unlink()
        request = {"project_id": "new-project", "task": "", "capabilities": ["github-read", "web-search"]}
        cases = [
            {**request, "id": "unexpected-success", "expected_error": "Missing instruction"},
            {**request, "id": "valid-request", "expected": {"status": "ready"}},
        ]
        suite = self.root / "evals/routing.yaml"
        suite.write_text(yaml.safe_dump({"schema_version": 1, "cases": cases}), encoding="utf-8")
        output, errors = StringIO(), StringIO()
        with redirect_stdout(output), redirect_stderr(errors):
            code = main(["--root", str(self.root), "eval"])
        self.assertEqual((code, errors.getvalue()), (2, ""))
        self.assertEqual(json.loads(output.getvalue())["cases"], [
            {"id": "unexpected-success", "status": "failed", "failures": ["Expected an error"]},
            {"id": "valid-request", "status": "passed", "failures": []},
        ])
