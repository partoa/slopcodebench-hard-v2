# Babel Code Goat

A test-harness translator and runner for the released checkpoint 1 contract.

## Runtime and invocation

The application uses the Python standard library and Node.js. It was verified with **Python 3.12.16** and **Node.js 24.22.3**. No pip or npm package is needed by the application. The TypeScript backend uses Node's native TypeScript transformation, including transformation of enums; it does not perform static type checking.

The canonical entrypoint is `babel_code_goat.py`. An executable `babel_code_goat` shim is also included.

```bash
python3 /path/to/test_translator/babel_code_goat.py generate /path/to/tests --entrypoint solve --lang python
python3 /path/to/test_translator/babel_code_goat.py test /path/to/solution.py /path/to/tests --lang python
```

Select `javascript` or `typescript` to produce and execute `tester.js` or `tester.ts`. Python uses `tester.py`. `test` always requires the selected tester to exist and never writes that tester. All application modules and generation templates are in this directory.

`test` writes exactly one JSON line to stdout with `status`, `passed`, and `failed`. Exit codes are 0 for pass, 1 for fail, and 2 for error. The optional `--timeout SECONDS` flag sets a positive runtime limit; its default is 30 seconds.

## Test source

Put `tests.py` in the supplied tests directory. Use the released assertion forms and raise-any blocks, including inside uncalled nested functions. Values are literal `None`, booleans, integers, floats, strings, lists, tuples and dictionaries with string keys. The `generate` entrypoint name, its final method component, or the literal `ENTRYPOINT` placeholder can identify the call in assertions.

```python
# expect_stdout: "hello\n"
assert solve([1, 2]) == {"answer": 3}

def more_cases():
    assert solve([]) != None
```

Each test ID refers to its original physical line in `tests.py`; multiple assertions on one line receive zero-based ordinal suffixes. A raise-any block uses the `try` line. Raw stream expectations are Python string literals on comment lines immediately preceding the test; whitespace and line endings remain significant.

## Callable resolution and semantics

Python functions and no-argument class instances/static methods are loaded from the solution path. JavaScript and TypeScript support plain unexported named functions and classes, as well as CommonJS and ECMAScript exports. Generated Node testers use the VM modules flag internally to support ECMAScript modules. The solution executes as actual Python, JavaScript, or transformed TypeScript.

Nested values compare structurally. Tuple arguments remain tuples in Python and become arrays in Node. Sequence comparison treats tuples and lists structurally. Truth assertions use Python-like emptiness for containers. Integers outside JavaScript's exact Number range use BigInt for transport; arithmetic performed by a solution still follows that language's semantics.

An ordinary exception from a normal assertion fails that test. A raise-any expectation passes on an exception if its stream expectations also match. Missing solution/runtime/callable, corrupt tester metadata, process death and timeout produce an error result, with every unexecuted test listed as failed. Completed results are retained when subsequent execution stops.

The tester artifact contains its callable configuration and standalone default cases. The `test` command discovers current `tests.py` and supplies those cases privately to the existing tester, allowing updated tests to be executed without changing the artifact.

## Scope and limitations

Only the released test-source grammar is implemented: positional literal arguments and the four assertion shapes, nested `def` blocks, and the listed `try` block. Assignments, imports, loops, decorators, assertion messages, keyword arguments and splats in `tests.py` are rejected. These restrictions do not apply to solution source.

The Node callable loader uses conservative candidate-name discovery followed by runtime binding checks. Exotic computed/escaped lexical bindings and complete arbitrary package/module interoperability are not exhaustively verified. The harness executes the supplied solution; it is not an operating-system security sandbox. Node stream capture covers console/process writes and synchronous filesystem writes to descriptors 1 and 2; arbitrary native/background writers are not fully controlled.

Some cross-language truth/coercion choices and the allocation of specific failures between `fail` and `error` are interpretations where the released text does not fully specify them. The requirement/oracle records distinguish those choices from explicit requirements. Local passing tests are not an official benchmark score.

## Authored regression checks

From the run root, with the supplied private environment:

```bash
ARMC_EVIDENCE_DIR="$PWD/engineering/checkpoint_1/raw/reproduction" \
TMPDIR="$PWD/engineering/tmp" PYTHONDONTWRITEBYTECODE=1 \
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest \
problems/test_translator/authored_tests -q \
--basetemp engineering/tmp/pytest_reproduction
```

Each CLI invocation records its actual argv, working directory, relevant environment, timeout, source identities, stdout, stderr and exit code. The test oracles were independently authored from the released specification; no benchmark evaluator tests were accessed.
