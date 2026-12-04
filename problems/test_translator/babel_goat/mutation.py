"""Static mutation-group relations and fixture expansion for mutable programs."""
import ast
import copy

from .expressions import (BUILTINS, MODULES, PrimitiveGrammar, dotted_name,
                          environment, is_helper)
from .parameterization import Expander, ParameterizationError
from .values import ValueErrorInSpec


def selected_names(entrypoint):
    return {entrypoint, entrypoint.rsplit('.', 1)[-1], 'ENTRYPOINT'} if entrypoint else {'ENTRYPOINT'}


class FreeNames(ast.NodeVisitor):
    """Track lexical loads; comprehension targets do not establish fixture links."""
    def __init__(self):
        self.names = set()
        self.bound = set()

    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Load) and node.id not in self.bound:
            self.names.add(node.id)

    def comprehension(self, node):
        original = set(self.bound)
        for generator in node.generators:
            self.visit(generator.iter)
            self.bound.update(item.id for item in ast.walk(generator.target) if isinstance(item, ast.Name))
            for condition in generator.ifs:
                self.visit(condition)
        for expression in ([node.key, node.value] if isinstance(node, ast.DictComp) else [node.elt]):
            self.visit(expression)
        self.bound = original

    visit_ListComp = visit_SetComp = visit_DictComp = visit_GeneratorExp = comprehension


def free_names(expression):
    visitor = FreeNames()
    visitor.visit(expression)
    return visitor.names


def assigned_names(node):
    targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
    return {item.id for target in targets for item in ast.walk(target) if isinstance(item, ast.Name)}


def root_call(node, entrypoint, aliases=None):
    if not isinstance(node, (ast.Expr, ast.Assign, ast.AnnAssign)) or not isinstance(node.value, ast.Call):
        return None
    name = dotted_name(node.value.func)
    if name in selected_names(entrypoint):
        return node.value
    if entrypoint is None and name and not is_helper(node.value.func, aliases, environment(aliases), set()):
        return node.value
    return None


def selected_calls(expression, entrypoint):
    return [item for item in ast.walk(expression) if isinstance(item, ast.Call)
            and dotted_name(item.func) in selected_names(entrypoint)]


def validate_expression(expression, aliases, entrypoint, require_call=False):
    calls = selected_calls(expression, entrypoint)
    if len(calls) != (1 if require_call else 0):
        raise ParameterizationError('each assertion requires its single entrypoint invocation')
    bindings = {name: None for name in free_names(expression)}
    target = calls[0] if calls else None
    PrimitiveGrammar(target, aliases, selected_names(entrypoint), bindings, allow_unbound=True).visit(expression)
    return target


def groups_in(tree, entrypoint):
    """Validate every structural branch, including groups in unentered loops."""
    from .discovery import collect_imports, parse_message, callable_name
    groups = {}
    fixture_names = {item.id for item in ast.walk(tree) if isinstance(item, ast.Name) and isinstance(item.ctx, ast.Store)}

    def block(statements, inherited):
        aliases = collect_imports(statements, inherited)
        index = 0
        while index < len(statements):
            node = statements[index]
            call = root_call(node, entrypoint, aliases)
            if call is not None:
                validate_expression(call, aliases, entrypoint, True)
                eligible = set().union(*(free_names(arg) for arg in call.args)) if call.args else set()
                eligible -= (set(BUILTINS) | set(MODULES) | set(aliases)) - fixture_names
                eligible |= assigned_names(node)
                following = []
                offset = index + 1
                while offset < len(statements) and isinstance(statements[offset], ast.Assert):
                    assertion = statements[offset]
                    if selected_calls(assertion.test, entrypoint):
                        break
                    if assertion.msg is not None:
                        raise ParameterizationError('assertion messages are outside the test grammar')
                    validate_expression(assertion.test, aliases, entrypoint)
                    if not free_names(assertion.test) & eligible:
                        raise ParameterizationError('mutation assertion must reference a passed or directly assigned variable')
                    following.append(assertion)
                    offset += 1
                if not following:
                    raise ParameterizationError('mutation call must be immediately followed by a no-call assertion')
                groups[id(node)] = (following, eligible)
                index = offset
                continue
            if isinstance(node, (ast.Import, ast.ImportFrom, ast.Pass)):
                pass
            elif isinstance(node, ast.FunctionDef):
                if node.decorator_list:
                    raise ParameterizationError('decorators are outside the test grammar')
                block(node.body, dict(aliases))
            elif isinstance(node, (ast.For, ast.While, ast.If)):
                validate_expression(node.iter if isinstance(node, ast.For) else node.test, aliases, entrypoint)
                block(node.body, aliases)
                block(node.orelse, aliases)
            elif isinstance(node, ast.Assert):
                if node.msg is not None:
                    raise ParameterizationError('assertion messages are outside the test grammar')
                validate_expression(node.test, aliases, entrypoint, True)
            elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
                if node.value is not None:
                    validate_expression(node.value, aliases, entrypoint)
            elif isinstance(node, ast.Expr):
                validate_expression(node.value, aliases, entrypoint)
            elif isinstance(node, ast.Try):
                valid = (len(node.body) == 2 and isinstance(node.body[0], ast.Expr)
                         and isinstance(node.body[1], ast.Assert) and isinstance(node.body[1].test, ast.Constant)
                         and node.body[1].test.value is False and node.body[1].msg is None
                         and len(node.handlers) == 1 and not node.orelse and not node.finalbody)
                if not valid or node.handlers[0].type is None:
                    raise ParameterizationError('unsupported raise expectation block')
                validate_expression(node.body[0].value, aliases, entrypoint, True)
                handler = node.handlers[0]
                for item in handler.type.elts if isinstance(handler.type, ast.Tuple) else [handler.type]:
                    callable_name(item)
                if not (len(handler.body) == 1 and isinstance(handler.body[0], ast.Pass)):
                    if handler.name is None:
                        raise ParameterizationError('message assertions require a caught exception name')
                    for statement in handler.body:
                        parse_message(statement, handler.name, aliases)
            elif not isinstance(node, (ast.Break, ast.Continue)):
                raise ParameterizationError('unsupported statement on line ' + str(node.lineno))
            index += 1
    block(tree.body, {})
    return groups


def structural_statements(statements):
    for node in statements:
        yield node
        if isinstance(node, (ast.FunctionDef, ast.For, ast.While, ast.If)):
            yield from structural_statements(node.body)
            if hasattr(node, 'orelse'):
                yield from structural_statements(node.orelse)


def infer_mutation_entrypoint(sources, entrypoint):
    if entrypoint:
        return entrypoint
    for source in sources:
        for node in structural_statements(source['tree'].body):
            call = root_call(node, None)
            if call is not None:
                return dotted_name(call.func)
    return None


class MutationExpander(Expander):
    def __init__(self, parse_case, collect_imports, entrypoint, groups):
        super().__init__(parse_case, collect_imports, entrypoint)
        self.groups = groups

    def mutation(self, node, assertions, eligible, aliases, bindings, indices):
        # Forecast only. Real execution replaces this method with actual state transfer.
        for assertion in assertions:
            self.cases.append({'op': 'mutation', 'call_name': dotted_name(node.value.func),
                               'streams': {}, '_node': assertion, '_indices': indices})
        for target in node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []:
            try:
                self.bind(target, None, aliases, bindings)
            except (TypeError, ValueError):
                for name in assigned_names(node):
                    bindings[name] = None

    def emit(self, node, aliases, bindings, indices):
        try:
            return super().emit(node, aliases, bindings, indices)
        except (ParameterizationError, ValueErrorInSpec):
            if isinstance(node, (ast.Assert, ast.Try)):
                case = {'op': 'pending', 'call_name': self.entrypoint, 'streams': {}, '_node': node, '_indices': indices}
                self.cases.append(case)
                return case
            raise

    def loop(self, node, aliases, bindings, indices):
        if isinstance(node, ast.While) and any(id(item) in self.groups for item in ast.walk(node)):
            # A solution-dependent while has no knowable pre-execution length.
            case = self.emit(node, aliases, bindings, indices)
            case['_members'] = []
            case['forecast_unknown'] = True
            return
        return super().loop(node, aliases, bindings, indices)
