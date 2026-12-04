import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path.cwd()
HERE = ROOT / 'engineering/checkpoint_4/helper_review'
PACKAGE = ROOT / 'problems/test_translator/babel_goat'
CODE = "import sys; sys.path.insert(0, 'problems/test_translator'); from babel_goat.cli import main; raise SystemExit(main())"
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', TMPDIR=str(HERE))

def hashes():
    return {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(PACKAGE.rglob('*')) if path.is_file() and path.suffix in ('.py', '.js')}

add = 'def add(a, b):\n    return a + b\n'
identity = 'def f(x):\n    return x\n'
published = 'cases = [((1,2),3), ((2,3),5)]\nfor args, exp in cases:\n    assert add(*args) == exp\n'
probes = [
    ('published_ids', published, add, 'add', 'pass IDs exactly tests.py:2, tests.py:3:0, tests.py:3:1', True),
    ('body_failure_independence', published, 'def add(a, b):\n    return a+b if a == 1 else -1\n', 'add', 'loop and first assertion pass; tests.py:3:1 fails', False),
    ('empty_loops', 'for x in []:\n    assert f(x)\nfor x in range(0):\n    assert f(x)\nfor x in "":\n    assert f(x)\nwhile False:\n    assert f(0)\n', identity, 'f', 'fail; no passed IDs; failed IDs tests.py:1, tests.py:3, tests.py:5, tests.py:7 only', False),
    ('unevaluable_loops', 'for x in 3:\n    assert f(x)\nwhile missing:\n    assert f(0)\n', identity, 'f', 'fail; no passed IDs; failed IDs tests.py:1 and tests.py:3 only', False),
    ('nested_occurrences', 'outer_cases = [[1, 2], []]\nfor case in outer_cases:\n    for x in case:\n        assert f(x) > 0\n', identity, 'f', 'four passed occurrences (outer, first inner, two assertions); second inner fails; no required nested separator convention', True),
    ('while_state', 'cases = [(1, 2), (3, 4)]\ni = 0\nwhile i < len(cases):\n    a, b = cases[i]\n    assert add(a, b) == a + b\n    i += 1\n', add, 'add', 'pass loop tests.py:3 plus assertions tests.py:5:0 and tests.py:5:1', True),
    ('enumerate_index_assignment', 'cases = [(1, 2, 3), (4, 5, 9)]\nfor _, (a, b, exp) in enumerate(cases):\n    assert add(a, b) == exp\nfor i in range(len(cases)):\n    a, b, exp = cases[i]\n    assert add(a, b) == exp\n', add, 'add', 'pass two loop tests and four assertion tests; assignments do not create IDs', True),
    ('mutable_prefix', 'values = [1, 2]\nfor x in [0]:\n    assert values.pop() + f(x) == 2\n', identity, 'f', 'pass; values.pop() contributes 2 exactly once before f', True),
    ('mutable_argument_control', 'values = [2, 3]\nfor x in [0]:\n    assert f(values.pop()) == len(values) + 2\n', identity, 'f', 'pass; expected expression sees state after the argument pop', True),
]
print(json.dumps({'kind': 'source_hashes_before', 'hashes': hashes()}))
for label, tests, solution, entrypoint, oracle, native in probes:
    directory = HERE / label
    directory.mkdir(exist_ok=True)
    tests_path, solution_path = directory / 'tests.py', directory / 'solution.py'
    tests_path.write_text(tests)
    solution_path.write_text(solution)
    evidence = {'case': label, 'oracle': oracle, 'tests_sha256': hashlib.sha256(tests.encode()).hexdigest(), 'solution_sha256': hashlib.sha256(solution.encode()).hexdigest(), 'commands': []}
    if native:
        namespace = {'__name__': '__native_probe__'}
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                exec(compile(solution, str(solution_path), 'exec'), namespace)
                exec(compile(tests, str(tests_path), 'exec'), namespace)
                result = {'passed': True}
            except Exception as error:
                result = {'passed': False, 'exception': type(error).__name__, 'message': str(error)}
        evidence['native_python'] = {**result, 'stdout': out.getvalue(), 'stderr': err.getvalue()}
    for args in (["generate", str(directory), "--entrypoint", entrypoint, "--lang", "python"], ["test", str(solution_path), str(directory), "--lang", "python"]):
        command = [sys.executable, '-B', '-c', CODE, *args]
        completed = subprocess.run(command, cwd=ROOT, env=ENV, capture_output=True, text=True)
        evidence['commands'].append({'argv': command, 'cwd': str(ROOT), 'env_overrides': {'PYTHONDONTWRITEBYTECODE': '1', 'TMPDIR': str(HERE)}, 'returncode': completed.returncode, 'stdout': completed.stdout, 'stderr': completed.stderr})
        if args[0] == 'generate' and completed.returncode:
            break
    print(json.dumps(evidence))
print(json.dumps({'kind': 'source_hashes_after', 'hashes': hashes()}))
