"""Resolve route modes and walk their ordered instruction dependencies."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from .repository import ID, RouterError, config, document, parse_document, read_text, strings
from .skills import registry

DELIVERY_CHECKS = frozenset({"academic-check", "content-check", "reading-check", "receipt-check"})

def route_config(root: Path, project: str) -> dict:
    return load_route(root, project, config(root))


def load_route(root: Path, project: str, cfg: dict) -> dict:
    if project not in cfg["routes"]:
        raise RouterError(f"Unknown project ID: {project}")
    route, _ = document(root, cfg["routes"][project])
    if route.get("id") != project or route.get("schema_version") not in {1, 2}:
        raise RouterError("Route ID or schema mismatch")
    modes = strings(route, "modes", True)
    if not modes or any(not ID.fullmatch(mode) for mode in modes):
        raise RouterError("Route needs valid modes")
    strings(route, "skills", True)
    if route["schema_version"] == 1:
        if any(key in route for key in ("mode_config", "default_mode", "needs_input_modes")):
            raise RouterError("Mode configuration requires route schema 2")
        return route
    if route.get("default_mode") not in modes:
        raise RouterError("default_mode must name a declared mode")
    if set(strings(route, "needs_input_modes")) - set(modes):
        raise RouterError("Unknown needs_input mode")
    profiles = route.get("mode_config")
    if not isinstance(profiles, dict) or set(profiles) != set(modes):
        raise RouterError("mode_config must cover exactly the declared modes")
    allowed = {"includes", "rules", "skills", "required_capabilities", "optional_capabilities", "delivery_checks"}
    for mode, profile in profiles.items():
        if not isinstance(profile, dict) or set(profile) - allowed:
            raise RouterError(f"Invalid mode configuration: {mode}")
        for key in allowed:
            strings(profile, key)
    return route


def resolve_mode(route: dict, task: str, explicit=None) -> str:
    if route["schema_version"] == 1:
        return select_mode(route["modes"], task, explicit)
    chosen = explicit if explicit is not None else route["default_mode"]
    if chosen not in route["modes"]:
        raise RouterError(f"Unsupported mode: {chosen}")
    return chosen


def select_mode(modes: list[str], task: str, explicit=None) -> str:
    if explicit:
        if explicit not in modes:
            raise RouterError(f"Unsupported mode: {explicit}")
        return explicit
    if modes == ["research"]:
        return "research"
    # Conservative helper. A host can resolve context, then supply --mode.
    wechat = bool(re.search(r"wechat|weixin|微信|公众号", task, re.I))
    linkedin = bool(re.search(r"linkedin", task, re.I))
    return "wechat" if wechat and not linkedin else "linkedin" if linkedin and not wechat else "select-channel"


@dataclass
class InstructionGraph:
    """Ordered source text and requirements for one project and mode."""

    documents: dict[str, str] = field(default_factory=dict)
    skills: list[str] = field(default_factory=list)
    required: set[str] = field(default_factory=set)
    optional: set[str] = field(default_factory=set)
    checks: set[str] = field(default_factory=set)


def collect_instructions(root: Path, project: str, route: dict, mode: str,
                         cfg: dict, skills: dict) -> InstructionGraph:
    if mode not in route["modes"]:
        raise RouterError("Route does not support resolved mode")
    route_path = cfg["routes"][project]
    profile = route.get("mode_config", {}).get(mode, {})
    graph = InstructionGraph()
    active = []

    def visit(path):
        if PurePosixPath(path).parts[:1] == ("catalog",):
            raise RouterError(f"Catalog data cannot enter the instruction graph: {path}")
        if path in active:
            raise RouterError("Instruction cycle: " + " -> ".join([*active, path]))
        if path in graph.documents:
            return
        text = read_text(root, path)
        meta, _ = parse_document(text, path)
        if meta.get("project_id", project) != project:
            raise RouterError(f"Cross-project workflow: {path}")
        if "project_ids" in meta and project not in strings(meta, "project_ids", True):
            raise RouterError(f"Cross-project rule: {path}")

        refs = strings(meta, "includes") + strings(meta, "rules")
        if "workflow" in meta:
            refs.append(meta["workflow"])
        names = strings(meta, "skills")
        if path == route_path:
            refs += strings(profile, "includes") + strings(profile, "rules")
            names += strings(profile, "skills")
            graph.required.update(strings(profile, "required_capabilities"))
            graph.optional.update(strings(profile, "optional_capabilities"))
            graph.checks.update(strings(profile, "delivery_checks"))
        graph.required.update(strings(meta, "required_capabilities"))
        graph.optional.update(strings(meta, "optional_capabilities"))
        graph.checks.update(strings(meta, "delivery_checks"))
        for name in names:
            if name not in skills:
                raise RouterError(f"Unknown skill: {name}")
            if name not in graph.skills:
                graph.skills.append(name)
            graph.required.update(strings(skills[name], "required_capabilities"))
            refs.append(skills[name]["path"])

        graph.documents[path] = text
        active.append(path)
        for ref in refs:
            visit(ref)
        active.pop()

    visit(route_path)
    if (graph.required | graph.optional) - set(cfg["capabilities"]):
        raise RouterError("Unknown instruction capability")
    if graph.checks - DELIVERY_CHECKS:
        raise RouterError("Unknown delivery check")
    total = sum(len(text.encode("utf-8")) for text in graph.documents.values())
    if total > cfg["max_packet_bytes"]:
        raise RouterError(f"Instruction packet exceeds byte budget: {total}")
    graph.optional.difference_update(graph.required)
    return graph


def instruction_graph(root: Path, project: str, mode=None) -> dict:
    cfg = config(root)
    skills = registry(root, cfg)
    route = load_route(root, project, cfg)
    graph = collect_instructions(root, project, route, resolve_mode(route, "", mode), cfg, skills)
    return {"paths": list(graph.documents), "skills": graph.skills,
            "required_capabilities": graph.required, "optional_capabilities": graph.optional}


def instruction_paths(root: Path, project: str, mode=None) -> list[str]:
    return instruction_graph(root, project, mode)["paths"]
