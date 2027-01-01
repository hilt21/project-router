"""Offline skill discovery catalog. No skill installation or task execution."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

from . import catalog_links, skill_watch
from .repository import (
    DIGEST, ID, REPOSITORY as REPO, SHA, RouterError, config, load_json, load_yaml, require,
    safe_path, sha256_hex, strings,
)
from .routing import collect_instructions, load_route
from .skills import registry

BASE = "catalog/skills/"
STAGES = {
    "define": "问题定义与需求", "research": "调研与决策", "design": "设计",
    "implement": "实现", "verify": "验证与交付", "publish": "内容与表达",
    "maintain": "反馈与维护",
}


def snapshot(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    require(data.get("schema_version") == 1, "Unsupported snapshot schema")
    require(data.get("complete") is True, "Incomplete scan: keep the previous catalog")
    require(isinstance(data.get("username"), str) and data["username"], "Missing snapshot username")
    require(isinstance(data.get("fetched_at"), str) and data["fetched_at"], "Missing fetch time")
    repos = data.get("repositories")
    require(isinstance(repos, list), "Snapshot repositories must be a list")
    require(data.get("count") == len(repos), "Snapshot count mismatch")
    require(isinstance(data.get("pages"), int) and data["pages"] > 0, "Missing page count")
    pagination = data.get("pagination", {})
    counts = pagination.get("page_counts", [])
    require(pagination.get("terminal_next") is False and len(counts) == data["pages"] and
            all(type(n) is int and 0 <= n <= 100 for n in counts) and sum(counts) == len(repos),
            "Pagination evidence is incomplete")
    ids, names = set(), set()
    for repo in repos:
        rid, name = repo.get("id"), repo.get("full_name", "")
        require(type(rid) is int and rid > 0 and rid not in ids, "Invalid or duplicate repository ID")
        require(isinstance(name, str) and REPO.fullmatch(name) and name.casefold() not in names,
                "Invalid or duplicate repository name")
        require(isinstance(repo.get("topics", []), list) and
                all(isinstance(x, str) for x in repo.get("topics", [])), "Invalid repository topics")
        require(isinstance(repo.get("description", ""), str), "Invalid description")
        require(type(repo.get("archived")) is bool, "Missing archived flag")
        ids.add(rid)
        names.add(name.casefold())
    return data


def matches(repo):
    return "skill" in " ".join([repo["full_name"], repo.get("description", ""),
                                *repo.get("topics", [])]).casefold()


def merge_sources(existing, data, digest):
    """Update observed metadata by GitHub ID; preserve all editorial fields."""
    previous = existing.get("scan", {}).get("username")
    require(previous in (None, data["username"]), "Snapshot account differs from existing catalog")
    sources = json.loads(json.dumps(existing.get("sources", {})))
    observed = {r["id"]: r for r in data["repositories"]}
    for key, source in sources.items():
        source["star_state"] = "starred" if source["github_id"] in observed else "no-longer-starred"
    for repo in data["repositories"]:
        key = f"gh-{repo['id']}"
        if not matches(repo) and key not in sources:
            continue
        source = sources.setdefault(key, {
            "github_id": repo["id"], "kind": "unreviewed", "notes": "",
            "discovery": "keyword-skill-v1",
        })
        source.update(repository=repo["full_name"], star_state="starred", upstream=repo)
    return {"schema_version": 1, "scan": {
        "username": data["username"], "fetched_at": data["fetched_at"],
        "complete": True, "pages": data["pages"], "count": data["count"],
        "snapshot_sha256": digest, "filter": "keyword-skill-v1",
        "consistency": "paginated-non-atomic",
    }, "sources": dict(sorted(sources.items(), key=lambda x: x[1]["repository"].casefold()))}


def load(root):
    sources = load_yaml(root, BASE + "sources.yaml")
    entries = load_yaml(root, BASE + "entries.yaml")
    require(sources.get("schema_version") == entries.get("schema_version") == 1,
            "Unsupported catalog schema")
    require(isinstance(sources.get("sources"), dict) and isinstance(entries.get("entries"), dict),
            "Catalog sources and entries must be mappings")
    return sources, entries


def _check_entry(root, key, entry, sources, projects, local):
    require(ID.fullmatch(key) is not None and len(key) <= 96, f"Invalid entry ID: {key}")
    require(entry.get("source") in sources["sources"], f"Unknown source: {key}")
    for field in ("name", "purpose", "avoid", "review_scope"):
        require(isinstance(entry.get(field), str) and entry[field], f"Missing {field}: {key}")
    require(len(entry["name"]) <= 96, f"Skill name too long: {key}")
    for field in ("stages", "projects", "keywords", "tools", "limitations", "local_skills"):
        strings(entry, field, True)
    for field in ("signals", "exclude_signals"):
        for phrase in strings(entry, field):
            require(phrase == phrase.strip() and len(phrase) <= 64, f"Invalid {field}: {key}")
    require(entry["stages"] and set(entry["stages"]) <= STAGES.keys(), f"Invalid stages: {key}")
    require(set(entry["projects"]) <= projects.keys(), f"Unknown project: {key}")
    require(set(entry["local_skills"]) <= local.keys(), f"Unknown local skill: {key}")
    require(entry.get("relationship") in {"complements", "overlaps", "design-reference"},
            f"Invalid relationship: {key}")
    require(entry.get("adoption") in {"candidate", "reference"}, f"Invalid adoption: {key}")
    require(entry.get("review_status") == "source-read", f"Unsupported review claim: {key}")
    require(entry.get("host_tests") == [], f"Host tests need a future evidence schema: {key}")
    require(SHA.fullmatch(str(entry.get("commit_sha", ""))) is not None,
            f"Missing immutable commit: {key}")
    require(SHA.fullmatch(str(entry.get("blob_sha", ""))) is not None,
            f"Missing source blob: {key}")
    require(DIGEST.fullmatch(str(entry.get("content_sha256", ""))) is not None,
            f"Missing content digest: {key}")
    safe_path(root, entry["path"])
    require(entry["path"].endswith("SKILL.md"), f"Expected SKILL.md: {key}")
    require(entry.get("license_status") in {"file-read", "unverified", "existing-provenance"},
            f"Invalid license status: {key}")
    require(isinstance(entry.get("license"), str) and entry["license"], f"Missing license: {key}")
    require(safe_path(root, entry["review"]).is_file(), f"Missing review: {key}")
    if entry.get("provenance"):
        require(safe_path(root, entry["provenance"]).is_file(), f"Missing provenance: {key}")


def _check_source_reading(root, key, entry, reading):
    require(reading.get("source_id") == entry["source"] and
            isinstance(reading.get("repository"), str) and REPO.fullmatch(reading["repository"]) and
            all(reading.get(field) == entry[field]
                for field in ("path", "commit_sha", "blob_sha", "content_sha256")) and
            reading.get("read_scope") == entry["review_scope"], f"Source reading differs: {key}")
    if entry["license_status"] == "file-read":
        license_read = reading.get("license_read", {})
        require(SHA.fullmatch(str(license_read.get("blob_sha", ""))) is not None and
                DIGEST.fullmatch(str(license_read.get("content_sha256", ""))) is not None,
                f"Missing license reading: {key}")
        safe_path(root, license_read["path"])


def validate(root):
    sources, entries = load(root)
    data_path = safe_path(root, BASE + "starred-snapshot.json")
    data = snapshot(data_path)
    expected = merge_sources(sources, data, sha256_hex(data_path.read_bytes()))
    require(expected == sources, "Sources differ from snapshot; run import-stars and render")
    cfg = config(root)
    local = registry(root, cfg)
    projects = cfg["routes"]
    readings = load_json(root, BASE + "reviews/source-readings.json")
    require(readings.get("schema_version") == 1 and
            set(readings.get("entries", {})) == set(entries["entries"]), "Source reading IDs differ")
    for key, source in sources["sources"].items():
        require(key == f"gh-{source['github_id']}", "Source identity must use GitHub ID")
        require(source.get("kind") in {"unreviewed", "skill-collection", "single-skill", "tool", "reference"},
                f"Invalid source kind: {key}")
        require(isinstance(source.get("notes"), str), f"Missing editorial notes: {key}")
    for key, entry in entries["entries"].items():
        _check_entry(root, key, entry, sources, projects, local)
        _check_source_reading(root, key, entry, readings["entries"][key])
    # Traversal enforces catalog exclusion, including dependencies of inactive modes.
    for project in projects:
        route = load_route(root, project, cfg)
        for mode in route["modes"]:
            collect_instructions(root, project, route, mode, cfg, local)
    return sources, entries


def find(root, stage=None, project=None, query=""):
    sources, entries = validate(root)
    return search(sources, entries, stage, project, query)


def search(sources, entries, stage=None, project=None, query="", *, entry_id=None):
    tokens = query.casefold().split()
    results = []
    for key, entry in entries["entries"].items():
        if entry_id is not None and key != entry_id:
            continue
        if stage and stage not in entry["stages"] or project and project not in entry["projects"]:
            continue
        text = " ".join([entry["name"], entry["purpose"], *entry["keywords"]]).casefold()
        if not all(token in text for token in tokens):
            continue
        source = sources["sources"][entry["source"]]
        # Keep the legacy find schema stable. Only show exposes routing metadata.
        fields = entry if entry_id else {k: v for k, v in entry.items() if k not in ("signals", "exclude_signals")}
        results.append({"id": key, **fields, "repository": source["repository"],
                        "star_state": source["star_state"],
                        "url": f"https://github.com/{source['repository']}/blob/{entry['commit_sha']}/{entry['path']}"})
    return {"status": "passed", "layer": "catalog-discovery", "host_verification": "not-run",
            "activation": "none", "results": results}


# Only short, editorial phrases are matched. English terms require word boundaries.
_NEGATED = re.compile(r"(?:不(?=$)|无需|不要|不必|不用|跳过|不做|不需要|\bskip\b|\bwithout\b|\bno\b|\bdo not\b)"
                      r"[^，。；,.!?！？;\n]{0,12}$")


def _mentions(text, phrase, *, allow_negated=False):
    phrase = phrase.casefold()
    left = r"(?<![a-z0-9])" if phrase[0].isascii() and phrase[0].isalnum() else ""
    right = r"(?![a-z0-9])" if phrase[-1].isascii() and phrase[-1].isalnum() else ""
    for match in re.finditer(left + re.escape(phrase) + right, text):
        if allow_negated or not _NEGATED.search(text[max(0, match.start() - 24):match.start()]):
            return True
    return False


def suggest(entries, query, stage=None, project=None, limit=3):
    """Rank inert summaries. No repository paths, tool calls or activation decisions."""
    require(1 <= limit <= 5, "Limit must be between 1 and 5")
    text = " ".join(query.casefold().split())
    require(text, "Empty discovery query")
    ranked = []
    for key, entry in entries["entries"].items():
        if stage and stage not in entry["stages"] or project and project not in entry["projects"]:
            continue
        if any(_mentions(text, p, allow_negated=True) for p in entry.get("exclude_signals", [])):
            continue
        phrases = [key, entry["name"], *entry.get("signals", [])]
        hits = {p.casefold() for p in phrases if _mentions(text, p)}
        if hits:
            # Exact IDs/names first, then distinct signals. Resolve ties by stable ID.
            exact = text in {key, entry["name"].casefold()}
            summary = {"id": key, "purpose": entry["purpose"][:120], "avoid": entry["avoid"][:120],
                       "matched": sorted(hits, key=lambda p: (-len(p), p))[:3]}
            ranked.append(((not exact, -len(hits), key), summary))
    return {"status": "passed", "layer": "catalog-discovery", "activation": "none",
            "host_verification": "not-run", "total": len(ranked),
            "results": [summary for _, summary in sorted(ranked)[:limit]]}


def cell(text):
    # External metadata remains inert text, including in generated Markdown.
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("|", "&#124;").replace("\n", " ").replace("\r", " ").replace("[", "&#91;").replace("]", "&#93;")


def render(root):
    return _render_map(root, *validate(root))


def _render_map(root, sources, entries):
    links = catalog_links.checked_links(root, config(root), entries["entries"], registry(root))
    skill_watch.inventory(root, entries["entries"])
    scan = sources["scan"]
    lines = ["# Skills Map", "", "<!-- Generated by python -m router.catalog render; edit YAML, not this file. -->", "",
             "按任务查找收藏中的技能储备。候选记录和上游内容属于参考数据，不授予执行或安装权限。", "",
             f"扫描账户：`{scan['username']}`；时间：`{scan['fetched_at']}`；{scan['pages']} 页、{scan['count']} 个去重仓库，分页读取完成。",
             f"候选来源（含人工纳入）：{len(sources['sources'])}；精选条目：{len(entries['entries'])}。自动筛选仅检查名称、简介和 topics 中的 skill，可能有漏项或误报。",
             "分页快照不具备事务一致性；完成分页不代表找全所有技能。上游原生技能调用均为 not-run。独立摘要试验另列。", "",
             "[维护与使用](../../docs/SKILLS_MAP.md) · [初次审阅与限制](reviews/initial-source-review.md) · [pstack 调查](../../docs/PSTACK.md)", ""]
    lines += ["## 按能力选择方法", "",
              "先检查本地方案。候选仅供研究，实际可用材料以当前编译计划为准。",
              "用 `python -m router.catalog guide --help` 查本地入口，用 `show ID` 查候选证据。", "",
              "| 能力 | 优先比较 | 候选 ID | 复验场景 |", "| --- | --- | --- | --- |"]
    for key, row in links["candidates"].items():
        study = links["studies"].get(row.get("study"))
        evidence = f" [摘要未见稳定增益](../../{study['report']})" if study else ""
        lines.append(f"| {cell(row['capability'])} | {cell(row['alternative'])} | "
                     f"`{key}`{evidence} | {cell(row['retest'])} |")
    lines.append("")
    for stage, title in STAGES.items():
        lines += [f"## {title}", "", "| 技能 | 用途 | 路由关联 | 采用状态 | 主要限制 |", "| --- | --- | --- | --- | --- |"]
        for key, entry in entries["entries"].items():
            if stage not in entry["stages"]:
                continue
            repo = sources["sources"][entry["source"]]["repository"]
            url = f"https://github.com/{repo}/blob/{entry['commit_sha']}/{entry['path']}"
            lines.append(f"| [{cell(entry['name'])}]({url}) | {cell(entry['purpose'])} | {cell(', '.join(entry['projects']) or '待扩展')} | {entry['adoption']} | {cell(' '.join(entry['limitations']))} |")
        lines.append("")
    lines += ["## 来源目录", "", "以下仓库由关键词筛选或人工纳入；unreviewed 表示尚未审阅，不能解释为推荐。", "",
              "About 保留上游作者简介，随收藏同步更新；选用备注保留我们的判断。上游没有简介时显示“上游未提供”。", "",
              "| 来源 | About（上游简介） | 类型 / 状态 | 选用备注 |", "| --- | --- | --- | --- |"]
    for source in sources["sources"].values():
        repo = source["repository"]
        about = source["upstream"].get("description", "").strip() or "上游未提供"
        status = [source["kind"], source["star_state"]]
        if source["upstream"].get("archived"):
            status.append("已归档")
        lines.append(f"| [{repo}](https://github.com/{repo}) | {cell(about)} | {' / '.join(status)} | {cell(source['notes'])} |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check")
    cmd = commands.add_parser("render")
    cmd.add_argument("--check", action="store_true")
    cmd = commands.add_parser("import-stars")
    cmd.add_argument("snapshot", type=Path)
    for name in ("find", "suggest"):
        cmd = commands.add_parser(name)
        cmd.add_argument("--stage", choices=STAGES)
        cmd.add_argument("--project")
        cmd.add_argument("--query", default="", required=name == "suggest")
        if name == "suggest":
            cmd.add_argument("--limit", type=int, default=3)
    commands.add_parser("show").add_argument("entry_id")
    cmd = commands.add_parser("guide", help="View the local plan first, without executing it")
    cmd.add_argument("--project", required=True)
    cmd.add_argument("--mode", required=True)
    cmd.add_argument("--task", default="")
    cmd.add_argument("--capability", action="append", default=[])
    cmd.add_argument("--research", help="Opt into inert candidate suggestions for a maintainer query")
    cmd = commands.add_parser("changes", help="Compare offline snapshots, without updating pins")
    cmd.add_argument("snapshot", type=Path)
    cmd.add_argument("--previous", type=Path)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    try:
        if args.command == "import-stars":
            path = args.snapshot.resolve()
            data = snapshot(path)
            target = safe_path(root, BASE + "starred-snapshot.json")
            old_path = safe_path(root, BASE + "sources.yaml")
            old = load_yaml(root, BASE + "sources.yaml") if old_path.exists() else {}
            content = path.read_bytes()
            sources = merge_sources(old, data, sha256_hex(content))
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
            old_path.write_text(yaml.safe_dump(sources, allow_unicode=True, sort_keys=False), encoding="utf-8")
            result = {"status": "passed", "sources": len(sources["sources"]), "activation": "none"}
        elif args.command == "changes":
            _, entries = validate(root)
            records = skill_watch.inventory(root, entries["entries"])
            current = json.loads(args.snapshot.read_text(encoding="utf-8"))
            previous = json.loads(args.previous.read_text(encoding="utf-8")) if args.previous else None
            result = skill_watch.compare(records, current, previous)
            links = catalog_links.checked_links(root, config(root), entries["entries"], registry(root))
            for record in result["records"]:
                key = record["id"]
                entry = entries["entries"][key]
                record.update(catalog_links.describe(links, key), review=entry["review"],
                              adoption=entry["adoption"], scope=entry["review_scope"])
        elif args.command == "guide":
            entries, links = {}, None
            if args.research:
                _, data = validate(root)
                entries = data["entries"]
                links = catalog_links.checked_links(root, config(root), entries, registry(root))
            result = catalog_links.guide(root, args, entries, suggest, links)
        elif args.command == "show":
            sources, entries = validate(root)
            require(args.entry_id in entries["entries"], "Unknown candidate ID")
            result = search(sources, entries, entry_id=args.entry_id)
            links = catalog_links.checked_links(root, config(root), entries["entries"], registry(root))
            result["results"][0].update(catalog_links.describe(links, args.entry_id))
        elif args.command == "suggest":
            require(not args.project or args.project in config(root)["routes"], "Unknown project")
            _, entries = validate(root)
            result = suggest(entries, args.query, args.stage, args.project, args.limit)
        elif args.command == "find":
            require(not args.project or args.project in config(root)["routes"], "Unknown project")
            result = find(root, args.stage, args.project, args.query)
        else:
            sources, entries = validate(root)
            expected = _render_map(root, sources, entries)
            path = safe_path(root, BASE + "README.md")
            if args.command == "render" and not args.check:
                path.write_text(expected, encoding="utf-8")
            else:
                require(path.is_file() and path.read_text(encoding="utf-8") == expected,
                        "Generated skills map is stale; run render")
            result = {"status": "passed", "sources": len(sources["sources"]),
                      "entries": len(entries["entries"]), "host_verification": "not-run"}
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if args.command == "guide" and result["status"] != "ready":
            return 2
        return 2 if result.get("status") == "partial" else 0
    except (RouterError, OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
