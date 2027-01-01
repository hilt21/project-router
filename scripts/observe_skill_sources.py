"""Explicit public, read-only GitHub observation. Emit JSON only, without downloading skill bodies."""
import argparse
import json
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from router import catalog
from router.repository import REPOSITORY, SHA, RouterError, require
from router.skill_watch import compare, inventory


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def get(path):
    req = urllib.request.Request("https://api.github.com" + path,
                                 headers={"User-Agent": "project-router-watch",
                                          "Accept": "application/vnd.github+json"})
    with urllib.request.build_opener(NoRedirect).open(req, timeout=30) as response:
        return json.load(response)


def observe_one(source_id, paths, fetch):
    numeric_id = int(source_id[3:])
    repo = fetch(f"/repositories/{numeric_id}")
    name = repo["full_name"]
    require(repo["id"] == numeric_id and REPOSITORY.fullmatch(name) and repo["private"] is False,
            "Unexpected repository identity or visibility")
    prefix = f"/repositories/{numeric_id}"
    head = fetch(f"{prefix}/commits/{quote(repo['default_branch'], safe='')}")
    tree_id = head["commit"]["tree"]["sha"]
    require(SHA.fullmatch(head["sha"]) and SHA.fullmatch(tree_id), "Missing immutable commit or tree")
    tree = fetch(f"{prefix}/git/trees/{tree_id}?recursive=1")
    require(tree["sha"] == tree_id and tree["truncated"] is False, "Incomplete tree")
    require(isinstance(tree["tree"], list), "Invalid tree")
    files = {path: "NOT_FOUND" for path in paths}
    for item in tree["tree"]:
        if item["path"] in files:
            require(files[item["path"]] == "NOT_FOUND" and item["type"] == "blob" and item["mode"] in ("100644", "100755")
                    and SHA.fullmatch(item["sha"]), "Watch path is not a regular file")
            files[item["path"]] = item["sha"]
    return dict(id=numeric_id, repository=name, archived=repo["archived"], commit=head["sha"], files=files)


def observe(records, fetch=get):
    scopes, sources = {}, {}
    for record in records.values():
        scopes.setdefault(record["source"], set()).update(record["paths"])
    for source, paths in scopes.items():
        try:
            sources[source] = observe_one(source, paths, fetch)
        except urllib.error.HTTPError as error:
            sources[source] = {"error": f"HTTP {error.code}"}
            if error.code in (403, 429):
                break
        except (KeyError, OSError, ValueError, TypeError, RouterError) as error:
            sources[source] = {"error": type(error).__name__}
    return dict(schema_version=1, observed_at=datetime.now(timezone.utc).isoformat(), sources=sources)


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    _, entries = catalog.validate(ROOT)
    records = inventory(ROOT, entries["entries"])
    result = observe(records)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
    if compare(records, result)["status"] != "complete":
        sys.exit(2)
