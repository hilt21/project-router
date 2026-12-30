"""Check channel copy and image delivery records."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal, get_args

from .repository import DIGEST, ID, require, safe_path, sha256_hex, strings

Channel = Literal["wechat", "linkedin"]
ImagePurpose = Literal["technical-evidence", "decorative"]
MAX_TITLE_CHARS = 20


@dataclass(frozen=True)
class ChannelPolicy:
    body_range: tuple[int, int]
    aspect_ratio: tuple[int, int]
    image_range: tuple[int, int]


CHANNELS: dict[Channel, ChannelPolicy] = {
    "wechat": ChannelPolicy((50, 300), (3, 4), (1, 3)),
    "linkedin": ChannelPolicy((100, 300), (4, 3), (1, 1)),
}
STAGES = {"topics", "draft", "visual-plan", "image-generation"}
CLAIM_ROLES = {"source-observation", "editorial-judgment", "scope-limit"}
IMAGE_PURPOSES = get_args(ImagePurpose)
BRIEF_FIELDS = ("composition", "hierarchy", "palette", "typography", "exact_text")


def count_title_characters(title: str) -> int:
    return len(title)


def is_publishable_title(title: str) -> bool:
    return (isinstance(title, str) and bool(title.strip()) and "\n" not in title
            and "\r" not in title and count_title_characters(title) <= MAX_TITLE_CHARS)


def check_copy(post: dict, channel: Channel) -> int | None:
    titles = list(strings(post, "title_candidates"))
    if "title" in post:
        titles.append(post["title"])
    if channel == "wechat":
        require(all(is_publishable_title(title) for title in titles),
                f"WeChat image-post titles need 1–{MAX_TITLE_CHARS} characters on one line")
    if "body" not in post:
        require("body_range" not in post, "Body range needs a body")
        return None
    body = post["body"]
    require(isinstance(body, str) and bool(body.strip()), "Post body must be nonempty text")
    count = len("".join(body.split())) if channel == "wechat" else len(body.split())
    limits = post.get("body_range", CHANNELS[channel].body_range)
    require(isinstance(limits, (list, tuple)) and len(limits) == 2
            and all(type(n) is int for n in limits) and 0 < limits[0] <= limits[1],
            "Invalid requested body range")
    require(limits[0] <= count <= limits[1], f"{channel} body length {count} is outside {list(limits)}")
    return count


def _check_claims(post: dict, sources: list) -> None:
    body, claims = post.get("body"), post.get("claims")
    require(isinstance(body, str) and isinstance(claims, list) and claims,
            "Evidence-led copy needs body text and a claim ledger")
    source_ids = {item["id"] for item in sources if isinstance(item, dict)
                  and isinstance(item.get("id"), str) and item["id"].strip()}
    roles, spans = set(), []
    for claim in claims:
        require(isinstance(claim, dict), "Invalid copy claim")
        role, excerpt = claim.get("role"), claim.get("excerpt")
        require(isinstance(role, str) and role in CLAIM_ROLES, "Invalid copy claim role")
        require(isinstance(excerpt, str) and bool(excerpt.strip()) and body.count(excerpt) == 1,
                "Copy claim needs one exact span in the body")
        if role == "source-observation":
            require(isinstance(claim.get("source_id"), str) and claim["source_id"] in source_ids
                    and isinstance(claim.get("locator"), str) and bool(claim["locator"].strip()),
                    "Source observation needs a listed source and locator")
        if role == "editorial-judgment":
            require("source_id" not in claim, "Record the editor's judgment separately from source attribution")
        start = body.index(excerpt)
        spans.append((start, start + len(excerpt)))
        roles.add(role)
    require(roles == CLAIM_ROLES, "Evidence-led copy needs an observation, editorial judgment and scope limit")
    ordered = sorted(spans)
    require(all(left[1] <= right[0] for left, right in zip(ordered, ordered[1:])),
            "Different evidence roles need distinct, non-overlapping spans")


def _check_image_evidence(image: dict, *, planning: bool, passed: bool) -> None:
    purpose = image.get("purpose")
    require(purpose in IMAGE_PURPOSES,
            f"Image purpose for {image['image_id']} must be technical-evidence or decorative")
    technical = purpose == "technical-evidence"
    if "technical" in image:
        require(image["technical"] is technical, "Legacy technical flag conflicts with purpose")
    if not technical:
        require("technical_panels" not in image, "Decorative image cannot declare technical_panels")
        return

    panels = image.get("technical_panels")
    require(isinstance(panels, list) and bool(panels), "Technical image needs at least one evidence panel")
    for panel in panels:
        require(isinstance(panel, dict) and panel.get("kind") in
                ("original", "redrawn", "schematic", "inferred"), "Invalid technical panel kind")
        require(all(isinstance(panel.get(key), str) and panel[key].strip() for key in
                    ("source", "locator", "method", "criterion")), "Technical panel needs a source and check")
        require(type(panel.get("exact_data", False)) is bool, "Invalid exact_data flag")
        if panel.get("exact_data") is True:
            require(panel["method"] in ("original", "programmatic"), "Exact data needs source or programmatic rendering")
        if planning:
            require(panel.get("visual_check", "not-run") in ("not-run", "unknown")
                    and panel.get("visual_evidence", []) == [],
                    "Visual planning excludes final-image verification")
        if passed:
            require(panel.get("fact_check") == panel.get("visual_check") == "passed",
                    "Technical output needs separate passing fact and visual checks")
        for check in ("fact", "visual"):
            if panel.get(f"{check}_check") == "passed":
                field = f"{check}_evidence"
                evidence = strings(panel, field)
                require(bool(evidence) and all(ref.strip() for ref in evidence),
                        f"Passing technical panel check needs non-blank {field}")


def _check_images(post: dict, channel: Channel, stage: str, artifact_root: Path | None) -> tuple[int, int]:
    images = post.get("images", [])
    require(isinstance(images, list) and all(isinstance(image, dict) for image in images),
            "Images must be a list of single-image records")
    if stage in {"topics", "draft"}:
        require(not images and not {"image_count", "layout"} & post.keys(), "Current stage excludes images")
        return 0, 0
    policy = CHANNELS[channel]
    count = post.get("image_count", len(images))
    require(type(count) is int and 0 < count == len(images), "Image list must match the requested count")
    if "image_count" not in post:
        require(policy.image_range[0] <= count <= policy.image_range[1], "Image count needs an explicit override")
    layout = post.get("layout", "single")
    require(layout in ("single", "collage"), "Invalid requested image layout")
    ids, calls, digests, paths = set(), set(), set(), set()
    completed = 0
    planning = stage == "visual-plan"
    for image in images:
        image_id = image.get("image_id")
        require(isinstance(image_id, str) and ID.fullmatch(image_id) and image_id not in ids,
                "Image IDs must be valid and unique")
        ids.add(image_id)
        ratio = image.get("aspect_ratio", policy.aspect_ratio)
        require(isinstance(ratio, (tuple, list)) and len(ratio) == 2
                and all(type(n) is int and n > 0 for n in ratio), "Invalid aspect ratio")
        generation = image.get("generation")
        if planning:
            require("generation" not in image, "Visual planning excludes generation records")
        if generation is not None:
            require(isinstance(generation, dict) and generation.get("status") in
                    ("passed", "failed", "unknown", "not-run"), "Invalid generation status")
        passed = generation is not None and generation["status"] == "passed"
        _check_image_evidence(image, planning=planning, passed=passed)
        if planning:
            require(all(isinstance(image.get(k), str) and image[k].strip() for k in BRIEF_FIELDS),
                    "Visual plan needs composition, hierarchy, palette, typography and exact_text")
        if not passed:
            continue
        call = generation.get("call_id")
        digest = generation.get("artifact_sha256")
        require(isinstance(call, str) and call.strip() and call not in calls
                and type(generation.get("n")) is int and generation["n"] == 1
                and generation.get("canvas") == layout and generation.get("derived_from") is None,
                "Passed image needs its own single, uncropped generation call")
        require(isinstance(digest, str) and DIGEST.fullmatch(digest) and digest not in digests,
                "Passed image needs a distinct artifact digest")
        artifact_path = safe_path(artifact_root or Path.cwd(), generation.get("artifact_path")).resolve()
        require(artifact_path not in paths, "Passed image needs a distinct artifact path")
        if artifact_root is not None:
            require(artifact_path.is_file() and artifact_path.stat().st_size > 0
                    and sha256_hex(artifact_path.read_bytes()) == digest,
                    "Image artifact is missing, empty or has a different digest")
        width, height = generation.get("width"), generation.get("height")
        require(type(width) is int and type(height) is int and width > 0 and height > 0
                and width * ratio[1] == height * ratio[0], "Passed image dimensions must match the planned ratio")
        require(any(v.strip() for v in strings(generation, "evidence", True)), "Passed image needs observed result evidence")
        calls.add(call)
        digests.add(digest)
        paths.add(artifact_path)
        completed += 1
    return count, completed


def check_content(data: dict, *, artifact_root: Path | None = None, evidence_copy: bool = False) -> dict:
    stage, posts = data.get("stage"), data.get("posts")
    require(data.get("schema_version") == 1 and isinstance(stage, str) and stage in STAGES,
            "Invalid content delivery schema or stage")
    require(data.get("publication") in (None, "draft", "not-run", "not-published"),
            "Content preparation cannot claim publication")
    require(isinstance(posts, list) and bool(posts), "Content delivery needs posts")
    sources = data.get("sources", [])
    require(isinstance(sources, list), "Content sources must be a list")
    results = {}
    used = set()
    for post in posts:
        channel = post.get("channel") if isinstance(post, dict) else None
        require(isinstance(channel, str) and channel in CHANNELS and channel not in results,
                "Content channels must be known and unique")
        length = check_copy(post, channel)
        if stage == "draft":
            require(length is not None, "Draft needs a body")
        if stage == "topics":
            titles = strings(post, "title_candidates", True)
            require(titles and all(t.strip() for t in titles) and length is None,
                    "Topics need nonempty candidates without article copy")
        if evidence_copy or "claims" in post:
            _check_claims(post, sources)
        count, completed = _check_images(post, channel, stage, artifact_root)
        for image in post.get("images", []):
            generation = image.get("generation") or {}
            if generation.get("status") == "passed":
                for key in ("call_id", "artifact_sha256", "artifact_path"):
                    value = generation[key]
                    if key == "artifact_path":
                        value = safe_path(artifact_root or Path.cwd(), value).resolve()
                    require((key, value) not in used, "Do not reuse generated images across channels")
                    used.add((key, value))
        results[channel] = {"body_length": length, "image_count": count, "images_passed": completed}
    incomplete = stage == "image-generation" and any(r["images_passed"] < r["image_count"] for r in results.values())
    readback = artifact_root is not None and any(r["images_passed"] for r in results.values())
    return {"status": "incomplete" if incomplete else "passed", "layer": "content-contract",
            "task_scope": "not-checked", "channels": results, "artifact_readback": "checked" if readback else "not-run",
            "authenticity": "not-verified"}
