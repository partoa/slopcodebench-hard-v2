"""Run the existing tester and reconcile every discovered ID at the boundary."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from .discovery import DiscoveryError, discover, validate_binding
from .generation import EXTENSIONS, existing_config, read_config
from .semantics import interpret_progress


def error_result(ids=()):
    return {"status": "error", "passed": [], "failed": list(ids)}


def reconcile(ids, progress, process_failed):
    if not isinstance(progress, dict):
        return error_result(ids)
    passed, failed = progress.get("passed", []), progress.get("failed", [])
    if not isinstance(passed, list) or not isinstance(failed, list):
        return error_result(ids)
    observed = passed + failed
    if (any(not isinstance(item, str) or item not in ids for item in observed)
            or len(set(observed)) != len(observed)):
        return error_result(ids)
    pass_set = set(passed)
    complete = progress.get("complete") is True and len(observed) == len(ids)
    status = "error" if process_failed or not complete else ("fail" if failed else "pass")
    return {"status": status,
            "passed": [item for item in ids if item in pass_set],
            "failed": [item for item in ids if item not in pass_set]}


def run_tests(solution_path, tests_dir, language, timeout=30.0, tolerance=0.0):
    tester = (Path(tests_dir) / ("tester." + EXTENSIONS[language])).resolve()
    config = existing_config(tests_dir, language)
    try:
        cases = discover(tests_dir, config["entrypoint"] if config else None)
    except DiscoveryError:
        return error_result()
    ids = [case["id"] for case in cases]
    try:
        if not tester.is_file():
            return error_result(ids)
        config = read_config(tester, language)
        validate_binding(cases, config["entrypoint"])
        solution = Path(solution_path).resolve()
        if not solution.is_file():
            return error_result(ids)
        if language == "python":
            command = [sys.executable, str(tester)]
        else:
            node = shutil.which("node")
            if node is None:
                return error_result(ids)
            command = [node, "--no-warnings", "--experimental-vm-modules", str(tester)]
        if cases.sources is not None:
            from .dynamic import run_program
            return run_program(command, solution, cases, timeout, tolerance)
        with tempfile.TemporaryDirectory(prefix="babel-goat-") as temporary:
            result_path = Path(temporary) / "result.json"
            command.extend([str(solution), str(result_path)])
            failed = False
            try:
                process = subprocess.run(command, input=json.dumps({"cases": cases}),
                                         text=True, encoding="utf-8", errors="replace",
                                         stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                         cwd=solution.parent, timeout=timeout)
                failed = process.returncode != 0
            except subprocess.TimeoutExpired:
                failed = True
            try:
                progress = json.loads(result_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                progress = None
            return reconcile(ids, interpret_progress(cases, progress, tolerance), failed)
    except (OSError, ValueError, TypeError, KeyError):
        return error_result(ids)
