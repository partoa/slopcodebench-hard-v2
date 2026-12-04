"""Lossless transport of the released Python literal value grammar."""
import ast
import math


class ValueErrorInSpec(ValueError):
    pass


def encode_literal(node):
    try:
        value = ast.literal_eval(node)
    except (ValueError, TypeError, SyntaxError, OverflowError, RecursionError) as exc:
        raise ValueErrorInSpec("argument and expected values must be literals") from exc
    return encode_value(value)


def encode_value(value):
    if value is None:
        return {"t": "none"}
    if isinstance(value, bool):
        return {"t": "bool", "v": value}
    if isinstance(value, int):
        return {"t": "int", "v": str(value)}
    if isinstance(value, float):
        return {"t": "float", "v": repr(value)}
    if isinstance(value, str):
        return {"t": "str", "v": value}
    if isinstance(value, (list, tuple)):
        return {"t": "tuple" if isinstance(value, tuple) else "list",
                "v": [encode_value(item) for item in value]}
    if isinstance(value, dict):
        if any(not isinstance(key, str) for key in value):
            raise ValueErrorInSpec("dictionary keys must be strings")
        return {"t": "dict", "v": [[key, encode_value(item)] for key, item in value.items()]}
    raise ValueErrorInSpec("unsupported literal type: " + type(value).__name__)
