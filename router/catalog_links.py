"""Evidence and maintainer views only. The compiler never imports this module."""
from .compiler import Compiler
from .disclosure import disclose
from .repository import SHA, load_json, load_yaml, read_text, require, safe_path, strings
from .routing import load_route


def _check_provenance(root, entries, local):
    for path in {e["provenance"] for e in entries.values() if e.get("provenance")}:
        data = load_yaml(root, path)
        require(data.get("mechanisms"), f"Missing mechanisms in {path}")
        for item in data["mechanisms"]:
            require(("local_skill" in item) != ("local_contract" in item),
                    f"Expected one local target in {path}")
            if "local_skill" in item:
                require(item["local_skill"] in local, f"Unknown provenance skill in {path}")
            for field in ("local_contract", "implementation_path"):
                if field in item:
                    read_text(root, item[field])
            if "local_contract" in item:
                require("implementation_path" in item, f"Missing local implementation in {path}")
            if "historical_contract" in item:
                old = item["historical_contract"]
                require(SHA.fullmatch(old["commit_sha"]), "Historical contract needs a commit")
                safe_path(root, old["path"])  # historical files need not exist at HEAD


def checked_links(root, cfg, entries, local):
    _check_provenance(root, entries, local)
    data = load_yaml(root, "catalog/skills/capabilities.yaml")
    require(data.get("schema_version") == 1 and set(data["candidates"]) == set(entries),
            "Capability links must cover the candidate inventory")
    linked = {}
    for key, row in data["candidates"].items():
        required = {"capability", "alternative", "retest"}
        require(required <= set(row) <= required | {"study"} and
                all(isinstance(value, str) and value.strip() for value in row.values()),
                f"Invalid capability record: {key}")
        if "study" in row:
            linked.setdefault(row["study"], set()).add(key)
    require(set(linked) == set(data["studies"]), "Study links differ from study index")
    for name, keys in linked.items():
        study = data["studies"][name]
        require(set(study) == {"reviewed", "scope", "outcome", "report", "screening", "holdout"}
                and study["scope"] == "method-summary" and study["outcome"] == "no-stable-gain",
                "Only summary trials with no admission are supported")
        read_text(root, study["report"])
        pilot = load_json(root, study["screening"])
        trial = load_json(root, study["holdout"])
        require(keys == set(pilot["disposition"]) == set(trial["decision"])
                and pilot["manifest"]["methods"] == trial["manifest"]["methods"]
                and keys == set(trial["manifest"]["methods"]), "Evidence subjects differ")
        for key in keys:
            require(entries[key]["commit_sha"] == study["reviewed"], f"Stale study link: {key}")
            decision = trial["decision"][key]
            require(pilot["disposition"][key] == decision["admission"] == entries[key]["adoption"] == "candidate"
                    and decision["native_auto_invocation"] is False and decision["default_context"] is False,
                    f"Summary trials do not activate {key}")
    for project, modes in data["research_views"].items():
        route = load_route(root, project, cfg)
        for mode in modes:
            ids = strings(modes, mode, True)
            require(mode in route["modes"] and set(ids) <= entries.keys(),
                    f"Unknown research link for {project}/{mode}")
    return data


def describe(data, key):
    row = data["candidates"][key]
    result = {"capability": row["capability"], "alternative": row["alternative"], "retest": row["retest"]}
    if "study" in row:
        result["assessment"] = data["studies"][row["study"]]
    return result


def guide(root, args, entries, suggest, links=None):
    compiler = Compiler(root)
    plan, _ = compiler.compile(args.project, args.task, args.capability, args.mode)
    view = disclose(compiler, plan)
    view.update(layer="capability-guide", activation="none", delivery_checks=[], research_candidates=[])
    if plan["status"] != "ready":
        return view
    view["delivery_checks"] = plan.get("delivery_checks", [])
    view["route"] = compiler.cfg["routes"][args.project]
    if args.research:
        allowed = {k: e for k, e in entries.items() if args.project in e["projects"]}
        extra = links["research_views"].get(args.project, {}).get(args.mode, [])
        # A quotation in a free-text task is insufficient evidence of intent.
        # Out-of-project research requires an exact capability label or candidate ID.
        query = args.research.strip()
        for key in extra:
            if query in (key, links["candidates"][key]["capability"]):
                allowed[key] = entries[key]
                query = key
                break
        view["research_candidates"] = suggest({"entries": allowed}, query)["results"]
    return view
