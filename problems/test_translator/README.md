# Babel Code Goat

A test-harness translator and runner for the released checkpoints 1 through 5.

## Runtime and invocation

The application uses the Python standard library and Node.js. It was verified with **Python 3.12.16** and **Node.js 24.22.3**. No pip or npm package is needed by the application. The TypeScript backend uses Node's native TypeScript transformation, including transformation of enums; it does not perform static type checking.

The canonical entrypoint is `babel_code_goat.py`. An executable `babel_code_goat` shim is also included.

```bash
python3 /path/to/test_translator/babel_code_goat.py generate /path/to/tests --entrypoint solve --lang python
python3 /path/to/test_translator/babel_code_goat.py test /path/to/solution.py /path/to/tests --lang python
```

Select `javascript` or `typescript` to produce and execute `tester.js` or `tester.ts`. Python uses `tester.py`. `test` always requires the selected tester to exist and never writes that tester. All application modules and generation templates are in this directory.

`test` writes exactly one JSON line to stdout with `status`, `passed`, and `failed`. Exit codes are 0 for pass, 1 for fail, and 2 for error. The optional `--timeout SECONDS` flag sets a positive runtime limit; its default is 30 seconds. `test --tol FLOAT` sets the default absolute floating/Decimal comparison tolerance (zero when omitted). Positive infinity is accepted; negative values and NaN are rejected. `--tol` is a test-only option.

## Test source

Put Python test files anywhere beneath the supplied tests directory. Every `.py` file is considered recursively; a root `tests.py` is optional. An empty discovered test set is an error. Non-Python files matching `test*.*`, `*_test.*`, `tests.*`, or `*_tests.*` are discovery errors, including in nested directories. The three canonical root artifacts `tester.py`, `tester.js`, and `tester.ts` are reserved and excluded so generation and testing can coexist. Other ordinary assets are ignored. Files are processed in lexical relative-path order with separate fixture scopes. Use the released assertion forms and raise-any blocks, including inside uncalled nested functions. Values include `None`, booleans, integers, floats, strings, lists, tuples, dictionaries with any supported hashable key, sets, frozen sets, `collections.Counter`, `collections.deque`, `collections.defaultdict`, and `decimal.Decimal`. Qualified and imported constructor names are supported; imports of `collections`, `decimal`, `math` and `re` are parsed without execution. The `generate` entrypoint name, its final method component, or the literal `ENTRYPOINT` placeholder can identify the call in assertions.

```python
# expect_stdout: "hello\n"
assert solve([1, 2]) == {"answer": 3}

def more_cases():
    assert solve([]) != None
```

Each test ID uses its relative forward-slash path and original physical line, such as `nested/check.py:4`; multiple assertions on one line receive zero-based ordinal suffixes. A raise-any block uses the `try` line. Raw stream expectations are Python string literals on comment lines immediately preceding the test; whitespace and line endings remain significant.

## Primitive expressions and single invocation

Each ordinary assertion must reach exactly one selected entrypoint call. Mutation assertions instead trace to their immediately preceding grouped call, as described below. Primitive arithmetic, ordering, membership, boolean expressions, slicing/indexing, string/container methods, and helpers such as `len`, `sorted`, `sum`, `min`, `max`, `abs`, `round`, `all` and `any` can compose around that call. Primitive constructors and operations can also build its arguments and the expected value.

```python
assert 3 == add(1, 2)
assert add(1, 2) in [1, 2, 3]
assert sorted(solve([3, 1, 2])) == [1, 2, 3]
assert [x + 1 for x in solve([1, 2])] == [2, 3]
```

Use a tests directory with the appropriate selected entrypoint for each example. Calls on either side of equality work. Returned-value equality retains structural comparison and default tolerance, while ordered comparisons and membership retain Python primitive operation semantics. `math.isclose` and explicit absolute-difference expressions retain their own native arithmetic rules.

Discovery validates an explicit primitive namespace and evaluates only its primitive prefixes until it reaches the selected call. Completed primitive prefix values are retained, so stateful operations such as list.pop are not replayed against changed fixture state. It does not import the test module or run the solution. The runner invokes the solution once, then the common evaluator applies the remaining expression to its observed primitive return value. List repetition retains shared container references through argument and return transport.

Two selected call sites, unknown calls, indirect references to the selected entrypoint as callbacks/factories, and branches that skip the call are rejected before generation effects. A comprehension may use the call in its first iterable; putting it in a repeated body, filter or later iterator is unsupported. Reusing one returned value, for example `[solve(1)] * 2`, makes only one invocation. A selected name such as `abs` or `len` takes precedence over the primitive helper with that spelling.

## Parameterization loops

Fixture assignments and `for`/`while` loops can construct parameterized tests. Each loop occurrence is itself a test: it passes when its body executes at least once, and fails for zero iterations or an unevaluable primitive iteration/condition. Each reached body assertion becomes a separate test and retains the single-entrypoint rule. A failing body assertion does not turn a nonempty loop's own result into a failure.

```python
cases = [((1, 2), 3), ((2, 3), 5)]
for args, expected in cases:
    assert add(*args) == expected
```

For this three-line source, the loop is `tests.py:2`, and the assertions are `tests.py:3:0` and `tests.py:3:1`. `enumerate`, `range(len(cases))`, tuple/list target unpacking, starred positional arguments, body assignments and augmented updates such as `i += 1` are supported. Primitive iterables can be composed with `zip`, `map`, `reversed` and generator expressions. A loop body can use primitive `if`, `break` and `continue` control flow.

An empty loop reports only its loop ID and no body assertion IDs. Nested loops have a distinct inner-loop occurrence per outer iteration. This implementation uses colon-separated outer-to-inner indices and preserves `#ordinal` for distinct source test sites on one physical line, before the iteration suffixes. The released text fixes the single-level example but does not fully prescribe nested/same-line suffix composition.

Cases execute in loop/iteration/source order. Each case snapshots its primitive arguments and expected bindings, so later loop updates cannot rewrite earlier cases. Starred argument transport preserves shared containers between positional arguments. A loop stream directive compares the combined raw streams of its descendant assertion invocations. Callable loading is deferred until a reached assertion requires it; a loop-only test does not need a resolved callable.

Discovery has an operational budget of 10,000 loop iteration steps across the source. Exceeding it marks the owning loop as unevaluable. This prevents an unbounded `while` loop from hanging discovery; it is not a released numeric threshold or a general resource sandbox. Primitive function evaluation itself can still have substantial cost.

## Mutation groups

A selected entrypoint call can be a statement or assignment immediately followed by one or more assertions containing no entrypoint calls. Every grouped assertion must reference a variable passed to the call or a variable directly assigned its return. Each assertion keeps its own line ID, while all assertions in a group share one actual invocation.

```python
a = [2, 0, 2, 1, 1, 0]
sort_colors(a)
assert a == [0, 0, 1, 1, 2, 2]
assert len(a) == 6
```

Blank lines and comments do not interrupt statement adjacency. An intervening assignment or other executable statement does. A constant assertion or an assertion referring only to an unrelated variable is invalid. Comprehension-local names do not establish links to outer fixtures. An alias-only reference is insufficient unless that alias was itself passed or directly assigned. The implementation accepts argument-expression free variables and assignment/unpacking targets as eligible names; the release does not fully prescribe every complex-expression case. After at least one eligible no-call assertion, an ordinary single-call assertion starts its own test.

Generation validates groups throughout each file before writing an artifact, including groups within unentered loops. Testing runs approved primitive fixture operations in source order and uses a persistent generated target runtime for actual invocations. Shared standard-container state is synchronized between that runtime and the fixture interpreter. Consecutive groups, primitive updates between groups, returned aliases, ordinary calls between groups, and mutation-dependent loops can therefore observe earlier effects. Assertions in a group also share any primitive effects in their own expressions. Failed assertions do not prevent later assertions from being reported.

A call-level stream expectation applies to its grouped assertions; a directly preceding assertion directive overrides that stream for the assertion. A loop aggregates each shared invocation's raw streams once. This attribution policy preserves exact raw matching and avoids repeating a call simply to produce multiple assertion outcomes.

## Callable resolution and semantics

Python functions and no-argument class instances/static methods are loaded from the solution path. JavaScript and TypeScript support plain unexported named functions and classes, as well as CommonJS and ECMAScript exports. Generated Node testers use the VM modules flag internally to support ECMAScript modules. The solution executes as actual Python, JavaScript, or transformed TypeScript.

Nested values compare structurally. Sets are unordered, counters compare counts with missing zero entries, deques compare sequence contents, and defaultdicts compare mapping entries. Non-string-keyed mappings use Map in Node. Decimal arguments use a numeric wrapper in Node that preserves their original precision for transport; ordinary Node arithmetic still follows Number semantics. Tuple arguments remain tuples in Python and become arrays in Node. Sequence comparison treats tuples and lists structurally. Truth assertions use Python-like emptiness for containers. Integers outside JavaScript's exact Number range use BigInt for transport; arithmetic performed by a solution still follows that language's semantics.

`math.isclose` assertions use Python math.isclose semantics with per-assert absolute/relative parameters. `abs(a - b) < tol` and `<= tol` retain their strict/inclusive native arithmetic semantics. These local policies override the default tolerance. Typed raises can require an exception name and substring or Python-regex message match; Node custom error constructor names/inheritance are recognized without inventing a mapping from RangeError to ValueError.

An ordinary exception from a normal assertion fails that test. A raise-any expectation passes on an exception if its stream expectations also match. Missing solution/runtime/callable, corrupt tester metadata, process death and timeout produce an error result, with every unexecuted test listed as failed. Completed results are retained when subsequent execution stops.

New tester artifacts emit tagged runtime observations; a shared Python semantic evaluator owns container comparison, tolerance and message regexes. Legacy outcome-only progress remains readable for unchanged checkpoint 1 cases. Regenerate old artifacts to obtain newly added comparison capabilities. The tester artifact contains its callable configuration and static default cases/forecasts. The `test` command discovers current recursive sources and supplies cases or mutation-runtime requests privately to the existing tester, allowing updated tests to execute without changing the artifact. Mutation programs require the CLI orchestration path; their default forecast is not a standalone execution plan.

## Scope and limitations

The test-source grammar includes primitive fixture assignments, parameterization loops, positional/starred primitive arguments, assertion/tolerance expressions, nested `def` blocks, supported library imports, and raise expectation blocks. Unrelated imports, decorators, assertion messages, and solution keyword arguments in `tests.py` are rejected. Defaultdict factories may be supported builtin types or None; arbitrary factory lambdas are not part of the declarative grammar. Primitive callbacks are restricted to registered helpers; user-defined callbacks are unsupported. These restrictions do not apply to solution source.

The Node callable loader uses conservative candidate-name discovery followed by runtime binding checks. Exotic computed/escaped lexical bindings and complete arbitrary package/module interoperability are not exhaustively verified. The harness executes the supplied solution; it is not an operating-system security sandbox. Node stream capture covers console/process writes and synchronous filesystem writes to descriptors 1 and 2; arbitrary native/background writers are not fully controlled.

Pure assertion files retain the earlier snapshot expansion path. Mutation programs use live fixture expansion and synchronize tested shared container identities across invocations. Primitive evaluation operates on standard values and does not preserve arbitrary custom-object behavior. A Node dictionary that gains non-string keys is promoted from a plain object to Map to preserve key types; a solution retaining the former host object across this representation change cannot rely on universal cross-language identity. Transport preserves tested shared list/dict/container references, while arbitrary cyclic graphs and immutable-container cycles are not an established contract. Native Node containers created by a solution have their usual translated array/Set/Map meaning; exact Python type identity is not universally inferred. The primitive namespace is explicit in `babel_goat/expressions.py`; coverage is representative, not an exhaustive promise about every Python builtin.

Mutation programs use one elapsed runtime deadline and preserve completed observations on timeout or process death. If the solution stops before revealing a value or mutation that determines future iterations, the exact unseen iteration count cannot be inferred. Pre-execution forecasts cover statically expandable occurrences; mutation-dependent while counts are marked unknown before execution. Such failures produce an error, but exhaustive identities for dynamically unknowable future occurrences are not claimed. Parent-side primitive computation, large graph retention and detached descendants are not fully resource-bounded.

Some cross-language truth/coercion choices and the allocation of specific failures between `fail` and `error` are interpretations where the released text does not fully specify them. The requirement/oracle records distinguish those choices from explicit requirements. Local passing tests are not an official benchmark score.

## Authored regression checks

From the run root, with the supplied private environment:

```bash
ARMC_EVIDENCE_DIR="$PWD/engineering/checkpoint_5/raw/reproduction" \
TMPDIR="$PWD/engineering/tmp" PYTHONDONTWRITEBYTECODE=1 \
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest \
problems/test_translator/authored_tests -q \
--basetemp engineering/tmp/pytest_reproduction
```

Each CLI invocation records its actual argv, working directory, relevant environment, timeout, source identities, stdout, stderr and exit code. The test oracles were independently authored from the released specification; no benchmark evaluator tests were accessed.
