#!/usr/bin/env python3
# BABEL_GOAT_CONFIG {"version":1,"entrypoint":"bump","language":"python"}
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

CONFIG = json.loads('{"version":1,"entrypoint":"bump","language":"python"}')
DEFAULT_CASES = json.loads('[{"op":"mutation","call_name":"bump","streams":{},"id":"nested/check.py:5"},{"op":"mutation","call_name":"bump","streams":{},"id":"nested/check.py:7"},{"op":"mutation","call_name":"bump","streams":{},"id":"nested/check.py:9"},{"op":"loop","loop_passed":true,"streams":{"stdout":"tick\\ntick\\n"},"iterations":2,"id":"nested/check.py:11","members":["nested/check.py:13:0","nested/check.py:14:0","nested/check.py:13:1","nested/check.py:14:1"]},{"op":"mutation","call_name":"bump","streams":{},"id":"nested/check.py:13:0"},{"op":"mutation","call_name":"bump","streams":{},"id":"nested/check.py:14:0"},{"op":"mutation","call_name":"bump","streams":{},"id":"nested/check.py:13:1"},{"op":"mutation","call_name":"bump","streams":{},"id":"nested/check.py:14:1"},{"op":"mutation","call_name":"bump","streams":{},"id":"other/check.py:3"}]')


"""Safe construction and tagged transport of released Python test values."""
import ast
from collections import Counter, defaultdict, deque
from decimal import Decimal, DecimalException


class ValueErrorInSpec(ValueError):
    pass


CONSTRUCTORS = {"set": set, "frozenset": frozenset,
                "collections.Counter": Counter, "collections.deque": deque,
                "collections.defaultdict": defaultdict, "decimal.Decimal": Decimal}
FACTORIES = {"int": int, "float": float, "bool": bool, "str": str, "list": list,
             "tuple": tuple, "dict": dict, "set": set, "frozenset": frozenset,
             "decimal.Decimal": Decimal}
DEFAULT_NAMES = {"Counter": "collections.Counter", "deque": "collections.deque",
                 "defaultdict": "collections.defaultdict", "Decimal": "decimal.Decimal"}


def expression_name(node, aliases=None):
    if isinstance(node, ast.Name):
        return (aliases or {}).get(node.id, DEFAULT_NAMES.get(node.id, node.id))
    if isinstance(node, ast.Attribute):
        return expression_name(node.value, aliases) + "." + node.attr
    raise ValueErrorInSpec("expected a constructor or qualified name")


def literal_value(node, aliases=None):
    if isinstance(node, ast.Constant):
        if node.value is None or isinstance(node.value, (bool, int, float, str)):
            return node.value
    elif isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        values = [literal_value(item, aliases) for item in node.elts]
        return {ast.List: list, ast.Tuple: tuple, ast.Set: set}[type(node)](values)
    elif isinstance(node, ast.Dict):
        if any(key is None for key in node.keys):
            raise ValueErrorInSpec("dictionary expansion is not a literal")
        return {literal_value(key, aliases): literal_value(value, aliases)
                for key, value in zip(node.keys, node.values)}
    elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        value = literal_value(node.operand, aliases)
        if isinstance(value, (int, float, Decimal)) and not isinstance(value, bool):
            return -value if isinstance(node.op, ast.USub) else value
    elif isinstance(node, ast.Call):
        name = expression_name(node.func, aliases)
        if name not in CONSTRUCTORS or any(isinstance(arg, ast.Starred) for arg in node.args):
            raise ValueErrorInSpec("unsupported value constructor")
        if any(keyword.arg is None for keyword in node.keywords):
            raise ValueErrorInSpec("constructor keyword expansion is not supported")
        arguments = []
        for index, arg in enumerate(node.args):
            if name == "collections.defaultdict" and index == 0 and not (isinstance(arg, ast.Constant) and arg.value is None):
                factory = expression_name(arg, aliases)
                if factory not in FACTORIES:
                    raise ValueErrorInSpec("defaultdict factory must be a supported builtin")
                arguments.append(FACTORIES[factory])
            else:
                arguments.append(literal_value(arg, aliases))
        keywords = {keyword.arg: literal_value(keyword.value, aliases) for keyword in node.keywords}
        return CONSTRUCTORS[name](*arguments, **keywords)
    raise ValueErrorInSpec("argument and expected values must use the released value grammar")


def encode_literal(node, aliases=None):
    try:
        return encode_value(literal_value(node, aliases))
    except (ValueError, TypeError, SyntaxError, OverflowError, RecursionError, DecimalException) as exc:
        raise ValueErrorInSpec(str(exc)) from exc


def encode_value(value, memo=None):
    if value is None:
        return {"t": "none"}
    if isinstance(value, bool):
        return {"t": "bool", "v": value}
    if isinstance(value, int):
        return {"t": "int", "v": str(value)}
    if isinstance(value, float):
        return {"t": "float", "v": repr(value)}
    if isinstance(value, Decimal):
        return {"t": "decimal", "v": str(value)}
    if isinstance(value, str):
        return {"t": "str", "v": value}
    if not isinstance(value, (list, tuple, deque, set, frozenset, dict)):
        raise ValueErrorInSpec("unsupported value type: " + type(value).__name__)
    memo = {} if memo is None else memo
    if id(value) in memo:
        return {"t": "ref", "v": memo[id(value)]}
    identity = len(memo)
    memo[id(value)] = identity
    if isinstance(value, (list, tuple, deque)):
        kind = "deque" if isinstance(value, deque) else "tuple" if isinstance(value, tuple) else "list"
        result = {"t": kind, "id": identity, "v": [encode_value(item, memo) for item in value]}
        if kind == "deque":
            result["maxlen"] = value.maxlen
        return result
    if isinstance(value, (set, frozenset)):
        return {"t": "frozenset" if isinstance(value, frozenset) else "set", "id": identity,
                "v": [encode_value(item, memo) for item in value]}
    kind = "counter" if isinstance(value, Counter) else "defaultdict" if isinstance(value, defaultdict) else "dict"
    result = {"t": kind, "id": identity,
              "v": [[key if isinstance(key, str) else encode_value(key, memo), encode_value(item, memo)]
                    for key, item in value.items()]}
    if kind == "defaultdict":
        result["factory"] = next((name for name, factory in FACTORIES.items() if factory is value.default_factory), None)
    return result


def decode_value(value, memo=None):
    memo = {} if memo is None else memo
    kind = value["t"]
    if kind == "none":
        return None
    if kind in ("bool", "str"):
        return value["v"]
    if kind in ("int", "float", "decimal"):
        return {"int": int, "float": float, "decimal": Decimal}[kind](value["v"])
    if kind == "ref":
        return memo[value["v"]]
    if kind in ("list", "tuple", "set", "frozenset", "deque"):
        result = deque(maxlen=value.get("maxlen")) if kind == "deque" else set() if kind == "set" else []
        if "id" in value:
            memo[value["id"]] = result
        for item in value["v"]:
            decoded = decode_value(item, memo)
            result.add(decoded) if kind == "set" else result.append(decoded)
        if kind in ("tuple", "frozenset"):
            result = {"tuple": tuple, "frozenset": frozenset}[kind](result)
            if "id" in value:
                memo[value["id"]] = result
        return result
    if kind in ("dict", "counter", "defaultdict"):
        result = Counter() if kind == "counter" else defaultdict(FACTORIES.get(value.get("factory"))) if kind == "defaultdict" else {}
        if "id" in value:
            memo[value["id"]] = result
        for key, item in value["v"]:
            decoded_key = key if isinstance(key, str) else decode_value(key, memo)
            decoded_item = decode_value(item, memo)
            result[decoded_key] = decoded_item
        return result
    raise ValueErrorInSpec("unsupported encoded value")


"""Keep released container identities while exchanging mutable runtime state."""
from collections import deque




def containers(value, seen=None):
    seen = set() if seen is None else seen
    if not isinstance(value, (list, tuple, deque, set, frozenset, dict)) or id(value) in seen:
        return
    seen.add(id(value))
    yield value
    children = [item for pair in value.items() for item in pair] if isinstance(value, dict) else value
    for child in children:
        yield from containers(child, seen)


def remap_wire(value, identities):
    if isinstance(value, dict):
        if value.get('t') == 'ref':
            value['v'] = identities[value['v']]
        elif 't' in value and 'id' in value:
            value['id'] = identities[value['id']]
        for item in value.values():
            remap_wire(item, identities)
    elif isinstance(value, list):
        for item in value:
            remap_wire(item, identities)


class GraphCodec:
    def __init__(self):
        self.objects = {}
        self.identities = {}
        self.next_id = 0

    def encode(self, value):
        memo = {}
        wire = encode_value(value, memo)
        mapping = {}
        for item in containers(value):
            native = id(item)
            if native not in self.identities:
                self.identities[native] = self.next_id
                self.objects[self.next_id] = item
                self.next_id += 1
            mapping[memo[native]] = self.identities[native]
        remap_wire(wire, mapping)
        return wire

    def decode(self, wire):
        received = {}
        value = decode_value(wire, received)
        by_native = {id(item): identity for identity, item in received.items()}
        restored = {}

        def restore(item):
            native = id(item)
            if native not in by_native:
                return item
            if native in restored:
                return restored[native]
            identity = by_native[native]
            existing = self.objects.get(identity)
            mutable = isinstance(item, (list, dict, set, deque))
            target = existing if mutable and type(existing) is type(item) else item
            restored[native] = target
            if isinstance(item, dict):
                entries = [(restore(key), restore(child)) for key, child in item.items()]
                target.clear()
                target.update(entries)
                if hasattr(item, 'default_factory'):
                    target.default_factory = item.default_factory
            elif isinstance(item, (list, deque)):
                entries = [restore(child) for child in item]
                target.clear()
                target.extend(entries)
            elif isinstance(item, set):
                entries = [restore(child) for child in item]
                target.clear()
                target.update(entries)
            elif isinstance(item, (tuple, frozenset)):
                target = type(item)(restore(child) for child in item)
                # Retain immutable identity when all component references are unchanged.
                if type(existing) is type(item) and len(existing) == len(target) and all(a is b for a, b in zip(existing, target)):
                    target = existing
                restored[native] = target
            if existing is not None and existing is not target:
                self.identities.pop(id(existing), None)
            self.objects[identity] = target
            self.identities[id(target)] = identity
            self.next_id = max(self.next_id, identity + 1)
            return target
        return restore(value)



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
