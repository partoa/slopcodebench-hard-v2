"""Black-box evidence capture for independently authored checkpoint tests."""
import hashlib
import itertools
import json
import os
from pathlib import Path
import platform
import subprocess
import time

import pytest

APP = Path(__file__).resolve().parents[1]
RUN_ROOT = APP.parents[1]
PYTHON = RUN_ROOT / ".venv/bin/python"
ENTRYPOINT = APP / "babel_code_goat.py"
COUNTER = itertools.count(1)


def source_identity():
    paths = sorted(path for path in APP.rglob("*") if path.is_file()
                   and "__pycache__" not in path.parts and path.suffix != ".pyc")
    hashes = {str(path.relative_to(APP)): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
    aggregate = hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()
    return {"aggregate_sha256": aggregate, "files": hashes}


@pytest.fixture
def invoke(tmp_path):
    record_dir = Path(os.environ["ARMC_EVIDENCE_DIR"])
    record_dir.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env.update(PYTHONDONTWRITEBYTECODE="1", TMPDIR=str(RUN_ROOT / "engineering/tmp"),
               TZ="UTC", LC_ALL="C.UTF-8")

    def run(*arguments, executable=False, cwd=None, timeout=15):
        command = ([str(APP / "babel_code_goat")] if executable else [str(PYTHON), str(ENTRYPOINT)])
        command.extend(str(argument) for argument in arguments)
        working = Path(cwd or RUN_ROOT).resolve()
        started = time.time()
        identity = source_identity()
        timed_out = False
        try:
            process = subprocess.run(command, cwd=working, env=env, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, timeout=timeout)
            stdout, stderr, code = process.stdout, process.stderr, process.returncode
        except subprocess.TimeoutExpired as exc:
            stdout, stderr, code = exc.stdout or b"", exc.stderr or b"", None
            timed_out = True
        stem = f"{next(COUNTER):04d}_{arguments[0] if arguments else 'cli'}"
        (record_dir / (stem + ".stdout")).write_bytes(stdout)
        (record_dir / (stem + ".stderr")).write_bytes(stderr)
        record = {"command": command, "cwd": str(working), "timeout_seconds": timeout,
                  "started_unix": started, "duration_seconds": time.time() - started,
                  "exit_code": code, "timed_out": timed_out,
                  "stdout_path": stem + ".stdout", "stderr_path": stem + ".stderr",
                  "environment": {key: env[key] for key in ["PATH", "TMPDIR", "TZ", "LC_ALL", "PYTHONDONTWRITEBYTECODE"]},
                  "python_version": platform.python_version(), "source": identity,
                  "authored_test": os.environ.get("PYTEST_CURRENT_TEST")}
        (record_dir / (stem + ".json")).write_text(json.dumps(record, indent=2) + "\n")
        assert not timed_out, f"CLI timed out; evidence {stem}"
        return subprocess.CompletedProcess(command, code, stdout.decode("utf-8"), stderr.decode("utf-8"))
    return run


@pytest.fixture
def make_case(tmp_path):
    def create(source, solution, language, suffix=None):
        tests_dir = tmp_path / "tests directory λ"
        tests_dir.mkdir(exist_ok=True)
        (tests_dir / "tests.py").write_text(source, encoding="utf-8")
        extension = suffix or {"python": "py", "javascript": "js", "typescript": "ts"}[language]
        path = tmp_path / ("solution file λ." + extension)
        path.write_text(solution, encoding="utf-8")
        return tests_dir, path
    return create
