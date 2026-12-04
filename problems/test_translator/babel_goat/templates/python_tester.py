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


__VALUE_CODEC_SOURCE__

__GRAPH_CODEC_SOURCE__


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


def observe(case, function, graph=None):
    if case["op"] == "loop":
        return {"id": case["id"], "loop_executed": True, "stdout": "", "stderr": ""}
    observation = {"id": case["id"], "exception": None, "truth": False}
    with capture_streams() as streams:
        try:
            argument_memo = {}
            context = graph.decode(case["context"]) if "context" in case else None
            arguments = context["args"] if context is not None else [decode_value(arg, argument_memo) for arg in case["args"]]
            actual = function(*arguments)
            if inspect.isawaitable(actual):
                actual = asyncio.run(actual)
        except Exception as error:
            observation["exception"] = {"types": [kind.__name__ for kind in type(error).__mro__],
                                        "message": str(error)}
        else:
            if case["op"] in ("truthy", "falsey"):
                try:
                    observation["truth"] = bool(actual)
                except Exception:
                    observation["inspection_error"] = True
            elif case["op"] != "mutation" and (case["op"] != "raises" or case.get("raise_expression")):
                try:
                    observation["value"] = encode_value(actual)
                except (ValueError, TypeError, RecursionError):
                    observation["value"] = {"t": "opaque"}
        if context is not None:
            try:
                if observation['exception'] is None and case.get('assign_result'):
                    context['result'] = actual
                observation['context'] = graph.encode(context)
            except (ValueError, TypeError, RecursionError):
                observation['inspection_error'] = True
    observation.update(streams)
    return observation


def persist(path, progress):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(progress), encoding="utf-8")
    os.replace(temporary, path)


def rpc_main(solution):
    graph = GraphCodec()
    descriptor = int(os.environ['BABEL_RPC_FD'])
    function = None
    with os.fdopen(descriptor, 'w', encoding='utf-8', buffering=1) as responses:
        for line in sys.stdin:
            case = json.loads(line)
            if case.get('close'):
                return 0
            if function is None:
                with capture_streams():
                    function = resolve_callable(load_solution(solution), CONFIG['entrypoint'])
            observation = observe(case, function, graph)
            responses.write(json.dumps(observation) + '\n')
    return 0


def main():
    solution, result = sys.argv[1:3]
    result = Path(result)
    progress = {"observations": [], "complete": False}
    persist(result, progress)
    try:
        if len(sys.argv) > 3 and sys.argv[3] == '--rpc':
            return rpc_main(solution)
        request = sys.stdin.read()
        cases = json.loads(request)["cases"] if request else DEFAULT_CASES
        function = None
        for case in cases:
            if case["op"] != "loop" and function is None:
                with capture_streams():
                    module = load_solution(solution)
                    function = resolve_callable(module, CONFIG["entrypoint"])
            progress["observations"].append(observe(case, function))
            persist(result, progress)
        progress["complete"] = True
        persist(result, progress)
        return 0
    except BaseException:
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
