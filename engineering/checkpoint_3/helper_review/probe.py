import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path.cwd()
HERE = ROOT / 'engineering/checkpoint_3/helper_review'
PACKAGE = ROOT / 'problems/test_translator/babel_goat'
CODE = "import sys; sys.path.insert(0, 'problems/test_translator'); from babel_goat.cli import main; raise SystemExit(main())"
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', TMPDIR=str(HERE))

def hashes():
    return {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(PACKAGE.rglob('*')) if path.is_file() and path.suffix in ('.py', '.js')}

identity = 'def f(x):\n    print("called")\n    return x\n'
helper = 'def abs(x):\n    print("called")\n    return 17\n'
controls = '\n'.join('# expect_stdout: "called\\n"\n' + line for line in (
    'assert 3 == f(3)',
    'assert f(3) in [1, 2, 3]',
    'assert 3 in f([1, 3])',
    'assert sorted(f([3, 1, 2]))[0] + 2 == 3',
    'assert [f(1)] * 2 == [1, 1]',
    'assert 0 < f(1) < 2',
    'assert False or f(1)',
)) + '\n'
probes = [
    ('released_controls', controls, identity, 'f', 'generate and test pass; each call occurs once', True),
    ('duplicate_calls', 'assert f(1) == f(1)\n', identity, 'f', 'generation rejects multiple invocation sites', False),
    ('repeated_context', 'assert [f(x) for x in [1, 2]] == [1, 2]\n', identity, 'f', 'generation rejects repeatedly executed call site', False),
    ('skipped_call', 'assert True or f(1)\n', identity, 'f', 'must not report one executed entrypoint invocation', False),
    ('unknown_outer', 'assert helper(f(1)) == 1\n', identity, 'f', 'generation rejects unknown helper', False),
    ('unknown_argument', 'assert f(helper(1)) == 1\n', identity, 'f', 'generation rejects unknown argument call', False),
    ('helper_name_control', '# expect_stdout: "called\\n"\nassert abs(-1) == 17\n', helper, 'abs', 'generate and test pass for explicitly selected helper-named entrypoint', True),
    ('helper_name_callback', 'assert abs(-1) == list(map(abs, [-1]))[0]\n', helper, 'abs', 'generation rejects two entrypoint invocations; callback name must not change binding', True),
    ('shared_input', 'assert f([[]] * 2) == [1]\n', 'def f(items):\n    items[0].append(1)\n    return items[1]\n', 'f', 'generate and test pass; list repetition creates shared references', True),
]
print(json.dumps({'kind': 'source_hashes_before', 'hashes': hashes()}))
for label, tests, solution, entrypoint, oracle, native in probes:
    directory = HERE / label
    directory.mkdir(exist_ok=True)
    tests_path = directory / 'tests.py'
    solution_path = directory / 'solution.py'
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
            evidence['tester_created'] = (directory / 'tester.py').exists()
            break
    print(json.dumps(evidence))
print(json.dumps({'kind': 'source_hashes_after', 'hashes': hashes()}))
