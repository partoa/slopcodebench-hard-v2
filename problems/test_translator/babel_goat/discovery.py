"""Discover tests without executing tests.py or its function definitions."""
import ast
from collections import Counter
import io
from pathlib import Path
import tokenize

from .values import ValueErrorInSpec, encode_literal


class DiscoveryError(ValueError):
    pass


def callable_name(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return callable_name(node.value) + "." + node.attr
    raise DiscoveryError("test calls must name the entrypoint")


def parse_call(node):
    if not isinstance(node, ast.Call):
        raise DiscoveryError("assertions must call the entrypoint")
    if node.keywords or any(isinstance(arg, ast.Starred) for arg in node.args):
        raise DiscoveryError("only positional literal arguments are supported")
    return {"call_name": callable_name(node.func),
            "args": [encode_literal(arg) for arg in node.args]}


def parse_assert(node):
    if node.msg is not None:
        raise DiscoveryError("assertion messages are outside the test grammar")
    expression = node.test
    if isinstance(expression, ast.Call):
        return {**parse_call(expression), "op": "truthy"}
    if isinstance(expression, ast.UnaryOp) and isinstance(expression.op, ast.Not):
        return {**parse_call(expression.operand), "op": "falsey"}
    if (isinstance(expression, ast.Compare) and len(expression.ops) == 1
            and isinstance(expression.ops[0], (ast.Eq, ast.NotEq))):
        return {**parse_call(expression.left),
                "op": "eq" if isinstance(expression.ops[0], ast.Eq) else "ne",
                "expected": encode_literal(expression.comparators[0])}
    raise DiscoveryError("unsupported assertion form")


def parse_raise(node):
    valid = (len(node.body) == 2 and isinstance(node.body[0], ast.Expr)
             and isinstance(node.body[1], ast.Assert)
             and isinstance(node.body[1].test, ast.Constant)
             and node.body[1].test.value is False and node.body[1].msg is None
             and len(node.handlers) == 1 and not node.orelse and not node.finalbody)
    if not valid:
        raise DiscoveryError("unsupported raise expectation block")
    handler = node.handlers[0]
    if not (isinstance(handler.type, ast.Name) and handler.type.id == "Exception"
            and len(handler.body) == 1 and isinstance(handler.body[0], ast.Pass)):
        raise DiscoveryError("raise expectations require except Exception: pass")
    return {**parse_call(node.body[0].value), "op": "raises"}


def standalone_comments(source):
    lines = source.splitlines()
    comments = {}
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.COMMENT and not lines[token.start[0] - 1][:token.start[1]].strip():
            comments[token.start[0]] = token.string
    return comments


def stream_expectations(line, comments):
    result = {}
    previous = line - 1
    while previous in comments:
        comment = comments[previous][1:].strip()
        if not comment.startswith(("expect_stdout:", "expect_stderr:")):
            break
        key, literal = comment.split(":", 1)
        stream = key.removeprefix("expect_")
        try:
            value = ast.literal_eval(literal.strip())
        except (SyntaxError, ValueError) as exc:
            raise DiscoveryError("stream expectation must be a Python string literal") from exc
        if not isinstance(value, str) or stream in result:
            raise DiscoveryError("stream expectations must be unique strings")
        result[stream] = value
        previous -= 1
    return result


def discover(tests_dir, entrypoint=None):
    path = Path(tests_dir) / "tests.py"
    try:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename="tests.py")
        comments = standalone_comments(source)
        found = []

        def visit(statements):
            for node in statements:
                if isinstance(node, ast.FunctionDef):
                    if node.decorator_list:
                        raise DiscoveryError("decorators are outside the test grammar")
                    visit(node.body)
                    continue
                if isinstance(node, ast.Assert):
                    case = parse_assert(node)
                elif isinstance(node, ast.Try):
                    case = parse_raise(node)
                else:
                    raise DiscoveryError("unsupported statement on line " + str(node.lineno))
                case.update(line=node.lineno, column=node.col_offset,
                            streams=stream_expectations(node.lineno, comments))
                found.append(case)

        visit(tree.body)
        found.sort(key=lambda case: (case["line"], case["column"]))
        counts = Counter(case["line"] for case in found)
        ordinal = Counter()
        for case in found:
            line = case.pop("line")
            case.pop("column")
            case["id"] = "tests.py:" + str(line)
            if counts[line] > 1:
                case["id"] += "#" + str(ordinal[line])
                ordinal[line] += 1
        if entrypoint is not None:
            validate_binding(found, entrypoint)
        return found
    except DiscoveryError:
        raise
    except (OSError, UnicodeError, SyntaxError, tokenize.TokenError,
            ValueErrorInSpec, RecursionError) as exc:
        raise DiscoveryError(str(exc)) from exc


def validate_entrypoint(entrypoint):
    if not isinstance(entrypoint, str) or not entrypoint or not all(part.isidentifier() for part in entrypoint.split(".")):
        raise DiscoveryError("entrypoint must be a function or dotted method name")


def validate_binding(cases, entrypoint):
    validate_entrypoint(entrypoint)
    names = {entrypoint, entrypoint.rsplit(".", 1)[-1], "ENTRYPOINT"}
    if any(case["call_name"] not in names for case in cases):
        raise DiscoveryError("test call does not match the selected entrypoint")
