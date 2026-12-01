"""Compare two router CLIs on the same input tree, including source identity."""
import argparse
import subprocess
import sys
from pathlib import Path


def cases(reference, root):
    # Enumerate from the reference implementation so a missing candidate mode
    # or design combination cannot silently reduce coverage.
    sys.path.insert(0, str(reference))
    from router import core

    cfg = core.config(root)
    for path in sorted((root / "evals").glob("*routing.yaml")):
        suite = core.load_yaml(root, path.relative_to(root).as_posix())
        for case in suite["cases"]:
            args = ["--project", case["project_id"], "--task", case["task"]]
            if "mode" in case:
                args.extend(["--mode", case["mode"]])
            for capability in case["capabilities"]:
                args.extend(["--capability", capability])
            if case.get("generate_images"):
                args.append("--generate-images")
            yield case["id"], args, case.get("expected_error")

    capabilities = [arg for cap in cfg["capabilities"] for arg in ("--capability", cap)]
    for project in cfg["routes"]:
        for mode in core.route_config(root, project)["modes"]:
            args = ["--project", project, "--task", "", "--mode", mode, *capabilities]
            yield f"{project}/{mode}", args, None

    if "design-library" in core.registry(root, cfg):
        from router import design

        for project, entries, generate in design.validation_requests(root, cfg):
            route = core.route_config(root, project)
            for mode in route["modes"]:
                if mode in route.get("needs_input_modes", []):
                    continue
                args = ["--project", project, "--task", "", "--mode", mode, *capabilities]
                for entry in entries:
                    args.extend(["--design-entry", entry])
                if generate:
                    args.append("--generate-images")
                yield f"{project}/{mode}/{'+'.join(entries)}", args, None


def run(implementation, root, command, args):
    result = subprocess.run([sys.executable, "-m", "router", "--root", str(root), command, *args],
                            cwd=implementation, capture_output=True)
    return result.returncode, result.stdout, result.stderr


def compare(reference, candidate, root):
    if reference == candidate:
        raise ValueError("Use distinct reference and candidate checkouts")
    for checkout in (reference, candidate):
        if not (checkout / "router" / "__main__.py").is_file():
            raise ValueError(f"Router checkout missing: {checkout}")
    count = 0
    for label, args, error in cases(reference, root):
        for command in ("plan", "packet"):
            baseline = run(reference, root, command, args)
            code, stdout, stderr = baseline
            if error:
                valid = code == 1 and error.encode() in stderr
            else:
                valid = code in {0, 2} and bool(stdout) and not stderr
            if not valid:
                raise SystemExit(f"Unexpected reference result for {label} ({command}): {baseline!r}"[:1200])
            actual = run(candidate, root, command, args)
            for field, before, after in zip(("exit code", "stdout", "stderr"), baseline, actual, strict=True):
                if before != after:
                    raise SystemExit(f"Mismatch in {field} for {label} ({command})")
            count += 1
    print(f"Passed {count} CLI comparisons (exit code, stdout and stderr)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path, help="Reference checkout; also supplies the shared input files")
    parser.add_argument("--candidate", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--inputs", type=Path, help="Use another shared fixture checkout, e.g. a channel source")
    args = parser.parse_args()
    compare(args.reference.resolve(), args.candidate.resolve(), (args.inputs or args.reference).resolve())
