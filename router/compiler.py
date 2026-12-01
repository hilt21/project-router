"""Compile an execution plan and its bounded, ordered source packet."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from . import design
from .repository import RouterError, config, git_identity, read_text
from .routing import instruction_graph, resolve_mode, route_config
from .skills import check_lock, registry


def plan(root: Path, project: str, task: str, capabilities: list[str], mode=None,
         generate_images=False, design_entries=None, design_resources=None) -> dict:
    cfg = config(root)
    check_lock(root)
    if set(capabilities) - set(cfg["capabilities"]):
        raise RouterError("Unknown capabilities: " + ", ".join(sorted(set(capabilities) - set(cfg["capabilities"]))))
    route = route_config(root, project)
    chosen = resolve_mode(route, task, mode)
    if chosen not in route["modes"]:
        raise RouterError("Route does not support resolved mode")
    graph = instruction_graph(root, project, chosen)
    paths, selected = graph["paths"], graph["skills"]
    required, optional = graph["required_capabilities"], graph["optional_capabilities"]
    design_selection = None
    if design_resources and not design_entries:
        raise RouterError("Optional design resources need an explicit entry")
    if design_entries:
        if design.ADAPTER not in registry(root, cfg):
            raise RouterError("Design Library is not registered in this snapshot")
        design_selection, design_paths, design_required = design.select(
            root, project, design_entries, cfg, generate_images, design_resources)
        paths.extend(design_paths)
        selected.append(design.ADAPTER)
        required.update(design_required)
        optional.difference_update(required)
    # A mention of images may be a negation or a request for a brief. The host
    # resolves the requested stage and passes the intended action explicitly.
    if generate_images:
        required.add("image-generation")
    missing = sorted(required - set(capabilities))
    input_modes = route.get("needs_input_modes", ["select-channel"])
    result = {
        "schema_version": 1, "project_id": project, "mode": chosen,
        "status": "blocked" if missing else "needs-input" if chosen in input_modes else "ready",
        "source": git_identity(root), "required_capabilities": sorted(required), "missing_capabilities": missing,
        "optional_capabilities": sorted(optional), "missing_optional_capabilities": sorted(optional - set(capabilities)),
        "intended_actions": ["generate-images"] if generate_images else [],
        "skills": [{"id": name, "activation": "document"} for name in selected],
        "documents": [{"path": p, "sha256": hashlib.sha256(read_text(root, p).encode()).hexdigest()} for p in paths],
        "mutations_authorized": False,
        "authorization_note": "A packet never grants permission; use actual user authorization and host policy.",
        "behavioral_verification": "not-run",
    }
    if design_selection is not None:
        result["design_library"] = design_selection
    packet(root, result)
    return result


def packet(root: Path, result: dict) -> str:
    text = "# Execution packet\n\n" + json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n"
    for item in result["documents"]:
        text += f"\n## Source: {item['path']}\n\nSHA-256: {item['sha256']}\n\n" + read_text(root, item["path"])
    if len(text.encode("utf-8")) > config(root)["max_packet_bytes"]:
        raise RouterError(f"Execution packet exceeds byte budget: {len(text.encode('utf-8'))}")
    return text
