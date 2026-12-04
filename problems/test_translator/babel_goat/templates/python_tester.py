#!/usr/bin/env python3
# BABEL_GOAT_CONFIG __CONFIG_JSON__
"""Generated real-Python test runner; case input is private to the CLI."""
import asyncio
from contextlib import contextmanager
import importlib.machinery
import importlib.util
import inspect
import io
import json
import os
from pathlib import Path
import sys
import tempfile

CONFIG = json.loads(__CONFIG_LITERAL__)
DEFAULT_CASES = json.loads(__CASES_LITERAL__)


def decode(value):
    kind = value["t"]
    if kind == "none":
        return None
    if kind in ("bool", "str"):
        return value["v"]
    if kind == "int":
        return int(value["v"])
    if kind == "float":
        return float(value["v"])
    if kind in ("list", "tuple"):
        items = [decode(item) for item in value["v"]]
        return tuple(items) if kind == "tuple" else items
    if kind == "dict":
        return {key: decode(item) for key, item in value["v"]}
    raise ValueError("unsupported encoded value")


def deep_equal(actual, expected):
    if isinstance(expected, (list, tuple)):
        return (isinstance(actual, (list, tuple)) and len(actual) == len(expected)
                and all(deep_equal(a, b) for a, b in zip(actual, expected)))
    if isinstance(expected, dict):
        return (isinstance(actual, dict) and actual.keys() == expected.keys()
                and all(deep_equal(actual[key], item) for key, item in expected.items()))
    if isinstance(expected, (bool, int, float)):
        return isinstance(actual, (bool, int, float)) and actual == expected
    return type(actual) is type(expected) and actual == expected


@contextmanager
def capture_streams():
    """Capture Python writes and descriptor writes without trimming raw text."""
    original = (sys.stdout, sys.stderr)
    saved = (os.dup(1), os.dup(2))
    captured = {}
    files = (tempfile.TemporaryFile(), tempfile.TemporaryFile())
    wrappers = []
    try:
        for stream in original:
            stream.flush()
        for descriptor, stream in zip((1, 2), files):
            os.dup2(stream.fileno(), descriptor)
            wrappers.append(io.TextIOWrapper(os.fdopen(os.dup(descriptor), "wb"),
                                              encoding="utf-8", newline="", write_through=True))
        sys.stdout, sys.stderr = wrappers
        yield captured
    finally:
        for wrapper in wrappers:
            try:
                wrapper.flush()
            except (OSError, ValueError):
                pass
        sys.stdout, sys.stderr = original
        for descriptor, restore in zip((1, 2), saved):
            os.dup2(restore, descriptor)
            os.close(restore)
        for name, stream in zip(("stdout", "stderr"), files):
            stream.seek(0)
            captured[name] = stream.read().decode("utf-8", errors="replace")
            stream.close()
        for wrapper in wrappers:
            wrapper.close()


def load_solution(path):
    sys.path.insert(0, str(Path(path).parent))
    loader = importlib.machinery.SourceFileLoader("_babel_solution", path)
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    sys.modules[loader.name] = module
    loader.exec_module(module)
    return module


def bind_method(candidate, name):
    if not inspect.isclass(candidate):
        method = getattr(candidate, name, None)
        return method if callable(method) else None
    descriptor = inspect.getattr_static(candidate, name, None)
    if isinstance(descriptor, (staticmethod, classmethod)):
        method = getattr(candidate, name)
    elif callable(descriptor):
        method = getattr(candidate(), name)
    else:
        return None
    return method if callable(method) else None


def resolve_callable(module, name):
    if "." in name:
        parts = name.split(".")
        owner = module
        for part in parts[:-1]:
            owner = getattr(owner, part)
        method = bind_method(owner, parts[-1])
        if method is not None:
            return method
    direct = getattr(module, name, None)
    if callable(direct):
        return direct
    for candidate in vars(module).values():
        if inspect.isclass(candidate):
            method = bind_method(candidate, name)
            if method is not None:
                return method
    raise ValueError("no callable found for entrypoint " + name)


def evaluate(case, function):
    raised = False
    actual = None
    with capture_streams() as streams:
        try:
            actual = function(*(decode(arg) for arg in case["args"]))
            if inspect.isawaitable(actual):
                actual = asyncio.run(actual)
        except Exception:
            raised = True
    operation = case["op"]
    if operation == "raises":
        passed = raised
    elif raised:
        passed = False
    elif operation == "truthy":
        passed = bool(actual)
    elif operation == "falsey":
        passed = not actual
    else:
        equal = deep_equal(actual, decode(case["expected"]))
        passed = equal if operation == "eq" else not equal
    return passed and all(streams[name] == text for name, text in case["streams"].items())


def persist(path, progress):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(progress), encoding="utf-8")
    os.replace(temporary, path)


def main():
    solution, result = sys.argv[1:3]
    result = Path(result)
    progress = {"passed": [], "failed": [], "complete": False}
    persist(result, progress)
    try:
        request = sys.stdin.read()
        cases = json.loads(request)["cases"] if request else DEFAULT_CASES
        with capture_streams():
            module = load_solution(solution)
            function = resolve_callable(module, CONFIG["entrypoint"])
        for case in cases:
            passed = evaluate(case, function)
            progress["passed" if passed else "failed"].append(case["id"])
            persist(result, progress)
        progress["complete"] = True
        persist(result, progress)
        return 0
    except BaseException:
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
