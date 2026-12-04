"""Compile an execution plan and its bounded, ordered source packet."""
from __future__ import annotations

import json
from functools import cached_property
from pathlib import Path

from . import design
from .repository import RouterError, config, git_identity, read_text, sha256_hex
from .routing import collect_instructions, load_route, resolve_mode
from .skills import locked_registry


class Compiler:
    """Share validated configuration and skill integrity within one read-only command."""

    def __init__(self, root: Path):
        self.root = root
        self.cfg = config(root)
        self.skills = locked_registry(root, self.cfg)

    @cached_property
    def design_index(self):
        return design.read_index(self.root, self.cfg)

    @cached_property
    def source(self):
        return git_identity(self.root)

    def compile(self, project, task, capabilities, mode=None, generate_images=False,
                design_entries=None, design_resources=None) -> tuple[dict, str]:
        available = set(capabilities)
        unknown = available - set(self.cfg["capabilities"])
        if unknown:
            raise RouterError("Unknown capabilities: " + ", ".join(sorted(unknown)))
        route = load_route(self.root, project, self.cfg)
        chosen = resolve_mode(route, task, mode)
        graph = collect_instructions(self.root, project, route, chosen, self.cfg, self.skills)
        sources = list(graph.documents.items())
        selection = None
        if design_resources and not design_entries:
            raise RouterError("Optional design resources need an explicit entry")
        if design_entries:
            if design.ADAPTER not in self.skills:
                raise RouterError("Design Library is not registered in this snapshot")
            selection, paths, required = design.select_entries(
                self.design_index, project, design_entries, generate_images, design_resources)
            sources.extend((path, read_text(self.root, path)) for path in paths)
            graph.skills.append(design.ADAPTER)
            graph.required.update(required)
            graph.optional.difference_update(graph.required)

        if generate_images:
            graph.required.add("image-generation")
        missing = sorted(graph.required - available)
        status = "ready"
        if missing:
            status = "blocked"
        elif chosen in route.get("needs_input_modes", ["select-channel"]):
            status = "needs-input"
        result = {
            "schema_version": 1, "project_id": project, "mode": chosen, "status": status,
            "source": self.source.copy(), "required_capabilities": sorted(graph.required),
            "missing_capabilities": missing, "optional_capabilities": sorted(graph.optional),
            "missing_optional_capabilities": sorted(graph.optional - available),
            "intended_actions": ["generate-images"] if generate_images else [],
            "skills": [{"id": name, "activation": "document"} for name in graph.skills],
            "documents": [{"path": path, "sha256": sha256_hex(text.encode("utf-8"))}
                          for path, text in sources],
            "mutations_authorized": False,
            "authorization_note": "A packet never grants permission; use actual user authorization and host policy.",
            "behavioral_verification": "not-run",
        }
        if selection is not None:
            result["design_library"] = selection
        if graph.checks:
            result["delivery_checks"] = sorted(graph.checks)
        return result, _render_packet(result, (text for _, text in sources), self.cfg["max_packet_bytes"])


def _render_packet(result, contents, max_bytes):
    metadata = json.dumps(result, ensure_ascii=False, separators=(",", ":"))
    parts = [f"# Execution packet\n\n{metadata}\n"]
    for item, text in zip(result["documents"], contents, strict=True):
        parts.append(f"\n## Source: {item['path']}\n\nSHA-256: {item['sha256']}\n\n{text}")
    rendered = "".join(parts)
    size = len(rendered.encode("utf-8"))
    if size > max_bytes:
        raise RouterError(f"Execution packet exceeds byte budget: {size}")
    return rendered


def plan(root: Path, project: str, task: str, capabilities: list[str], mode=None,
         generate_images=False, design_entries=None, design_resources=None) -> dict:
    result, _ = Compiler(root).compile(project, task, capabilities, mode, generate_images,
                                       design_entries, design_resources)
    return result


def packet(root: Path, result: dict) -> str:
    contents = [read_text(root, item["path"]) for item in result["documents"]]
    return _render_packet(result, contents, config(root)["max_packet_bytes"])
