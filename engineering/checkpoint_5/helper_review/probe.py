import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path.cwd()
HERE = ROOT / 'engineering/checkpoint_5/helper_review'
PACKAGE = ROOT / 'problems/test_translator/babel_goat'
SOURCE_NAMES = ('mutation.py', 'dynamic.py', 'graph.py', 'discovery.py', 'parameterization.py', 'expressions.py', 'execution.py', 'generation.py', 'semantics.py', 'values.py', 'templates/python_tester.py', 'templates/node_tester.js')
CODE = "import sys; sys.path.insert(0, 'problems/test_translator'); from babel_goat.cli import main; raise SystemExit(main())"
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', TMPDIR=str(HERE))

def hashes():
    return {str((PACKAGE / name).relative_to(ROOT)): hashlib.sha256((PACKAGE / name).read_bytes()).hexdigest() for name in SOURCE_NAMES}

def run(args):
    command = [sys.executable, '-B', '-c', CODE, *args]
    completed = subprocess.run(command, cwd=ROOT, env=ENV, capture_output=True, text=True, timeout=15)
    return {'argv': command, 'cwd': str(ROOT), 'env_overrides': {'PYTHONDONTWRITEBYTECODE': '1', 'TMPDIR': str(HERE)}, 'returncode': completed.returncode, 'stdout': completed.stdout, 'stderr': completed.stderr}

def native(files, solution):
    observations = []
    for path, source in files.items():
        if not path.endswith('.py'):
            continue
        namespace = {'__name__': '__native_probe__'}
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                exec(compile(solution, '<own-solution>', 'exec'), namespace)
                exec(compile(source, path, 'exec'), namespace)
                result = {'passed': True}
            except Exception as error:
                result = {'passed': False, 'exception': type(error).__name__, 'message': str(error)}
        observations.append({'path': path, **result, 'stdout': out.getvalue(), 'stderr': err.getvalue()})
    return observations

PY_BUMP = 'def bump(a):\n    a.append(1)\n    print("tick")\n    return a\n'
JS_BUMP = 'function bump(a) { a.push(1); console.log("tick"); return a; }\n'
shared = 'a = []\nb = a\nr = bump(a)\n# expect_stdout: "tick\\n"\nassert a == [1]\n# expect_stdout: "tick\\n"\nassert r is a\nbump(b)\nassert b == [1, 1]\n# expect_stdout: "tick\\ntick\\n"\nfor i in range(2):\n    bump(a)\n    assert len(a) == 3 + i\n    assert a is b\n'
probes = [
    ('shared_recursive_coexistence', {'nested/check.py': shared, 'other/check.py': 'a = []\nbump(a)\nassert a == [1]\n', 'README.md': 'ordinary asset\n'}, PY_BUMP, JS_BUMP, ('python', 'javascript', 'typescript'), 'all three generate/test cycles pass with recursive relative IDs; mutation results/aliases persist; loop stdout counts each invocation once', True),
    ('builtin_fixture_name', {'check.py': 'list = []\nbump(list)\nassert list == [1]\n'}, PY_BUMP, JS_BUMP, ('python',), 'generate succeeds and test passes; list is a direct passed fixture variable', True),
    ('unrelated_assert_rejected', {'check.py': 'a = []\nb = []\nbump(a)\nassert b == []\n'}, PY_BUMP, JS_BUMP, ('python',), 'discovery rejects assertion lacking a passed/assigned variable', False),
    ('comprehension_shadow_rejected', {'check.py': 'a = []\nbump(a)\nassert all(a == 1 for a in [1])\n'}, PY_BUMP, JS_BUMP, ('python',), 'discovery rejects a comprehension-local name as an unrelated reference', False),
    ('assigned_result', {'check.py': 'result = f(1)\nassert result == 2\n'}, 'def f(x):\n    return x + 1\n', 'function f(x) { return x + 1; }\n', ('python',), 'direct result assignment is an eligible reference', True),
    ('key_shape_state', {'check.py': 'd = {}\nf(d)\nassert d == {"a": 1}\nd[1] = 2\nf(d)\nassert d[1] == 2\n'}, 'def f(d):\n    d["a"] = 1\n', 'function f(d) { if (typeof d.set === "function") d.set("a", 1); else d.a = 1; }\n', ('python', 'javascript'), 'numeric mapping key introduced between valid mutation groups remains present', True),
]
print(json.dumps({'kind': 'source_hashes_before', 'hashes': hashes()}))
for label, files, py_solution, js_solution, languages, oracle, check_native in probes:
    directory = HERE / label
    tests_dir = directory / 'cases'
    tests_dir.mkdir(parents=True, exist_ok=True)
    for relative, source in files.items():
        target = tests_dir / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(source)
    entrypoint = 'bump' if label in ('shared_recursive_coexistence', 'builtin_fixture_name', 'unrelated_assert_rejected', 'comprehension_shadow_rejected') else 'f'
    evidence = {'case': label, 'oracle': oracle, 'test_source_hashes': {relative: hashlib.sha256(source.encode()).hexdigest() for relative, source in files.items()}, 'commands': []}
    if check_native:
        evidence['native_python'] = native(files, py_solution)
    for language in languages:
        extension = {'python': 'py', 'javascript': 'js', 'typescript': 'ts'}[language]
        solution = directory / ('solution.' + extension)
        solution.write_text(py_solution if language == 'python' else js_solution)
        generated = run(['generate', str(tests_dir), '--entrypoint', entrypoint, '--lang', language])
        evidence['commands'].append(generated)
        if generated['returncode'] == 0:
            evidence['commands'].append(run(['test', str(solution), str(tests_dir), '--lang', language, '--timeout', '5']))
    print(json.dumps(evidence))

# One tree-wide invalid-file check also records failed-generate artifact preservation.
directory = HERE / 'testlike_asset_rejected'
tests_dir = directory / 'cases'
(tests_dir / 'nested').mkdir(parents=True, exist_ok=True)
(tests_dir / 'nested' / 'check.py').write_text('assert f(1) == 1\n')
solution = directory / 'solution.py'
solution.write_text('def f(x):\n    return x\n')
evidence = {'case': 'testlike_asset_rejected', 'oracle': 'test-like .txt causes discovery error throughout tree and preserves existing tester', 'commands': []}
evidence['commands'].append(run(['generate', str(tests_dir), '--entrypoint', 'f', '--lang', 'python']))
tester = tests_dir / 'tester.py'
evidence['tester_sha256_before'] = hashlib.sha256(tester.read_bytes()).hexdigest()
(tests_dir / 'nested' / 'sample_tests.txt').write_text('not Python\n')
evidence['commands'].append(run(['generate', str(tests_dir), '--entrypoint', 'f', '--lang', 'python']))
evidence['tester_sha256_after'] = hashlib.sha256(tester.read_bytes()).hexdigest()
evidence['commands'].append(run(['test', str(solution), str(tests_dir), '--lang', 'python', '--timeout', '5']))
print(json.dumps(evidence))
print(json.dumps({'kind': 'source_hashes_after', 'hashes': hashes()}))
