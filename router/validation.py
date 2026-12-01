"""Check the repository and replay deterministic routing cases."""
from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import unquote, urlparse

from . import design
from .channels import read_channel, validate_bootstraps
from .compiler import Compiler, plan
from .repository import RouterError, load_yaml, safe_path
from .routing import load_route


def validate(root: Path) -> dict:
    compiler = Compiler(root)
    cfg = compiler.cfg
    if design.ADAPTER in compiler.skills:
        for project, requests, generate in design.stage_requests(compiler.design_index.bindings):
            route = load_route(root, project, cfg)
            for mode in route["modes"]:
                if mode not in route.get("needs_input_modes", []):
                    compiler.compile(project, "", cfg["capabilities"], mode,
                                     generate_images=generate, design_entries=requests)
    projects = []
    for project in cfg["routes"]:
        modes = []
        for mode in load_route(root, project, cfg)["modes"]:
            result, text = compiler.compile(project, "", cfg["capabilities"], mode)
            modes.append({"mode": mode, "documents": len(result["documents"]),
                          "packet_bytes": len(text.encode("utf-8"))})
        projects.append({"id": project, "modes": modes})
    _check_markdown_links(root)
    channels = []
    for channel in sorted((root / "channels").glob("*.json")):
        entry = read_channel(root, channel.stem)
        channels.append({"channel": channel.stem, "version": entry["version"], "sha": entry["commit_sha"]})
    return {"status": "passed", "layer": "static", "projects": projects, "skills": len(compiler.skills),
            "channels": channels, "bootstraps": validate_bootstraps(root), "behavioral_verification": "not-run"}


def _check_markdown_links(root: Path) -> None:
    for file in root.rglob("*.md"):
        if any(p.startswith(".") or p in {"build", "__pycache__"} for p in file.relative_to(root).parts):
            continue
        text = re.sub(r"```.*?```", "", file.read_text(encoding="utf-8"), flags=re.S)
        for link in re.findall(r"\[[^\]]*\]\(([^)\s]+)\)", text):
            link = link.strip("<>")
            if urlparse(link).scheme or link.startswith("#"):
                continue
            target = unquote(link.split("#", 1)[0])
            candidate = file.parent / target
            if not candidate.resolve().is_relative_to(root.resolve()):
                raise RouterError(f"Markdown link escapes repository: {file.relative_to(root)}")
            # Relative parent links are legitimate in human docs, unlike instruction refs.
            relative = candidate.resolve().relative_to(root.resolve()).as_posix()
            if not safe_path(root, relative).exists():
                raise RouterError(f"Broken Markdown link in {file.relative_to(root)}: {link}")


def evaluate(root: Path) -> dict:
    cases, identifiers = [], set()
    for path in sorted((root / "evals").glob("*routing.yaml")):
        suite = load_yaml(root, path.relative_to(root).as_posix())
        if suite.get("schema_version") != 1 or not isinstance(suite.get("cases"), list):
            raise RouterError("Invalid routing suite")
        for case in suite["cases"]:
            case_id = case.get("id")
            if not isinstance(case_id, str) or case_id in identifiers:
                raise RouterError("Invalid or duplicate routing case ID")
            identifiers.add(case_id)
            cases.append(case)
    if not cases:
        raise RouterError("Missing routing cases")
    results = []
    for case in cases:
        try:
            result = plan(root, case["project_id"], case["task"], case["capabilities"],
                          case.get("mode"), case.get("generate_images", False))
        except RouterError as exc:
            failures = [] if case.get("expected_error") and case["expected_error"] in str(exc) else [str(exc)]
        else:
            if "expected_error" in case:
                failures = ["Expected an error"]
            else:
                failures = [f"{key}: expected {value!r}, got {result.get(key)!r}"
                            for key, value in case["expected"].items() if result.get(key) != value]
        results.append({"id": case["id"], "status": "failed" if failures else "passed", "failures": failures})
    return {"status": "passed" if all(x["status"] == "passed" for x in results) else "failed", "layer": "deterministic-routing", "cases": results, "behavioral_verification": "not-run"}
