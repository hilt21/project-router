"""Read anonymous artifact packets and write rubric decisions."""
from pathlib import Path
import json
import sys


def main():
    task, action, *arguments = sys.argv[1:]
    if task not in ("content", "reading"):
        raise SystemExit("Unknown task")
    folder = Path(__file__).resolve().parent / task
    ids = (folder / "index.txt").read_text().split()
    if action == "list":
        print((folder / "rubric.txt").read_text())
        print("\n".join(ids))
    elif action == "read" and len(arguments) == 1 and arguments[0] in ids:
        print((folder / (arguments[0] + ".txt")).read_text())
    elif action == "put":
        incoming = json.load(sys.stdin)
        if incoming.keys() != set(ids):
            raise SystemExit("Score every anonymous ID exactly once")
        for result in incoming.values():
            points = result.get("points")
            reasons = result.get("reasons")
            if (not isinstance(points, list) or len(points) != 3 or any(type(x) is not bool for x in points)
                    or not isinstance(reasons, list) or len(reasons) != 3
                    or any(not isinstance(x, str) or not x.strip() for x in reasons)):
                raise SystemExit("Each decision needs three boolean items and three short artifact reasons")
        (folder / "scores.json").write_text(json.dumps(incoming, ensure_ascii=False, indent=2) + "\n")
        print(f"Saved {len(ids)} blinded decisions")
    else:
        raise SystemExit("Available operations: list, read ID, put")


if __name__ == "__main__":
    main()
