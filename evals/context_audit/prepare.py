"""Freeze counterfactual clean commits and an opaque, shuffled run queue."""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import os
import random
import shutil
import subprocess
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]


def git(root, *args, env=None):
    return subprocess.check_output(["git", "-C", str(root), *args], env=env)


def instruction_path(path: str) -> bool:
    name = PurePosixPath(path)
    return (name.suffix in (".md", ".mdc", ".rst")
            or name.name in (".cursorrules", "CLAUDE.md", "AGENTS.md")
            or path.startswith((".cursor/rules/", ".claude/"))
            or (path.startswith("skills/") and "/agents/" in path and name.suffix in (".yaml", ".yml")))


def masked(path: str) -> bool:
    return (path.startswith(("docs/qa/", "evals/probes/", "evals/context_audit/"))
            or path == "docs/WORK_ACCEPTANCE.md")


def domain(path: str) -> bool:
    return (path.startswith(("rules/", "routes/", "workflows/", "skills/"))
            and path != "rules/shared.md"
            and not path.startswith(("skills/verify-delivery/", "skills/capture-router-feedback/")))


def digest_map(files):
    return {path: hashlib.sha256(data).hexdigest() for path, data in sorted(files.items())}


def prepare(lab: Path, ref: str):
    protocol = json.loads((HERE / "protocol.json").read_text())
    lab.mkdir(mode=0o700)
    shutil.copyfile(HERE / "gate.py", lab / "gate.py")
    files = git(REPO, "ls-tree", "-r", "-z", "--name-only", ref).decode().strip("\0").split("\0")
    blobs = {path: git(REPO, "show", f"{ref}:{path}") for path in files if not masked(path)}
    text = {path: body for path, body in blobs.items() if instruction_path(path)}
    code = {path: body for path, body in blobs.items() if path not in text}
    minimal = {"AGENTS.md": protocol["minimal_root"].encode()}
    arms = {"A": text, "B": {**minimal, **{p: b for p, b in text.items() if domain(p)}}, "C": minimal}
    assert "AGENTS.md" in arms["A"] and set(arms["C"]) == {"AGENTS.md"}
    output = {"content": ["delivery.json"], "reading": ["handoff.json", "preview.html"]}
    jobs = list(itertools.product(protocol["cases"], arms, range(1, protocol["replicates_per_task_per_arm"] + 1)))
    random.Random(protocol["seed"]).shuffle(jobs)
    run_index = {}
    identities = {}
    env = {**os.environ, "GIT_AUTHOR_NAME": "Evaluation", "GIT_AUTHOR_EMAIL": "eval@example.invalid",
           "GIT_COMMITTER_NAME": "Evaluation", "GIT_COMMITTER_EMAIL": "eval@example.invalid",
           "GIT_AUTHOR_DATE": "2026-01-01T00:00:00+00:00", "GIT_COMMITTER_DATE": "2026-01-01T00:00:00+00:00"}
    for case, arm, replica in jobs:
        run_id = os.urandom(8).hex()
        run = lab / "runs" / run_id
        checkout = run / "repo"
        checkout.mkdir(parents=True)
        (run / "outputs.json").write_text(json.dumps(output[case]))
        task = {
            "eval-input/request.txt": (HERE / f"fixtures/{case}.request.txt").read_bytes(),
            "eval-input/source.json": (HERE / f"fixtures/{case}.source.json").read_bytes(),
        }
        for path, body in {**code, **task, **arms[arm]}.items():
            dest = checkout / path
            dest.parent.mkdir(exist_ok=True, parents=True)
            dest.write_bytes(body)
        git(checkout, "init", "-q", "-b", "main")
        git(checkout, "add", "--all")
        git(checkout, "-c", "commit.gpgsign=false", "commit", "-qm", "Evaluation input", env=env)
        assert not git(checkout, "status", "--porcelain")
        sha = git(checkout, "rev-parse", "HEAD").decode().strip()
        identity = identities.setdefault((case, arm), sha)
        assert identity == sha
        expected = digest_map({**code, **task, **arms[arm]})
        actual = digest_map({path: (checkout / path).read_bytes()
                             for path in git(checkout, "ls-files", "-z").decode().strip("\0").split("\0")})
        assert expected == actual
        assert {p: actual[p] for p in code | task} == digest_map(code | task)
        run_index[run_id] = {"task": case, "arm": arm, "replica": replica, "commit": sha}
    manifest = {
        "source": ref,
        "protocol_sha256": hashlib.sha256((HERE / "protocol.json").read_bytes()).hexdigest(),
        "common_blobs": digest_map(code), "arm_text": {key: digest_map(arm) for key, arm in arms.items()},
        "arm_text_bytes": {key: sum(map(len, arm.values())) for key, arm in arms.items()},
        "runs": run_index,
    }
    (lab / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    print("\n".join(run_index))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", type=Path)
    parser.add_argument("--ref", default="HEAD")
    args = parser.parse_args()
    prepare(args.lab.resolve(), git(REPO, "rev-parse", args.ref).decode().strip())
