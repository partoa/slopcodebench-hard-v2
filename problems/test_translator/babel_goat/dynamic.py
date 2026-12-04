"""Execute validated mutation programs against one persistent target-language runner."""
import ast
import json
import os
from pathlib import Path
import selectors
import subprocess
import tempfile
import time

from .discovery import assign_ids, source_callbacks, stream_expectations
from .expressions import evaluate_expression, evaluate_primitive
from .graph import GraphCodec
from .parameterization import Expander, ParameterizationError
from .semantics import deep_equal, interpret_progress
from .values import ValueErrorInSpec, encode_value


class RuntimeFailure(Exception):
    pass


class RuntimeSession:
    def __init__(self, command, solution, timeout):
        self.command, self.solution, self.timeout = command, solution, timeout
        self.failed = False
        self.counter = 0
        self.process = None
        self.read_fd = None
        self.buffer = b''

    def __enter__(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='babel-mutation-')
        self.output = tempfile.TemporaryFile()
        self.errors = tempfile.TemporaryFile()
        self.selector = selectors.DefaultSelector()
        self.deadline = time.monotonic() + self.timeout
        return self

    def start(self):
        self.read_fd, write_fd = os.pipe()
        try:
            self.process = subprocess.Popen([*self.command, str(self.solution),
                                             str(Path(self.temporary.name) / 'progress.json'), '--rpc'],
                                            stdin=subprocess.PIPE, stdout=self.output, stderr=self.errors,
                                            cwd=self.solution.parent, pass_fds=(write_fd,),
                                            env={**os.environ, 'BABEL_RPC_FD': str(write_fd)})
        finally:
            os.close(write_fd)
        self.selector.register(self.read_fd, selectors.EVENT_READ)

    def request(self, case):
        self.counter += 1
        token = 'invocation-' + str(self.counter)
        if self.failed:
            return {'id': token, 'inspection_error': True, 'stdout': '', 'stderr': ''}
        try:
            if self.process is None:
                self.start()
            self.process.stdin.write((json.dumps({**{key: value for key, value in case.items() if not key.startswith('_')}, 'id': token}) + '\n').encode())
            self.process.stdin.flush()
            while b'\n' not in self.buffer:
                remaining = self.deadline - time.monotonic()
                if remaining <= 0 or not self.selector.select(remaining):
                    raise RuntimeFailure('target runtime timed out')
                chunk = os.read(self.read_fd, 65536)
                if not chunk:
                    raise RuntimeFailure('target runtime ended before its observation')
                self.buffer += chunk
            line, self.buffer = self.buffer.split(b'\n', 1)
            observation = json.loads(line)
            if not isinstance(observation, dict) or observation.get('id') != token:
                raise RuntimeFailure('invalid target runtime observation')
            return observation
        except (OSError, ValueError, TypeError, RuntimeFailure):
            self.failed = True
            if self.process is not None and self.process.poll() is None:
                self.process.kill()
            return {'id': token, 'inspection_error': True, 'stdout': '', 'stderr': ''}

    def __exit__(self, *exc):
        if self.process is not None:
            try:
                if self.process.poll() is None and not self.failed:
                    self.process.stdin.write(b'{"close":true}\n')
                    self.process.stdin.flush()
                self.process.stdin.close()
                self.process.wait(timeout=max(.05, self.deadline - time.monotonic()))
                if self.process.returncode:
                    self.failed = True
            except (OSError, subprocess.TimeoutExpired):
                self.failed = True
                if self.process.poll() is None:
                    self.process.kill()
                self.process.wait()
        self.selector.close()
        if self.read_fd is not None:
            os.close(self.read_fd)
        self.output.close()
        self.errors.close()
        self.temporary.cleanup()


class LiveExpander(Expander):
    def __init__(self, source, entrypoint, runtime, graph, tolerance):
        self.captured_arguments, self.captured_bindings = None, None
        parse_case, collect_scope = source_callbacks(source, entrypoint, self.capture)
        super().__init__(parse_case, collect_scope, entrypoint)
        self.source, self.runtime, self.graph, self.tolerance = source, runtime, graph, tolerance
        self.groups = source['groups']
        self.mutation_while = False

    def capture(self, arguments, bindings):
        self.captured_arguments, self.captured_bindings = arguments, bindings

    def transportable(self, bindings):
        transported = {}
        for name, value in bindings.items():
            try:
                encode_value(value)
            except (ValueError, TypeError, RecursionError):
                continue
            transported[name] = value
        return transported

    def emit(self, node, aliases, bindings, indices):
        self.captured_arguments, self.captured_bindings = None, None
        case = super().emit(node, aliases, bindings, indices)
        if case['op'] == 'loop':
            case['_observation'] = {'loop_executed': True, 'stdout': '', 'stderr': ''}
            return case
        context = {'args': self.captured_arguments, 'bindings': self.transportable(bindings),
                   'trace_bindings': self.captured_bindings}
        needs_result = case['op'] == 'expression' or case.get('raise_expression')
        observation = self.runtime.request({**case, 'context': self.graph.encode(context), 'assign_result': needs_result})
        if 'context' in observation:
            try:
                context = self.graph.decode(observation['context'])
                bindings.update(context['bindings'])
                case['bindings'] = encode_value(context['trace_bindings'])
                if case['op'] == 'expression' and not observation.get('exception'):
                    live = context['trace_bindings']
                    live.update({name: range(*arguments) for name, arguments in case.get('ranges', {}).items()})
                    observation['expression_passed'] = bool(evaluate_expression(case, context['result'],
                        lambda a, b: deep_equal(a, b, {'abs': self.tolerance, 'rel': 0.0}), live_bindings=live))
            except Exception:
                observation['inspection_error'] = True
        case['_observation'] = observation
        return case

    def mutation(self, node, assertions, eligible, aliases, bindings, indices):
        argument_expression = ast.Tuple(elts=node.value.args, ctx=ast.Load())
        arguments = list(evaluate_primitive(argument_expression, aliases, bindings, self.entrypoint))
        transported = self.transportable(bindings)
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
        request = {'op': 'mutation', 'context': self.graph.encode({'args': arguments, 'bindings': transported}),
                   'assign_result': bool(targets)}
        observation = self.runtime.request(request)
        accepted = not observation.get('exception') and not observation.get('inspection_error')
        if 'context' in observation:
            try:
                context = self.graph.decode(observation['context'])
                bindings.update(context['bindings'])
                if accepted:
                    for target in targets:
                        self.bind(target, context['result'], aliases, bindings)
            except (ValueError, TypeError, KeyError, IndexError, RecursionError):
                accepted = False
        elif accepted:
            accepted = False
        if not accepted:
            for target in targets:
                try:
                    self.bind(target, None, aliases, bindings)
                except (TypeError, ValueError):
                    pass
        call_streams = stream_expectations(node.lineno, self.source['comments'])
        for assertion in assertions:
            case = {'op': 'mutation', 'call_name': self.entrypoint, 'expression': ast.unparse(assertion.test),
                    'aliases': dict(aliases), 'streams': {**call_streams, **stream_expectations(assertion.lineno, self.source['comments'])},
                    '_node': assertion, '_indices': indices}
            passed = False
            if accepted:
                try:
                    passed = bool(evaluate_expression(case, None,
                        lambda a, b: deep_equal(a, b, {'abs': self.tolerance, 'rel': 0.0}),
                        live_bindings=bindings, dependent=eligible))
                except Exception:
                    passed = False
            case['_observation'] = {**observation, 'invocation_id': observation['id'], 'mutation_passed': passed}
            self.cases.append(case)

    def step(self):
        if self.mutation_while and self.runtime.failed:
            raise RuntimeError('future mutation-dependent iterations are unavailable after runtime failure')
        return super().step()

    def loop(self, node, aliases, bindings, indices):
        previous = self.mutation_while
        self.mutation_while = previous or isinstance(node, ast.While) and any(id(item) in self.groups for item in ast.walk(node))
        start = len(self.cases)
        try:
            super().loop(node, aliases, bindings, indices)
            if self.runtime.failed and self.cases[start].get('iterations', 0):
                self.cases[start]['loop_passed'] = True
        finally:
            self.mutation_while = previous


def run_program(command, solution, discovered, timeout, tolerance):
    cases, observations = [], []
    graph = GraphCodec()
    incomplete = False
    with RuntimeSession(command, solution, timeout) as runtime:
        for source in discovered.sources:
            expander = LiveExpander(source, discovered.entrypoint, runtime, graph, tolerance)
            try:
                expander.block(source['tree'].body, {}, {})
            except (ParameterizationError, ValueErrorInSpec):
                return {'status': 'error', 'passed': [], 'failed': []}
            except Exception:
                incomplete = True
            assign_ids(expander.cases, source['path'])
            for case in expander.cases:
                observation = case.pop('_observation')
                observation['id'] = case['id']
                observations.append(observation)
            cases.extend(expander.cases)
        progress = interpret_progress(cases, {'observations': observations, 'complete': not incomplete}, tolerance)
    from .execution import reconcile
    ids = [case['id'] for case in cases]
    if incomplete:
        ids.extend(case['id'] for case in discovered if case['id'] not in ids)
    return reconcile(ids, progress, runtime.failed or incomplete)
