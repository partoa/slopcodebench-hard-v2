"""Primitive expression grammar and an exactly-once entrypoint trace boundary."""
import ast
import builtins
import copy
from collections import Counter, defaultdict, deque
from decimal import Decimal
import math
import operator
from types import SimpleNamespace

from .values import DEFAULT_NAMES, ValueErrorInSpec, decode_value, encode_value, expression_name

RESULT = "_babel_result"
BUILTINS = {name: getattr(builtins, name) for name in (
    "abs", "all", "any", "bin", "bool", "chr", "dict", "divmod", "enumerate", "filter",
    "float", "format", "frozenset", "hex", "int", "len", "list", "map", "max", "min",
    "oct", "ord", "pow", "range", "reversed", "round", "set", "slice", "sorted", "str",
    "sum", "tuple", "zip", "iter", "next")}
MODULES = {"math": {name: getattr(math, name) for name in dir(math) if not name.startswith("_")},
           "collections": {"Counter": Counter, "deque": deque, "defaultdict": defaultdict},
           "decimal": {"Decimal": Decimal}}
METHODS = {name for kind in (str, int, float, list, tuple, dict, set, frozenset,
                            Counter, deque, defaultdict, Decimal)
           for name in dir(kind) if not name.startswith("_") and callable(getattr(kind, name))}
PROPERTIES = {"real", "imag", "numerator", "denominator", "maxlen", "default_factory"}
ALLOWED_NODES = (ast.Expression, ast.Constant, ast.Name, ast.Load, ast.Store, ast.List, ast.Tuple,
                 ast.Set, ast.Dict, ast.UnaryOp, ast.UAdd, ast.USub, ast.Not, ast.Invert,
                 ast.BinOp, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow,
                 ast.LShift, ast.RShift, ast.BitAnd, ast.BitOr, ast.BitXor,
                 ast.BoolOp, ast.And, ast.Or, ast.Compare, ast.Eq, ast.NotEq, ast.Lt, ast.LtE,
                 ast.Gt, ast.GtE, ast.In, ast.NotIn, ast.Is, ast.IsNot, ast.IfExp, ast.Call,
                 ast.keyword, ast.Attribute, ast.Subscript, ast.Slice, ast.Starred,
                 ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp, ast.comprehension,
                 ast.JoinedStr, ast.FormattedValue)
NATIVE_COMPARE = {"Eq": operator.eq, "NotEq": operator.ne, "Lt": operator.lt,
                  "LtE": operator.le, "Gt": operator.gt, "GtE": operator.ge,
                  "In": lambda a, b: a in b, "NotIn": lambda a, b: a not in b,
                  "Is": operator.is_, "IsNot": operator.is_not}


def environment(aliases=None, bindings=None):
    names = {**BUILTINS, **{name: SimpleNamespace(**values) for name, values in MODULES.items()}}
    for name, canonical in {**DEFAULT_NAMES, **(aliases or {})}.items():
        parts = canonical.split(".")
        if len(parts) == 1 and canonical in MODULES:
            names[name] = names[canonical]
        elif len(parts) == 2 and parts[1] in MODULES.get(parts[0], {}):
            names[name] = MODULES[parts[0]][parts[1]]
    return {"__builtins__": {}, **names, **(bindings or {})}


def name_of(node, aliases):
    try:
        return expression_name(node, aliases)
    except ValueErrorInSpec:
        return None


def dotted_name(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        parent = dotted_name(node.value)
        return parent + "." + node.attr if parent else None
    return None


def is_helper(node, aliases, names, bound):
    canonical = name_of(node, aliases)
    if canonical in BUILTINS or any(canonical == module + "." + name
                                   for module, entries in MODULES.items() for name in entries):
        return True
    if not isinstance(node, ast.Attribute) or node.attr not in METHODS:
        return False
    base = node.value
    while isinstance(base, ast.Attribute):
        base = base.value
    return not isinstance(base, ast.Name) or base.id in names or base.id in bound


class PrimitiveGrammar(ast.NodeVisitor):
    def __init__(self, target, aliases, selected, bindings=None, allow_unbound=False):
        self.target = target
        self.selected = selected
        self.aliases = aliases
        self.names = environment(aliases, bindings)
        self.allow_unbound = allow_unbound
        self.bound = set()

    def generic_visit(self, node):
        if not isinstance(node, ALLOWED_NODES):
            raise ValueErrorInSpec("unsupported primitive expression: " + type(node).__name__)
        super().generic_visit(node)

    def visit_Constant(self, node):
        if node.value is not None and not isinstance(node.value, (bool, int, float, str)):
            raise ValueErrorInSpec("unsupported primitive constant")

    def visit_Name(self, node):
        if node.id in self.selected:
            raise ValueErrorInSpec("entrypoint references are only allowed as the sole direct call")
        if node.id in {RESULT, "_capture_call", "_compare", "__builtins__"} or not self.allow_unbound and node.id not in self.names and node.id not in self.bound:
            raise ValueErrorInSpec("unknown primitive name: " + node.id)

    def visit_Attribute(self, node):
        if dotted_name(node) in self.selected:
            raise ValueErrorInSpec("entrypoint references are only allowed as the sole direct call")
        if node.attr.startswith("_"):
            raise ValueErrorInSpec("private attributes are not primitive operations")
        canonical = name_of(node, self.aliases)
        module_member = any(canonical == module + "." + name
                            for module, entries in MODULES.items() for name in entries)
        if not module_member and node.attr not in METHODS | PROPERTIES:
            raise ValueErrorInSpec("unsupported primitive attribute: " + node.attr)
        self.visit(node.value)

    def visit_Call(self, node):
        if node is self.target:
            if node.keywords:
                raise ValueErrorInSpec("entrypoint requires positional value arguments")
        else:
            if not is_helper(node.func, self.aliases, self.names, self.bound):
                raise ValueErrorInSpec("tests must not depend on other calls")
            self.visit(node.func)
        for argument in node.args:
            self.visit(argument)
        for keyword in node.keywords:
            self.visit(keyword.value)

    def visit_comprehension_expression(self, node):
        original = set(self.bound)
        for index, generator in enumerate(node.generators):
            if generator.is_async:
                raise ValueErrorInSpec("async comprehensions are unsupported")
            if index and contains(generator.iter, self.target):
                raise ValueErrorInSpec("entrypoint occurs in a repeated iterator")
            self.visit(generator.iter)
            targets = list(ast.walk(generator.target))
            if any(not isinstance(item, (ast.Name, ast.Tuple, ast.List, ast.Store)) for item in targets):
                raise ValueErrorInSpec("unsupported comprehension binding")
            self.bound.update(item.id for item in targets if isinstance(item, ast.Name))
            for condition in generator.ifs:
                if contains(condition, self.target):
                    raise ValueErrorInSpec("entrypoint occurs in a repeated condition")
                self.visit(condition)
        body = [node.key, node.value] if isinstance(node, ast.DictComp) else [node.elt]
        for value in body:
            if contains(value, self.target):
                raise ValueErrorInSpec("entrypoint occurs in a repeated expression")
            self.visit(value)
        self.bound = original

    visit_ListComp = visit_comprehension_expression
    visit_SetComp = visit_comprehension_expression
    visit_DictComp = visit_comprehension_expression
    visit_GeneratorExp = visit_comprehension_expression


def contains(tree, target):
    return target is not None and any(node is target for node in ast.walk(tree))


class ReplaceCall(ast.NodeTransformer):
    def __init__(self, target, replacement):
        self.target = target
        self.replacement = replacement

    def visit_Call(self, node):
        return copy.deepcopy(self.replacement) if node is self.target else self.generic_visit(node)


def evaluate_ast(node, names):
    return eval(compile(ast.fix_missing_locations(ast.Expression(node)), "<primitive-test>", "eval"), names)


class TraceReached(BaseException):
    def __init__(self, arguments):
        self.arguments = arguments


def capture_call(*arguments):
    raise TraceReached(arguments)


class PrefixRecorder(ast.NodeTransformer):
    """Instrument native evaluation without changing its expression/control order."""
    def __init__(self, target_id, record_name):
        self.target_id = target_id
        self.record_name = record_name

    def visit(self, node):
        if not isinstance(node, ast.expr):
            return super().visit(node)
        token = node._trace_id
        if token == self.target_id:
            return ast.copy_location(ast.Call(func=ast.Name(id="_capture_call", ctx=ast.Load()),
                                               args=[self.visit(arg) for arg in node.args], keywords=[]), node)
        if isinstance(node, ast.JoinedStr):
            # JoinedStr only accepts constant/formatted parts, not arbitrary call wrappers.
            for part in node.values:
                if isinstance(part, ast.FormattedValue):
                    part.value = self.visit(part.value)
                    if part.format_spec is not None:
                        part.format_spec = self.visit(part.format_spec)
            rewritten = node
        else:
            rewritten = super().visit(node)
        if isinstance(node, (ast.Starred, ast.Slice, ast.FormattedValue)) or isinstance(getattr(node, "ctx", None), ast.Store):
            return rewritten
        return ast.copy_location(ast.Call(func=ast.Name(id=self.record_name, ctx=ast.Load()),
                                          args=[ast.Constant(token), rewritten], keywords=[]), node)


class ResidualExpression(ast.NodeTransformer):
    def __init__(self, target_id, completed, names):
        self.target_id = target_id
        self.completed = completed
        self.names = names
        self.bindings = {}

    def visit(self, node):
        if not isinstance(node, ast.expr):
            return super().visit(node)
        token = node._trace_id
        if token == self.target_id:
            return ast.copy_location(ast.Name(id=RESULT, ctx=ast.Load()), node)
        if token in self.completed:
            value = self.completed[token]
            try:
                encode_value(value)
            except (ValueError, TypeError, RecursionError):
                pass
            else:
                name = "__babel_prefix_" + str(token)
                while name in self.names or name in self.bindings:
                    name += "_"
                self.bindings[name] = value
                return ast.copy_location(ast.Name(id=name, ctx=ast.Load()), node)
        return super().visit(node)


def evaluate_primitive(expression, aliases=None, bindings=None, entrypoint=None):
    selected = {entrypoint, entrypoint.rsplit(".", 1)[-1], "ENTRYPOINT"} if entrypoint else {"ENTRYPOINT"}
    PrimitiveGrammar(None, aliases, selected, bindings, allow_unbound=True).visit(expression)
    return evaluate_ast(copy.deepcopy(expression), environment(aliases, bindings))


def trace_expression(expression, aliases=None, entrypoint=None, bindings=None, capture=None):
    """Validate all syntax, then stop native primitive evaluation at the sole call."""
    names = environment(aliases, bindings)
    bound = {item.id for comp in ast.walk(expression) if isinstance(comp, ast.comprehension)
             for item in ast.walk(comp.target) if isinstance(item, ast.Name)}
    selected = {entrypoint, entrypoint.rsplit(".", 1)[-1], "ENTRYPOINT"} if entrypoint else None
    calls = []
    for node in ast.walk(expression):
        if not isinstance(node, ast.Call):
            continue
        name = dotted_name(node.func)
        if selected is not None and name in selected:
            calls.append(node)
        elif not is_helper(node.func, aliases, names, bound):
            if selected is not None:
                raise ValueErrorInSpec("test call does not match the selected entrypoint")
            calls.append(node)
    if selected is None and not calls:
        # With no usable artifact, infer only enough binding to retain error-path IDs.
        # Execution still requires valid metadata and never invokes these inferred cases.
        for candidate in ast.walk(expression):
            if isinstance(candidate, ast.Call) and dotted_name(candidate.func):
                try:
                    return trace_expression(expression, aliases, dotted_name(candidate.func), bindings, capture)
                except ValueErrorInSpec:
                    pass
    if len(calls) != 1:
        raise ValueErrorInSpec("each test requires exactly one entrypoint call")
    target = calls[0]
    target_name = dotted_name(target.func)
    protected = selected or {target_name, target_name.rsplit(".", 1)[-1], "ENTRYPOINT"}
    PrimitiveGrammar(target, aliases, protected, bindings).visit(expression)
    memo = {}
    copied = copy.deepcopy(expression, memo)
    for index, node in enumerate(ast.walk(copied)):
        if isinstance(node, ast.expr):
            node._trace_id = index
    target_id = memo[id(target)]._trace_id
    residual_tree = copy.deepcopy(copied)
    completed = {}

    def record(token, value):
        completed[token] = value
        return value

    record_name = "_record_prefix"
    while record_name in names:
        record_name += "_"
    trace = PrefixRecorder(target_id, record_name).visit(copied)
    try:
        evaluate_ast(trace, {**names, "_capture_call": capture_call, record_name: record})
    except TraceReached as reached:
        raw_arguments = list(reached.arguments)
        argument_memo = {}
        arguments = [encode_value(argument, argument_memo) for argument in reached.arguments]
    except Exception as exc:
        raise ValueErrorInSpec("primitive prefix failed before entrypoint: " + str(exc)) from exc
    else:
        raise ValueErrorInSpec("primitive control flow skips the entrypoint")
    residual = ResidualExpression(target_id, completed, names)
    substituted = residual.visit(residual_tree)
    referenced = {node.id for node in ast.walk(substituted) if isinstance(node, ast.Name)}
    captured_bindings = {name: value for name, value in (bindings or {}).items() if name in referenced}
    captured_bindings.update(residual.bindings)
    ranges = {name: [value.start, value.stop, value.step] for name, value in captured_bindings.items() if isinstance(value, range)}
    captured_bindings = {name: value for name, value in captured_bindings.items() if name not in ranges}
    if capture is not None:
        capture(raw_arguments, captured_bindings)
    return {"call_name": dotted_name(target.func), "args": arguments,
            "expression": ast.unparse(substituted), "aliases": aliases or {},
            "bindings": encode_value(captured_bindings), "ranges": ranges}, target


class ComparisonPolicy(ast.NodeTransformer):
    def __init__(self, dependent=None):
        self.dependent = {RESULT} if dependent is None else set(dependent)

    def depends(self, node):
        return any(isinstance(item, ast.Name) and item.id in self.dependent for item in ast.walk(node))

    def visit_Compare(self, node):
        operands = [node.left, *node.comparators]
        flags = [self.depends(value) for value in operands]
        if not any(flags):
            return self.generic_visit(node)
        functions = [ast.Lambda(args=ast.arguments(posonlyargs=[], args=[], kwonlyargs=[],
                                                  kw_defaults=[], defaults=[]), body=self.visit(value))
                     for value in operands]
        return ast.Call(func=ast.Name(id="_compare", ctx=ast.Load()),
                        args=[ast.Constant(value=tuple(type(op).__name__ for op in node.ops)),
                              ast.List(elts=functions, ctx=ast.Load()), ast.Constant(value=tuple(flags))], keywords=[])

    def visit_comprehension_expression(self, node):
        previous = set(self.dependent)
        for generator in node.generators:
            depends = self.depends(generator.iter)
            generator.iter = self.visit(generator.iter)
            if depends:
                self.dependent.update(item.id for item in ast.walk(generator.target) if isinstance(item, ast.Name))
            generator.ifs = [self.visit(condition) for condition in generator.ifs]
        if isinstance(node, ast.DictComp):
            node.key, node.value = self.visit(node.key), self.visit(node.value)
        else:
            node.elt = self.visit(node.elt)
        self.dependent = previous
        return node

    visit_ListComp = visit_comprehension_expression
    visit_SetComp = visit_comprehension_expression
    visit_DictComp = visit_comprehension_expression
    visit_GeneratorExp = visit_comprehension_expression


def evaluate_expression(case, actual, equal, live_bindings=None, dependent=None):
    def compare(operations, operands, dependent):
        left = operands[0]()
        for index, operation in enumerate(operations):
            right = operands[index + 1]()
            if operation in ("Eq", "NotEq") and (dependent[index] or dependent[index + 1]):
                same = equal(left, right) if dependent[index] else equal(right, left)
                accepted = same if operation == "Eq" else not same
            else:
                accepted = NATIVE_COMPARE[operation](left, right)
            if not accepted:
                return False
            left = right
        return True

    tree = ComparisonPolicy(dependent).visit(ast.parse(case["expression"], mode="eval").body)
    bindings = live_bindings if live_bindings is not None else decode_value(case["bindings"]) if "bindings" in case else {}
    bindings.update({name: range(*arguments) for name, arguments in case.get("ranges", {}).items()})
    return evaluate_ast(tree, {**environment(case.get("aliases"), bindings), RESULT: actual, "_compare": compare})
