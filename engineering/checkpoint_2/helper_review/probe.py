import json
import math
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path.cwd()
HERE = ROOT / 'engineering/checkpoint_2/helper_review'
CODE = "import sys; sys.path.insert(0, 'problems/test_translator'); from babel_goat.cli import main; raise SystemExit(main())"
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', TMPDIR=str(HERE))
probes = [
    ('float_strict', 'assert abs(f() - 0.1) < 0.2\n', 'def f():\n    return 0.3\n', abs(0.3 - 0.1) < 0.2),
    ('float_isclose', 'import math\nassert math.isclose(f(), 0.3, abs_tol=5e-17, rel_tol=0)\n', 'def f():\n    return 0.1 + 0.2\n', math.isclose(0.1 + 0.2, 0.3, abs_tol=5e-17, rel_tol=0)),
    ('infinite_distance', 'assert abs(f() - 1e309) <= 0.0\n', 'def f():\n    return 1e309\n', abs(float('inf') - float('inf')) <= 0.0),
    ('synthesized_raise', 'try:\n    f()\n    assert False\nexcept ValueError as e:\n    assert "bad" in str(e)\n', 'class TruthBomb(list):\n    def __bool__(self):\n        raise ValueError("bad")\ndef f():\n    return TruthBomb()\n', False),
    ('real_raise_control', 'try:\n    f()\n    assert False\nexcept ValueError as e:\n    assert "bad" in str(e)\n', 'def f():\n    raise ValueError("bad")\n', True),
]
for label, tests, solution, oracle in probes:
    directory = HERE / label
    directory.mkdir(exist_ok=True)
    (directory / 'tests.py').write_text(tests)
    path = directory / 'solution.py'
    path.write_text(solution)
    outputs = []
    for args in (["generate", str(directory), "--entrypoint", "f", "--lang", "python"], ["test", str(path), str(directory), "--lang", "python"]):
        command = [sys.executable, '-B', '-c', CODE, *args]
        result = subprocess.run(command, cwd=ROOT, env=ENV, capture_output=True, text=True)
        outputs.append({'argv': command, 'cwd': str(ROOT), 'returncode': result.returncode, 'stdout': result.stdout, 'stderr': result.stderr})
    print(json.dumps({'case': label, 'python_oracle': oracle, 'commands': outputs}))
print(json.dumps({'float_strict_actual_distance': repr(abs(0.3 - 0.1)), 'float_isclose_actual_distance': repr(abs((0.1 + 0.2) - 0.3))}))
