"""Discover declarative Python tests without executing their source."""
import ast
from collections import Counter
from decimal import Decimal
import io
import math
from pathlib import Path
import re
import tokenize

from .values import ValueErrorInSpec, encode_literal, expression_name, literal_value
from .expressions import trace_expression
from .parameterization import ParameterizationError, expand


class DiscoveryError(ValueError):
    pass


def callable_name(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return callable_name(node.value) + "." + node.attr
    raise DiscoveryError("test calls must name the entrypoint")


def parse_call(node, aliases=None):
    if not isinstance(node, ast.Call):
        raise DiscoveryError("assertions must call the entrypoint")
    if node.keywords or any(isinstance(arg, ast.Starred) for arg in node.args):
        raise DiscoveryError("only positional value arguments are supported")
    return {"call_name": callable_name(node.func), "args": [encode_literal(arg, aliases) for arg in node.args]}


def call_and_expected(left, right, aliases):
    for candidate, expected in ((left, right), (right, left)):
        try:
            return {**parse_call(candidate, aliases), "expected": encode_literal(expected, aliases)}
        except (DiscoveryError, ValueErrorInSpec):
            pass
    raise DiscoveryError("comparison needs one entrypoint call and one allowed value")


def tolerance_value(node, aliases):
    value = literal_value(node, aliases)
    if not isinstance(value, (bool, int, float, Decimal)) or value < 0:
        raise DiscoveryError("tolerance must be a nonnegative numeric value")
    nan = value.is_nan() if isinstance(value, Decimal) else math.isnan(value) if isinstance(value, float) else False
    if nan:
        raise DiscoveryError("tolerance must not be NaN")
    return encode_literal(node, aliases)


def parse_isclose(node, aliases):
    if len(node.args) != 2 or any(keyword.arg not in ("abs_tol", "rel_tol") for keyword in node.keywords):
        raise DiscoveryError("isclose requires two values and abs_tol/rel_tol keywords")
    policy = {"abs": {"t": "int", "v": "0"}, "rel": {"t": "float", "v": "1e-9"}, "strict": False, "kind": "isclose"}
    for keyword in node.keywords:
        policy["abs" if keyword.arg == "abs_tol" else "rel"] = tolerance_value(keyword.value, aliases)
    return {**call_and_expected(*node.args, aliases), "op": "close", "tolerance": policy}


def parse_legacy_assert(node, aliases=None):
    if node.msg is not None:
        raise DiscoveryError("assertion messages are outside the test grammar")
    expression = node.test
    if isinstance(expression, ast.Call):
        if expression_name(expression.func, aliases) == "math.isclose":
            return parse_isclose(expression, aliases)
        return {**parse_call(expression, aliases), "op": "truthy"}
    if isinstance(expression, ast.UnaryOp) and isinstance(expression.op, ast.Not):
        operand = expression.operand
        if isinstance(operand, ast.Call) and expression_name(operand.func, aliases) == "math.isclose":
            return {**parse_isclose(operand, aliases), "op": "not_close"}
        return {**parse_call(operand, aliases), "op": "falsey"}
    if isinstance(expression, ast.Compare) and len(expression.ops) == 1:
        operation = expression.ops[0]
        if isinstance(operation, (ast.Eq, ast.NotEq)):
            return {**parse_call(expression.left, aliases), "op": "eq" if isinstance(operation, ast.Eq) else "ne",
                    "expected": encode_literal(expression.comparators[0], aliases)}
        left = expression.left
        if (isinstance(operation, (ast.Lt, ast.LtE)) and isinstance(left, ast.Call)
                and callable_name(left.func) == "abs" and len(left.args) == 1 and not left.keywords
                and isinstance(left.args[0], ast.BinOp) and isinstance(left.args[0].op, ast.Sub)):
            pair = left.args[0]
            return {**call_and_expected(pair.left, pair.right, aliases), "op": "close",
                    "tolerance": {"abs": tolerance_value(expression.comparators[0], aliases),
                                  "rel": {"t": "int", "v": "0"}, "strict": isinstance(operation, ast.Lt), "kind": "absolute"}}
    raise DiscoveryError("unsupported assertion form")


def parse_assert(node, aliases=None, entrypoint=None, bindings=None, capture=None):
    if node.msg is not None:
        raise DiscoveryError("assertion messages are outside the test grammar")
    original = ast.parse(ast.unparse(node), mode="exec").body[0]
    traced, target = trace_expression(node.test, aliases, entrypoint, bindings, capture)
    try:
        legacy = parse_legacy_assert(original, aliases)
        if legacy["call_name"] == traced["call_name"]:
            return legacy
    except (DiscoveryError, ValueErrorInSpec):
        pass
    if original.test is not None and isinstance(original.test, ast.Call) and callable_name_safe(original.test.func) == traced["call_name"]:
        return {"call_name": traced["call_name"], "args": traced["args"], "op": "truthy"}
    if (isinstance(original.test, ast.UnaryOp) and isinstance(original.test.op, ast.Not)
            and isinstance(original.test.operand, ast.Call)
            and callable_name_safe(original.test.operand.func) == traced["call_name"]):
        return {"call_name": traced["call_name"], "args": traced["args"], "op": "falsey"}
    return {**traced, "op": "expression"}


def callable_name_safe(node):
    try:
        return callable_name(node)
    except DiscoveryError:
        return None


def exception_string(node, name):
    return (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "str"
            and len(node.args) == 1 and not node.keywords and isinstance(node.args[0], ast.Name)
            and node.args[0].id == name)


def regex_flags(node, aliases):
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        return regex_flags(node.left, aliases) | regex_flags(node.right, aliases)
    if isinstance(node, ast.Constant) and isinstance(node.value, int):
        return node.value
    name = expression_name(node, aliases)
    flag = name.removeprefix("re.")
    allowed = {"I", "IGNORECASE", "M", "MULTILINE", "S", "DOTALL", "X", "VERBOSE", "A", "ASCII", "U", "UNICODE"}
    if name.startswith("re.") and flag in allowed:
        return int(getattr(re, flag))
    raise DiscoveryError("unsupported regex flag")


def parse_message(node, exception_name, aliases):
    if not isinstance(node, ast.Assert) or node.msg is not None:
        raise DiscoveryError("exception handlers require message assertions or pass")
    expression = node.test
    if isinstance(expression, ast.Compare) and len(expression.ops) == 1:
        left, right, operation = expression.left, expression.comparators[0], expression.ops[0]
        if isinstance(operation, ast.In) and exception_string(right, exception_name):
            value = literal_value(left, aliases)
            if isinstance(value, str):
                return {"op": "contains", "value": value}
        if isinstance(operation, (ast.Eq, ast.NotEq)) and exception_string(left, exception_name):
            value = literal_value(right, aliases)
            if isinstance(value, str):
                return {"op": "eq" if isinstance(operation, ast.Eq) else "ne", "value": value}
    if isinstance(expression, ast.Call) and expression_name(expression.func, aliases) == "re.search":
        if len(expression.args) not in (2, 3) or not exception_string(expression.args[1], exception_name):
            raise DiscoveryError("regex messages must search str(the caught exception)")
        pattern = literal_value(expression.args[0], aliases)
        flags = regex_flags(expression.args[2], aliases) if len(expression.args) == 3 else 0
        for keyword in expression.keywords:
            if keyword.arg != "flags":
                raise DiscoveryError("unsupported regex keyword")
            flags = regex_flags(keyword.value, aliases)
        if not isinstance(pattern, str):
            raise DiscoveryError("regex pattern must be a string")
        re.compile(pattern, flags)
        return {"op": "regex", "value": pattern, "flags": flags}
    raise DiscoveryError("unsupported exception message assertion")


def parse_raise(node, aliases=None, entrypoint=None, bindings=None, capture=None):
    valid = (len(node.body) == 2 and isinstance(node.body[0], ast.Expr)
             and isinstance(node.body[1], ast.Assert) and isinstance(node.body[1].test, ast.Constant)
             and node.body[1].test.value is False and node.body[1].msg is None
             and len(node.handlers) == 1 and not node.orelse and not node.finalbody)
    if not valid:
        raise DiscoveryError("unsupported raise expectation block")
    handler = node.handlers[0]
    if handler.type is None:
        raise DiscoveryError("raise expectations require an exception type")
    type_nodes = handler.type.elts if isinstance(handler.type, ast.Tuple) else [handler.type]
    types = [callable_name(item).rsplit(".", 1)[-1] for item in type_nodes]
    messages = []
    if not (len(handler.body) == 1 and isinstance(handler.body[0], ast.Pass)):
        if handler.name is None:
            raise DiscoveryError("message assertions require a caught exception name")
        messages = [parse_message(statement, handler.name, aliases) for statement in handler.body]
    expression = node.body[0].value
    direct = isinstance(expression, ast.Call) and callable_name_safe(expression.func)
    traced, target = trace_expression(expression, aliases, entrypoint, bindings, capture)
    case = {**traced, "op": "raises", "exception": {"types": types, "messages": messages}}
    if direct != traced["call_name"]:
        case["raise_expression"] = True
    return case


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


def collect_imports(statements, inherited):
    aliases = dict(inherited)
    allowed = {"math", "collections", "decimal", "re"}
    for node in statements:
        if isinstance(node, ast.Import):
            for entry in node.names:
                if entry.name not in allowed:
                    raise DiscoveryError("only released value/comparison imports are allowed")
                aliases[entry.asname or entry.name] = entry.name
        elif isinstance(node, ast.ImportFrom):
            if node.module not in allowed or node.level:
                raise DiscoveryError("unsupported test import")
            for entry in node.names:
                if entry.name == "*":
                    raise DiscoveryError("wildcard imports are not supported")
                aliases[entry.asname or entry.name] = node.module + "." + entry.name
    return aliases


class DiscoveredCases(list):
    """Cases plus validated source plans when stateful expansion is needed."""
    sources = None
    entrypoint = None


def load_sources(tests_dir):
    import fnmatch
    root = Path(tests_dir)
    if not root.is_dir():
        raise DiscoveryError("tests directory does not exist")
    sources = []
    for path in sorted(root.rglob("*"), key=lambda value: value.relative_to(root).as_posix()):
        if not path.is_file():
            continue
        relative = path.relative_to(root).as_posix()
        if relative in {"tester.py", "tester.js", "tester.ts"}:
            continue
        if path.suffix != ".py":
            if any(fnmatch.fnmatchcase(path.name, pattern) for pattern in
                   ("test*.*", "*_test.*", "tests.*", "*_tests.*")):
                raise DiscoveryError("non-Python test-like file: " + relative)
            continue
        source = path.read_text(encoding="utf-8")
        sources.append({"path": relative, "tree": ast.parse(source, filename=relative),
                        "comments": standalone_comments(source)})
    return sources


def source_callbacks(source, entrypoint, capture=None):
    def parse_case(node, aliases, bindings):
        try:
            if isinstance(node, ast.Assert):
                case = parse_assert(node, aliases, entrypoint, bindings, capture)
            elif isinstance(node, ast.Try):
                case = parse_raise(node, aliases, entrypoint, bindings, capture)
            else:
                case = {"op": "loop", "loop_passed": False}
            case["streams"] = stream_expectations(node.lineno, source["comments"])
            return case
        except (DiscoveryError, ValueErrorInSpec) as error:
            raise ParameterizationError(str(error)) from error

    def collect_scope(statements, aliases):
        try:
            return collect_imports(statements, aliases)
        except DiscoveryError as error:
            raise ParameterizationError(str(error)) from error
    return parse_case, collect_scope


def assign_ids(found, relative):
    origins = {}
    for case in found:
        node = case["_node"]
        origins.setdefault(node.lineno, set()).add(node.col_offset)
    for case in found:
        node = case.pop("_node")
        columns = sorted(origins[node.lineno])
        case["id"] = relative + ":" + str(node.lineno)
        if len(columns) > 1:
            case["id"] += "#" + str(columns.index(node.col_offset))
        case["id"] += "".join(":" + str(index) for index in case.pop("_indices"))
    for case in found:
        if "_members" in case:
            case["members"] = [member["id"] for member in case.pop("_members")]
    return found


def discover(tests_dir, entrypoint=None):
    try:
        from .mutation import MutationExpander, groups_in, infer_mutation_entrypoint, root_call, structural_statements
        sources = load_sources(tests_dir)
        inferred = infer_mutation_entrypoint(sources, entrypoint)
        mutable = inferred and any(root_call(node, inferred) is not None
                                   for source in sources for node in structural_statements(source["tree"].body))
        found = DiscoveredCases()
        if mutable:
            for source in sources:
                source["groups"] = groups_in(source["tree"], inferred)
                for node in structural_statements(source["tree"].body):
                    if isinstance(node, (ast.Assert, ast.Try, ast.For, ast.While)) or id(node) in source["groups"]:
                        stream_expectations(node.lineno, source["comments"])
            found.sources, found.entrypoint = sources, inferred
        for source in sources:
            parse_case, collect_scope = source_callbacks(source, inferred if mutable else entrypoint)
            if mutable:
                expander = MutationExpander(parse_case, collect_scope, inferred, source["groups"])
                try:
                    expander.block(source["tree"].body, {}, {})
                except (TypeError, ValueError, ArithmeticError, KeyError, IndexError, AttributeError):
                    # The return of an unexecuted call may be required by a later fixture.
                    pass
                cases = expander.cases
            else:
                cases = expand(source["tree"], parse_case, collect_scope, entrypoint)
            found.extend(assign_ids(cases, source["path"]))
        if not found:
            raise DiscoveryError("no tests discovered recursively")
        if entrypoint is not None:
            validate_binding(found, entrypoint)
        return found
    except DiscoveryError:
        raise
    except (OSError, UnicodeError, SyntaxError, tokenize.TokenError,
            ValueError, TypeError, OverflowError, ArithmeticError, RecursionError, re.error) as exc:
        raise DiscoveryError(str(exc)) from exc


def validate_entrypoint(entrypoint):
    if not isinstance(entrypoint, str) or not entrypoint or not all(part.isidentifier() for part in entrypoint.split(".")):
        raise DiscoveryError("entrypoint must be a function or dotted method name")


def validate_binding(cases, entrypoint):
    validate_entrypoint(entrypoint)
    names = {entrypoint, entrypoint.rsplit(".", 1)[-1], "ENTRYPOINT"}
    if any(case["op"] != "loop" and case["call_name"] not in names for case in cases):
        raise DiscoveryError("test call does not match the selected entrypoint")
