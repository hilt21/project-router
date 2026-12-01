"""Compatibility imports for Python callers of the original router API."""

from . import design
from .channels import VERSION, read_channel, validate_bootstraps, validate_route_map
from .compiler import packet, plan
from .receipts import SECRET, feedback_body, validate_receipt
from .releases import create_release, promote
from .repository import (
    DIGEST, ID, SHA, RouterError, UniqueLoader, config, document, git_identity,
    load_json, load_yaml, parse_yaml, read_text, safe_path, strings,
)
from .routing import instruction_graph, instruction_paths, resolve_mode, route_config, select_mode
from .skills import check_lock, registry, skill_lock
from .validation import evaluate, validate

__all__ = [
    "DIGEST", "ID", "SECRET", "SHA", "VERSION", "RouterError", "UniqueLoader",
    "check_lock", "config", "create_release", "design", "document", "evaluate",
    "feedback_body", "git_identity", "instruction_graph", "instruction_paths",
    "load_json", "load_yaml", "packet", "parse_yaml", "plan", "promote", "read_channel",
    "read_text", "registry", "resolve_mode", "route_config", "safe_path", "select_mode",
    "skill_lock", "strings", "validate", "validate_bootstraps", "validate_receipt",
    "validate_route_map",
]
