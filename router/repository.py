"""Read repository inputs and identify the source checkout."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path, PurePosixPath

import yaml

SHA = re.compile(r"[0-9a-f]{40}\Z")
DIGEST = re.compile(r"[0-9a-f]{64}\Z")
ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
REPOSITORY = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\Z")


class RouterError(ValueError):
    """Invalid or incomplete configuration; do not silently fall back."""


def require(condition, message):
    if not condition:
        raise RouterError(message)


class UniqueLoader(yaml.SafeLoader):
    pass


def _mapping(loader, node, deep=False):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        try:
            if key in result:
                raise RouterError(f"Duplicate YAML key: {key}")
        except TypeError as exc:
            raise RouterError("YAML keys must be scalar") from exc
        result[key] = loader.construct_object(value_node, deep=deep)
    return result


UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping)


def safe_path(root: Path, name: str) -> Path:
    if not isinstance(name, str) or not name or "\\" in name:
        raise RouterError(f"Invalid repository path: {name!r}")
    path = PurePosixPath(name)
    if path.is_absolute() or any(p in {"..", ".git"} for p in path.parts):
        raise RouterError(f"Disallowed repository path: {name}")
    target = root / name
    if not target.resolve().is_relative_to(root.resolve()):
        raise RouterError(f"Path escapes repository: {name}")
    current = root
    for part in path.parts:
        current /= part
        if current.is_symlink():
            raise RouterError(f"Symlink in instruction path: {name}")
    return target


def read_text(root: Path, path: str) -> str:
    file = safe_path(root, path)
    if not file.is_file():
        raise RouterError(f"Missing file: {path}")
    return file.read_text(encoding="utf-8")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_digests(root: Path, directory: str) -> dict[str, str]:
    """Hash regular files by path relative to the checked directory."""
    folder = safe_path(root, directory)
    files = {}
    for item in sorted(folder.rglob("*")):
        safe_path(root, item.relative_to(root).as_posix())
        if item.is_file():
            files[item.relative_to(folder).as_posix()] = sha256_hex(item.read_bytes())
    return files


def parse_yaml(text: str, name: str) -> dict:
    try:
        data = yaml.load(text, Loader=UniqueLoader)
    except yaml.YAMLError as exc:
        raise RouterError(f"Invalid YAML in {name}: {exc}") from exc
    if not isinstance(data, dict):
        raise RouterError(f"Expected mapping in {name}")
    return data


def load_yaml(root: Path, path: str) -> dict:
    return parse_yaml(read_text(root, path), path)


def load_json(root: Path, path: str) -> dict:
    try:
        data = json.loads(read_text(root, path))
    except json.JSONDecodeError as exc:
        raise RouterError(f"Invalid JSON in {path}") from exc
    if not isinstance(data, dict):
        raise RouterError(f"Expected object in {path}")
    return data


def document(root: Path, path: str) -> tuple[dict, str]:
    return parse_document(read_text(root, path), path)


def parse_document(text: str, path: str) -> tuple[dict, str]:
    match = re.match(r"\A---\n(.*?)\n---\n(.*)\Z", text, re.S)
    if not match:
        raise RouterError(f"Missing frontmatter: {path}")
    return parse_yaml(match[1], path), match[2]


def strings(data: dict, key: str, required=False) -> list[str]:
    value = data.get(key, None if required else [])
    if not isinstance(value, list) or any(not isinstance(x, str) or not x for x in value):
        raise RouterError(f"{key} must be a list of nonempty strings")
    if len(value) != len(set(value)):
        raise RouterError(f"Duplicate entries in {key}")
    return value


def config(root: Path) -> dict:
    data = load_yaml(root, "project-router.yaml")
    if data.get("schema_version") != 1:
        raise RouterError("Unsupported config schema")
    if not REPOSITORY.fullmatch(data.get("repository", "")):
        raise RouterError("Invalid repository")
    if not isinstance(data.get("routes"), dict) or not data["routes"]:
        raise RouterError("routes must be a nonempty mapping")
    if not isinstance(data.get("max_packet_bytes"), int) or data["max_packet_bytes"] <= 0:
        raise RouterError("max_packet_bytes must be positive")
    if not ID.fullmatch(data.get("default_channel", "")):
        raise RouterError("Invalid default_channel")
    strings(data, "capabilities", True)
    for project, path in data["routes"].items():
        if not isinstance(project, str) or not ID.fullmatch(project):
            raise RouterError("Invalid project ID")
        safe_path(root, path)
    return data


def git_identity(root: Path) -> dict:
    try:
        sha = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], stderr=subprocess.DEVNULL, text=True).strip()
        dirty = bool(subprocess.check_output(["git", "-C", str(root), "status", "--porcelain"], text=True).strip())
        return {"kind": "working-tree" if dirty else "git-commit", "sha": None if dirty else sha, "base_sha": sha}
    except subprocess.CalledProcessError:
        return {"kind": "working-tree", "sha": None, "base_sha": None}
