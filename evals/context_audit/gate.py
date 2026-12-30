"""The file-and-artifact interface used by fresh ablation workers."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path, PurePosixPath


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def logged(run, event, result):
    with (run / "access.jsonl").open("a", encoding="utf-8") as logfile:
        print(json.dumps({"event": event, **result}, ensure_ascii=False), file=logfile)


def main():
    run_id, operation, *args = sys.argv[1:]
    if len(run_id) != 16 or any(c not in "0123456789abcdef" for c in run_id):
        raise SystemExit("Unknown checkout")
    run = Path(__file__).resolve().parent / "runs" / run_id
    repo = run / "repo"
    outputs = json.loads((run / "outputs.json").read_text())
    tracked = set(git(repo, "ls-files", "-z").decode().rstrip("\0").split("\0"))
    if operation == "start":
        if git(repo, "status", "--porcelain") or (run / "access.jsonl").exists():
            raise SystemExit("Checkout already started or dirty")
        root = (repo / "AGENTS.md").read_bytes()
        task = (repo / "eval-input/request.txt").read_text()
        logged(run, "prefill", {"path": "AGENTS.md", "bytes": len(root),
                                 "sha256": hashlib.sha256(root).hexdigest()})
        print(root.decode())
        print(task)
    elif operation == "list":
        prefix = args[0] if args else ""
        matches = sorted(p for p in tracked if p.startswith(prefix))
        logged(run, "listing", {"prefix": prefix, "count": len(matches)})
        print("\n".join(matches))
    elif operation == "read":
        path, *bounds = args
        if path not in tracked:
            logged(run, "missing", {"path": path})
            raise SystemExit("File not in this checkout")
        body = (repo / path).read_bytes().decode()
        lines = body.splitlines(keepends=True)
        if bounds:
            start, stop = map(int, bounds)
            if not 1 <= start <= stop:
                raise SystemExit("Invalid line range")
            body = "".join(lines[start - 1:stop])
        else:
            start, stop = 1, len(lines)
        raw = body.encode()
        if len(raw) > 12_000:
            logged(run, "range-needed", {"path": path, "lines": len(lines)})
            raise SystemExit(f"Use a line range within 1–{len(lines)}")
        logged(run, "read", {"path": path, "first_line": start, "last_line": min(stop, len(lines)),
                             "complete": start == 1 and stop >= len(lines), "bytes": len(raw),
                             "sha256": hashlib.sha256(raw).hexdigest()})
        print(body, end="")
    elif operation == "put":
        path, = args
        if path not in outputs or PurePosixPath(path).name != path:
            raise SystemExit("File outside the task deliverables")
        raw = sys.stdin.buffer.read(48_001)
        if not 0 < len(raw) <= 48_000:
            raise SystemExit("Empty artifact or oversized response")
        (repo / path).write_bytes(raw)
        logged(run, "put", {"path": path, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
        print(f"Saved {path}")
    elif operation == "check":
        if "delivery.json" in outputs:
            command = ["content-check", "delivery.json"]
        else:
            command = ["reading-check", "handoff.json", "--source", "eval-input/source.json",
                       "--draft-only", "--artifact-root", "."]
        proc = subprocess.run([sys.executable, "-m", "router", *command], cwd=repo,
                              capture_output=True, text=True, timeout=20, check=False)
        logged(run, "check", {"exit": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr})
        print(proc.stdout + proc.stderr, end="")
        raise SystemExit(proc.returncode)
    else:
        raise SystemExit("Available operations: start, list, read, put, check")


if __name__ == "__main__":
    main()
