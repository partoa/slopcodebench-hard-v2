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
