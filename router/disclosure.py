"""Read-only views of the current compiled plan. Never consult external candidates."""
from __future__ import annotations

import json

from .compiler import Compiler
from .repository import require, safe_path, sha256_hex


def disclose(compiler: Compiler, plan: dict, skill_id=None, expected_plan=None) -> dict:
    """Call with a freshly compiled plan, never a user-supplied manifest."""
    fingerprint = sha256_hex(json.dumps(plan, sort_keys=True, ensure_ascii=False).encode())
    view = {k: plan[k] for k in ("project_id", "mode", "source", "status",
                                "missing_capabilities", "mutations_authorized", "behavioral_verification")}
    view.update(layer="skill-excerpt", plan_sha256=fingerprint, skills=[])
    if plan["status"] != "ready":
        return view

    digests = {doc["path"]: doc["sha256"] for doc in plan["documents"]}
    allowed = {}
    for item in plan["skills"]:
        name = item["id"]
        path = compiler.skills[name]["path"]
        require(path in digests, f"Missing skill in compiled documents: {name}")
        allowed[name] = {"id": name, "path": path, "sha256": digests[path]}
    if skill_id is None:
        view["skills"] = list(allowed.values())
        return view

    require(expected_plan == fingerprint, "Plan changed; refresh skill-index")
    require(skill_id in allowed, "Skill outside current plan")
    doc = allowed[skill_id]
    data = safe_path(compiler.root, doc["path"]).read_bytes()
    require(sha256_hex(data) == doc["sha256"], "Skill changed after compilation")
    view["skills"] = [{**doc, "text": data.decode("utf-8")}]
    return view
