"""Recheck a complete receipt against the host's separate, pre-delivery task scope."""
from __future__ import annotations

from .academic import check_records
from .compiler import Compiler
from .content import CHANNELS, check_content
from .reading import check_handoff
from .repository import load_json, require, safe_path, sha256_hex


def check_content_scope(scope, delivery, artifact_root=None, *, evidence_copy=False):
    mode = scope.get("mode")
    require(scope.get("project_id") == "content-studio" and mode in (*CHANNELS, "dual"),
            "Expected a resolved content scope")
    require(scope.get("stage") == delivery.get("stage"), "Unexpected delivery stage")
    require(type(scope.get("evidence_copy", False)) is bool, "Invalid evidence_copy flag")
    result = check_content(delivery, artifact_root=artifact_root,
                           evidence_copy=evidence_copy or scope.get("evidence_copy", False))
    channels = set(CHANNELS) if mode == "dual" else {mode}
    specs = scope.get("channels")
    require(isinstance(specs, dict) and set(specs) == channels == set(result["channels"]),
            "Delivery must cover the requested channels exactly")
    for post in delivery["posts"]:
        channel = post["channel"]
        spec, policy = specs[channel], CHANNELS[channel]
        require(isinstance(spec, dict) and not set(spec) - {
            "title", "body", "body_range", "images", "layout", "topic_count"
        }, "Invalid channel scope")
        for field in ("title", "body"):
            default = scope["stage"] == "draft" and (field == "body" or channel == "wechat")
            required = spec.get(field, default)
            require(type(required) is bool, "Invalid copy requirement")
            if required:
                require(isinstance(post.get(field), str) and post[field].strip(), f"Missing {field}")
        if "body" in post:
            limits = spec.get("body_range", list(policy.body_range))
            require(post.get("body_range", list(policy.body_range)) == limits, "Unrequested body range")
        if "topic_count" in spec:
            require(type(spec["topic_count"]) is int and spec["topic_count"] > 0
                    and len(post.get("title_candidates", [])) == spec["topic_count"], "Wrong topic count")
        require(post.get("layout", "single") == spec.get("layout", "single"), "Unexpected layout")
        images, expected = post.get("images", []), spec.get("images", [])
        require(isinstance(expected, list) and len(expected) == len(images), "Wrong image count")
        for image, wanted in zip(images, expected, strict=True):
            require(isinstance(wanted, dict) and image["image_id"] == wanted.get("image_id")
                    and image["purpose"] == wanted.get("purpose"), "Image ID or purpose changed")
            ratio = list(policy.aspect_ratio)
            require(image.get("aspect_ratio", ratio) == wanted.get("aspect_ratio", ratio),
                    "Unexpected image ratio")
            if image["purpose"] == "technical-evidence":
                panels = [{k: p[k] for k in ("source", "locator")} for p in image["technical_panels"]]
                require(panels == wanted.get("panels"), "Evidence panels differ from scope")
    return {**result, "task_scope": "checked"}


def check_completion(data, root, artifact_root, scope, browser=None):
    require(root is not None and isinstance(scope, dict), "Complete receipt needs independent --scope")
    require(all(scope.get(k) == data[k] for k in ("run_id", "project_id", "mode", "snapshot_sha")),
            "Receipt does not match task scope")
    project, mode = data["project_id"], data["mode"]
    compiler = Compiler(root)
    packet, _ = compiler.compile(project, "", compiler.cfg["capabilities"], mode)
    require(packet["status"] == "ready" and packet["source"]["sha"] == data["snapshot_sha"],
            "Complete receipt needs a resolved mode and clean pinned snapshot")
    reads = {e["path"]: e["sha256"] for e in data["source_readback"]}
    require(all(reads.get(d["path"]) == d["sha256"] for d in packet["documents"]),
            "Missing matching source readback")
    checks = set(packet.get("delivery_checks", [])) - {"receipt-check"}
    if not checks:
        return {"task_scope": "checked", "delivery": "no-domain-check"}
    require(artifact_root is not None, "Complete receipt needs --artifact-root")
    path = scope.get("delivery")
    file = safe_path(artifact_root, path)
    require(file.is_file(), "Missing delivery")
    digest = sha256_hex(file.read_bytes())
    require(any(isinstance(a, dict) and a.get("path") == path and a.get("sha256") == digest
                for a in data.get("artifacts", [])), "Delivery artifact digest mismatch")
    for check in checks:
        require(any(v["check"] == check and path in v["evidence"] for v in data["verification"]),
                f"Missing {check} evidence for this delivery")
    if checks == {"content-check"}:
        result = check_content_scope(scope, load_json(artifact_root, path), artifact_root)
    elif checks == {"reading-check"}:
        source = scope.get("source")
        handoff = load_json(artifact_root, path)
        require(isinstance(source, dict) and source.get("expressions")
                and handoff.get("publication") == scope.get("publication"), "Missing inventory or wrong publication")
        result = check_handoff(source, handoff, artifact_root=artifact_root, accept=True, browser=browser)
    else:
        require(checks == {"academic-check"}, "Unsupported delivery check")
        result = check_records(file, artifact_root, scope.get("research_id"), data["snapshot_sha"],
                               submission=mode in ("submission", "pipeline"))
        require(result["stage"] == ("submission" if mode == "pipeline" else mode)
                and result["stage_status"] == "complete", "Academic stage incomplete or mismatched")
    require(result["status"] == "passed", "Incomplete or blocked delivery")
    return {"task_scope": "checked", "delivery": result}
