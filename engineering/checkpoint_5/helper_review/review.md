# Checkpoint 5 bounded implementation review

Status: complete and stopped. Two demonstrated discrepancies. No application edits. Source hashes were identical before and after all probes.

## Authority and scope

Checkpoint 5 permits a statement/assignment entrypoint call immediately followed by no-call assertions when each assertion references a passed or directly assigned variable. It adds recursive .py discovery and relative-path test IDs. Earlier released requirements retain primitive fixture operations, loops, arbitrary expressible dictionary keys, language targets, exact streams, and generated-artifact behavior.

Only the authorized current mutation, dynamic, graph, discovery, parameterization, expression, execution, generation, semantics, value-codec and tester-template files were eligible for manual source inspection/hashing. CLI probes executed the current package entry function. No authored tests or other engineering records were read. Own solution files were kept outside their recursive test roots.

## Finding 1: a fixture variable named like a builtin is incorrectly ineligible

Test file check.py:

```python
list = []
bump(list)
assert list == [1]
```

Solution:

```python
def bump(a):
    a.append(1)
    print("tick")
    return a
```

Native Python passes. Harness generation exits 2 with stderr:

```text
mutation assertion must reference a passed or directly assigned variable
```

The expected result is successful generation followed by a passing check.py:3. The variable list is directly passed to the statement call and referenced in the immediately following no-call assertion. No release reserves builtin names against fixture bindings.

Boundary: problems/test_translator/babel_goat/mutation.py, groups_in line 90, subtracts every BUILTINS, MODULES and import-alias name from eligibility without checking whether that spelling is a fixture variable. The decisive source hash is c097f39e6f0222e19110eabb8decdcc8b292c91ed2c1d378f837e23fcf5819e3.

## Finding 2: JavaScript loses a numeric dict key added between valid groups

Test file check.py:

```python
d = {}
f(d)
assert d == {"a": 1}
d[1] = 2
f(d)
assert d[1] == 2
```

Python solution:

```python
def f(d):
    d["a"] = 1
```

JavaScript solution:

```javascript
function f(d) {
  if (typeof d.set === "function") d.set("a", 1);
  else d.a = 1;
}
```

Native Python and the Python harness pass both assertions. JavaScript generation succeeds, but its test command exits 1 and prints:

```json
{"status":"fail","passed":["check.py:3"],"failed":["check.py:6"]}
```

Both mutation groups meet the explicit constraints. The intervening primitive assignment adds a valid integer dictionary key. The supplied function only sets the string key a and intentionally handles either internal mapping representation; it does not remove key 1. The transported state must retain that key.

Boundary: problems/test_translator/babel_goat/templates/node_tester.js, decode line 53, reuses the existing plain object even after stringKeys becomes false. Line 58 then uses the tagged non-string key as a JavaScript property name instead of decoding and retaining it as a mapping key. The decisive source hash is fb51246887fe3c1a2a31bbc0488c21d9da26b4efb0c58e4ab26b5af16ff9aa6b.

## Controls and limits

A combined recursive fixture suite passed in Python, JavaScript and TypeScript, including:

- Two plain-name files, nested/check.py and other/check.py, with no root tests.py.
- Relative assertion IDs and distinct paths for duplicate basenames.
- Sequential mutation groups preserving prior changes.
- Alias identity between two passed fixture names and an assigned returned object.
- Several assertions sharing one mutation invocation.
- Two mutation loop iterations retaining state.
- Exact per-assert stdout and a loop stdout expectation counting each shared invocation once.
- Generation/testing with tester.py, tester.js and tester.ts coexisting in the same test root.
- Ordinary README.md being ignored.

A direct result assignment passed. An assertion referencing only an unrelated variable and a comprehension-local shadow of the passed variable both caused discovery rejection. Adding nested/sample_tests.txt caused generate to fail without modifying the existing tester hash; test emitted status error with empty passed/failed arrays and exit 2.

No requirement was invented for traversal order, new mutation-group IDs, alias-only eligibility, complex argument-expression eligibility, or nested/same-line suffix policy. The two findings use direct variables and ordinary released mapping operations. This is a bounded review, not exhaustive coverage of mutation failure recovery, every primitive container or every recursive filesystem shape.

## Evidence and commands

- spec_review.md: independent pre-implementation oracles and their ambiguities.
- command.txt: exact top-level probe invocation.
- probe.py: complete own fixtures, solutions, CLI calls and native comparison logic.
- probe_output.jsonl: exact argv, cwd, environment overrides, raw stdout/stderr, return codes, native results, fixture hashes, artifact-preservation hashes, and before/after implementation hashes.
- Named probe directories: exact own sources and generated artifacts.

Each shell tool call explicitly used /workspace/scratch/19ae2cc2aa93/arm_c_run_20261204_test_translator as workdir. Probe processes used PYTHONDONTWRITEBYTECODE=1, Python -B, and TMPDIR within engineering/checkpoint_5/helper_review/. All writes stayed within that directory.

## Exposure attestation

No new account/history or personal-context exposure; no evaluator, auditor, coordinator records, authored tests, other-agent records, other runs, official outcomes, future specifications, web, GitHub or Library were accessed. No unintended exposure occurred. No application edits. No remaining review dependency.
