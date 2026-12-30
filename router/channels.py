"""Read versioned channel records and verify project installation entries."""
from __future__ import annotations

import re
from pathlib import Path

from .repository import ID, SHA, RouterError, config, document, load_json, safe_path

VERSION = re.compile(r"v\d+\.\d+\.\d+(?:-[a-z0-9.]+)?\Z")


def _bootstrap_body(project: str, repository: str, channel: str, route: str) -> str:
    return (f"项目 ID：{project}。可信仓库：https://github.com/{repository} 。\n"
            f"新任务通过 GitHub 读取 main 的 channels/{channel}.json。按其 commit_sha 读取 "
            f"BOOTSTRAP.md 和 {route}。续办同一任务时复用原 SHA。\n")


def render_bootstrap(root: Path, project: str, channel: str) -> str:
    entry = read_channel(root, channel)
    if project not in entry["routes"]:
        raise RouterError(f"Bootstrap channel does not publish project route: {project}")
    repository = entry["repository"]
    return (f"---\nschema_version: 2\nproject_id: {project}\nrepository: {repository}\nchannel: {channel}\n---\n"
            + _bootstrap_body(project, repository, channel, entry["routes"][project]))


def read_channel(root: Path, name: str) -> dict:
    if not ID.fullmatch(name):
        raise RouterError("Invalid channel")
    data = load_json(root, f"channels/{name}.json")
    if data.get("schema_version") != 1 or data.get("repository") != config(root)["repository"]:
        raise RouterError("Channel schema or repository mismatch")
    if not SHA.fullmatch(str(data.get("commit_sha", ""))) or not VERSION.fullmatch(str(data.get("version", ""))):
        raise RouterError("Channel needs an immutable SHA and version")
    if data != load_json(root, f"releases/{data['version']}.json"):
        raise RouterError("Channel differs from immutable release record")
    validate_route_map(root, data.get("routes"))
    return data


def validate_route_map(root: Path, routes) -> None:
    # The released route map belongs to its source version, not today's main.
    if not isinstance(routes, dict) or not routes:
        raise RouterError("Invalid released route map")
    for project, path in routes.items():
        if not isinstance(project, str) or not ID.fullmatch(project):
            raise RouterError("Invalid released project ID")
        safe_path(root, path)


def validate_bootstraps(root: Path) -> list[dict]:
    """Check installation entries against published local channel manifests.

    This is offline metadata validation. It does not fetch a remote source
    commit, execute a host, or attest that project settings were installed.
    """
    cfg = config(root)
    results, projects = [], set()
    for file in sorted((root / "bootstrap").glob("*.md")):
        path = file.relative_to(root).as_posix()
        meta, body = document(root, path)
        if set(meta) != {"schema_version", "project_id", "repository", "channel"} or meta["schema_version"] not in (1, 2):
            raise RouterError(f"Invalid bootstrap metadata: {path}")
        project, channel = meta["project_id"], meta["channel"]
        if not isinstance(project, str) or project not in cfg["routes"]:
            raise RouterError(f"Unknown bootstrap project: {path}")
        if project in projects:
            raise RouterError(f"Duplicate bootstrap project: {project}")
        projects.add(project)
        if meta["repository"] != cfg["repository"]:
            raise RouterError(f"Bootstrap repository mismatch: {path}")
        if not isinstance(channel, str) or not ID.fullmatch(channel):
            raise RouterError(f"Invalid bootstrap channel: {path}")
        references = set(re.findall(r"channels/([a-z0-9]+(?:-[a-z0-9]+)*)\.json", body))
        if references != {channel}:
            raise RouterError(f"Bootstrap body channel mismatch: {path}")
        if f"项目 ID：{project}。" not in body or f"https://github.com/{cfg['repository']}" not in body:
            raise RouterError(f"Bootstrap body identity mismatch: {path}")
        entry = read_channel(root, channel)
        if entry["routes"].get(project) != cfg["routes"][project]:
            raise RouterError(f"Bootstrap channel does not publish project route: {path}")
        if meta["schema_version"] == 2 and body != _bootstrap_body(project, meta["repository"], channel, entry["routes"][project]):
            raise RouterError(f"Bootstrap generated body mismatch: {path}")
        results.append({"path": path, "project_id": project, "channel": channel,
                        "version": entry["version"], "sha": entry["commit_sha"]})
    return results
