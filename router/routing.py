"""Resolve route modes and walk their ordered instruction dependencies."""
from __future__ import annotations

import re
from pathlib import Path, PurePosixPath

from .repository import ID, RouterError, config, document, read_text, strings
from .skills import registry


def route_config(root: Path, project: str) -> dict:
    cfg = config(root)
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
    allowed = {"includes", "rules", "skills", "required_capabilities", "optional_capabilities"}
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


def instruction_graph(root: Path, project: str, mode=None) -> dict:
    cfg = config(root)
    skills = registry(root, cfg)
    route = route_config(root, project)
    chosen = resolve_mode(route, "", mode)
    if chosen not in route["modes"]:
        raise RouterError("Route does not support resolved mode")
    profile = route.get("mode_config", {}).get(chosen, {})
    result, active, selected = [], [], []
    required, optional = set(), set()

    def visit(path):
        if PurePosixPath(path).parts[:1] == ("catalog",):
            raise RouterError(f"Catalog data cannot enter the instruction graph: {path}")
        if path in active:
            raise RouterError("Instruction cycle: " + " -> ".join([*active, path]))
        if path in result:
            return
        active.append(path)
        meta, _ = document(root, path)
        if meta.get("project_id", project) != project:
            raise RouterError(f"Cross-project workflow: {path}")
        if "project_ids" in meta and project not in strings(meta, "project_ids", True):
            raise RouterError(f"Cross-project rule: {path}")
        refs = strings(meta, "includes") + strings(meta, "rules")
        if "workflow" in meta:
            refs.append(meta["workflow"])
        names = strings(meta, "skills")
        if path == cfg["routes"][project]:
            refs += strings(profile, "includes") + strings(profile, "rules")
            names += strings(profile, "skills")
            required.update(strings(profile, "required_capabilities"))
            optional.update(strings(profile, "optional_capabilities"))
        required.update(strings(meta, "required_capabilities"))
        optional.update(strings(meta, "optional_capabilities"))
        for name in names:
            if name not in skills:
                raise RouterError(f"Unknown skill: {name}")
            if name not in selected:
                selected.append(name)
            required.update(strings(skills[name], "required_capabilities"))
            refs.append(skills[name]["path"])
        result.append(path)
        for ref in refs:
            visit(ref)
        active.pop()

    visit(cfg["routes"][project])
    if (required | optional) - set(cfg["capabilities"]):
        raise RouterError("Unknown instruction capability")
    total = sum(len(read_text(root, p).encode()) for p in result)
    if total > cfg["max_packet_bytes"]:
        raise RouterError(f"Instruction packet exceeds byte budget: {total}")
    return {"paths": result, "skills": selected, "required_capabilities": required,
            "optional_capabilities": optional - required}


def instruction_paths(root: Path, project: str, mode=None) -> list[str]:
    return instruction_graph(root, project, mode)["paths"]
