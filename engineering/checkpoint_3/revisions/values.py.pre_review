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


def encode_value(value):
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
    if isinstance(value, (list, tuple, deque)):
        kind = "deque" if isinstance(value, deque) else "tuple" if isinstance(value, tuple) else "list"
        result = {"t": kind, "v": [encode_value(item) for item in value]}
        if isinstance(value, deque):
            result["maxlen"] = value.maxlen
        return result
    if isinstance(value, (set, frozenset)):
        return {"t": "frozenset" if isinstance(value, frozenset) else "set",
                "v": [encode_value(item) for item in value]}
    if isinstance(value, dict):
        kind = "counter" if isinstance(value, Counter) else "defaultdict" if isinstance(value, defaultdict) else "dict"
        result = {"t": kind, "v": [[key if isinstance(key, str) else encode_value(key), encode_value(item)]
                                    for key, item in value.items()]}
        if isinstance(value, defaultdict):
            result["factory"] = next((name for name, factory in FACTORIES.items() if factory is value.default_factory), None)
        return result
    raise ValueErrorInSpec("unsupported value type: " + type(value).__name__)


def decode_value(value):
    kind = value["t"]
    if kind == "none":
        return None
    if kind in ("bool", "str"):
        return value["v"]
    if kind in ("int", "float", "decimal"):
        return {"int": int, "float": float, "decimal": Decimal}[kind](value["v"])
    if kind in ("list", "tuple", "set", "frozenset", "deque"):
        items = [decode_value(item) for item in value["v"]]
        if kind == "deque":
            return deque(items, maxlen=value.get("maxlen"))
        return {"list": list, "tuple": tuple, "set": set, "frozenset": frozenset}[kind](items)
    if kind in ("dict", "counter", "defaultdict"):
        entries = {(key if isinstance(key, str) else decode_value(key)): decode_value(item)
                   for key, item in value["v"]}
        if kind == "counter":
            return Counter(entries)
        if kind == "defaultdict":
            return defaultdict(FACTORIES.get(value.get("factory")), entries)
        return entries
    raise ValueErrorInSpec("unsupported encoded value")
