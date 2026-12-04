"""Expand primitive fixture state and parameterization loops into ordered cases."""
import ast
import copy
import operator

from .expressions import evaluate_primitive
from .values import ValueErrorInSpec

MAX_LOOP_STEPS = 10000
INPLACE = {ast.Add: operator.iadd, ast.Sub: operator.isub, ast.Mult: operator.imul,
           ast.Div: operator.itruediv, ast.FloorDiv: operator.ifloordiv, ast.Mod: operator.imod,
           ast.Pow: operator.ipow, ast.BitAnd: operator.iand, ast.BitOr: operator.ior,
           ast.BitXor: operator.ixor, ast.LShift: operator.ilshift, ast.RShift: operator.irshift}


class ParameterizationError(ValueError):
    pass


class BreakLoop(Exception):
    pass


class ContinueLoop(Exception):
    pass


class Expander:
    def __init__(self, parse_case, collect_imports, entrypoint):
        self.parse_case = parse_case
        self.collect_imports = collect_imports
        self.entrypoint = entrypoint
        self.cases = []
        self.steps = 0
        self.groups = {}

    def value(self, expression, aliases, bindings):
        return evaluate_primitive(expression, aliases, bindings, self.entrypoint)

    def bind(self, target, value, aliases, bindings):
        if isinstance(target, ast.Name):
            protected = {self.entrypoint, self.entrypoint.rsplit('.', 1)[-1], 'ENTRYPOINT'} if self.entrypoint else {'ENTRYPOINT'}
            if target.id in protected or target.id in {'_babel_result', '_capture_call', '_compare', '__builtins__'}:
                raise ParameterizationError('fixture binding cannot replace the entrypoint or internal names')
            bindings[target.id] = value
            return
        if isinstance(target, (ast.Tuple, ast.List)):
            values = list(value)
            stars = [index for index, item in enumerate(target.elts) if isinstance(item, ast.Starred)]
            if len(stars) > 1 or not stars and len(values) != len(target.elts):
                raise ValueError('unpacking target does not match fixture value')
            if stars:
                index = stars[0]
                tail = len(target.elts) - index - 1
                if len(values) < len(target.elts) - 1:
                    raise ValueError('not enough values to unpack')
                values = values[:index] + [values[index:len(values)-tail if tail else None]] + (values[-tail:] if tail else [])
            for child, item in zip(target.elts, values):
                self.bind(child.value if isinstance(child, ast.Starred) else child, item, aliases, bindings)
            return
        if isinstance(target, ast.Subscript):
            container = self.value(target.value, aliases, bindings)
            key = self.value(target.slice, aliases, bindings) if not isinstance(target.slice, ast.Slice) else slice(
                *(self.value(part, aliases, bindings) if part is not None else None
                  for part in [target.slice.lower, target.slice.upper, target.slice.step]))
            container[key] = value
            return
        raise ParameterizationError('unsupported fixture assignment target')

    def assignment(self, node, aliases, bindings):
        if isinstance(node, ast.Assign):
            value = self.value(node.value, aliases, bindings)
            for target in node.targets:
                self.bind(target, value, aliases, bindings)
        elif isinstance(node, ast.AnnAssign):
            if node.value is not None:
                self.bind(node.target, self.value(node.value, aliases, bindings), aliases, bindings)
        else:
            target = copy.deepcopy(node.target)
            target.ctx = ast.Load()
            if type(node.op) not in INPLACE:
                raise ParameterizationError('unsupported fixture update operation')
            value = INPLACE[type(node.op)](self.value(target, aliases, bindings), self.value(node.value, aliases, bindings))
            self.bind(node.target, value, aliases, bindings)

    def emit(self, node, aliases, bindings, indices):
        case = self.parse_case(node, aliases, bindings)
        case.update(_node=node, _indices=indices)
        self.cases.append(case)
        return case

    def block(self, statements, aliases, bindings, indices=(), in_loop=False):
        aliases.update(self.collect_imports(statements, aliases))
        skip = 0
        for node in statements:
            if skip:
                skip -= 1
                continue
            if id(node) in self.groups:
                assertions, eligible = self.groups[id(node)]
                self.mutation(node, assertions, eligible, aliases, bindings, indices)
                skip = len(assertions)
                continue
            if isinstance(node, (ast.Import, ast.ImportFrom, ast.Pass)):
                continue
            if isinstance(node, ast.FunctionDef):
                if node.decorator_list:
                    raise ParameterizationError('decorators are outside the test grammar')
                self.block(node.body, dict(aliases), dict(bindings), indices)
            elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
                self.assignment(node, aliases, bindings)
            elif isinstance(node, (ast.For, ast.While)):
                self.loop(node, aliases, bindings, indices)
            elif isinstance(node, (ast.Assert, ast.Try)):
                self.emit(node, aliases, bindings, indices)
            elif isinstance(node, ast.If):
                branch = node.body if self.value(node.test, aliases, bindings) else node.orelse
                self.block(branch, aliases, bindings, indices, in_loop)
            elif isinstance(node, ast.Expr):
                self.value(node.value, aliases, bindings)
            elif isinstance(node, (ast.Break, ast.Continue)) and in_loop:
                raise BreakLoop() if isinstance(node, ast.Break) else ContinueLoop()
            else:
                raise ParameterizationError('unsupported statement on line ' + str(node.lineno))

    def step(self):
        self.steps += 1
        if self.steps > MAX_LOOP_STEPS:
            raise RuntimeError('parameterization exceeded the finite discovery step limit')

    def loop(self, node, aliases, bindings, indices):
        case = self.emit(node, aliases, bindings, indices)
        children_start = len(self.cases)
        count, broken = 0, False
        try:
            iterator = iter(self.value(node.iter, aliases, bindings)) if isinstance(node, ast.For) else None
            while True:
                if iterator is None:
                    if not self.value(node.test, aliases, bindings):
                        break
                else:
                    try:
                        value = next(iterator)
                    except StopIteration:
                        break
                    self.bind(node.target, value, aliases, bindings)
                self.step()
                iteration = count
                count += 1
                try:
                    self.block(node.body, aliases, bindings, indices + (iteration,), True)
                except ContinueLoop:
                    continue
                except BreakLoop:
                    broken = True
                    break
            if not broken:
                self.block(node.orelse, aliases, bindings, indices)
            case['loop_passed'] = count > 0
        except (ParameterizationError, ValueErrorInSpec):
            raise
        except Exception as error:
            case['loop_passed'] = False
            case['evaluation_error'] = type(error).__name__ + ': ' + str(error)
        case['iterations'] = count
        case['_members'] = [child for child in self.cases[children_start:] if child['op'] != 'loop']


def expand(tree, parse_case, collect_imports, entrypoint):
    expander = Expander(parse_case, collect_imports, entrypoint)
    try:
        expander.block(tree.body, {}, {})
    except (ParameterizationError, ValueErrorInSpec):
        raise
    except Exception as error:
        raise ParameterizationError(str(error)) from error
    return expander.cases
