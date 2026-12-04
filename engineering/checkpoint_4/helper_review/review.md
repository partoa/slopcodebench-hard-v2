# Checkpoint 4 independent review

Status: complete and stopped. One demonstrated current-code discrepancy; no application edits.

## Scope and oracle derivation

The released checkpoint requires loop-as-test outcomes independent of body assertion outcomes, no body IDs for zero iterations, failing loop outcomes when iteration cannot be evaluated, the illustrated enumerate/range/while and unpacking forms, nested loop occurrences, and explicit line/iteration IDs for the published flat example. Previous primitive-operation and exactly-one-entrypoint requirements remain applicable.

The bounded probe set used the current Python CLI via its package entry function. All writes were under this helper directory. Every shell tool command used the assigned root as workdir. Probe processes had PYTHONDONTWRITEBYTECODE=1 and TMPDIR set to this helper directory. Source hashes before and after the probes are identical.

## Finding: a mutating primitive prefix is evaluated twice against different state

Solution:

```python
def f(x):
    return x
```

Tests:

```python
values = [1, 2]
for x in [0]:
    assert values.pop() + f(x) == 2
```

Native Python passes: pop contributes 2, leaving values equal to [1], and the entrypoint returns 0.

Harness generation returns 0. Testing returns 1 and exactly:

```json
{"status":"fail","passed":["tests.py:2"],"failed":["tests.py:3:0"]}
```

Expected benchmark outcome is pass with both IDs in passed. This expression has one entrypoint invocation and uses an accepted primitive list operation with fixture state.

Source boundary: problems/test_translator/babel_goat/expressions.py, trace_expression line 229 evaluates the original prefix with live bindings; line 241 captures bindings only afterward; lines 239 and 246 retain the prefix expression and the post-prefix state. evaluate_expression, lines 305 and 307, decodes that state and evaluates the retained prefix again. The second pop contributes 1, causing the false failure.

Source SHA-256 at probe time for expressions.py: 492b6ff86d9f47664099dac538a7cef341815a25371538221a44916abc2eb787.

Contrasting control:

```python
values = [2, 3]
for x in [0]:
    assert f(values.pop()) == len(values) + 2
```

This passes both natively and in the harness. The comparison correctly needs state after the argument pop. A correction must preserve that behavior while avoiding replay of a completed prefix. The release does not enumerate every mutating method, but this finding concerns an already accepted ordinary list operation, not a request for speculative extra syntax.

## Other bounded probe outcomes

- Published starred-argument example: exact passed IDs tests.py:2, tests.py:3:0, tests.py:3:1.
- One incorrect body result: loop and first assertion pass; only tests.py:3:1 fails.
- Empty list, range(0), empty string, while False: exactly four failing loop IDs; no body IDs.
- Noniterable integer and an unbound while condition: exactly the two failing loop IDs; status fail and exit 1.
- Nested [[1, 2], []]: passing outer occurrence, passing first inner occurrence, two passing body assertions, failing second inner occurrence.
- Released while progression: one passing loop and two passing assertions.
- Enumerate and index assignment: two passing loop tests and four passing assertions; assignment lines generate no tests.
- Argument-side mutation control: passes as described above.

Nested occurrence counts and line attribution were checked. Nested separator spelling and same-line suffix composition were not treated as new requirements. Native execution records establish primitive/assertion behavior; released benchmark rules, rather than ordinary Python's empty-loop behavior, supply the loop-as-test oracle.

## Evidence

- command.txt: exact top-level probe command.
- probe.py: self-contained probe definitions and native Python comparisons.
- probe_output.jsonl: exact subprocess argv, cwd, environment overrides, return codes, raw stdout/stderr, source hashes, probe-source hashes and native results.
- Per-case directories: exact own test/solution files and generated tester files.

## Exposure attestation and limits

No authored tests, worker/coordinator/evaluator records, other-agent material, account/history or personal context, official outcomes/audits, future specifications, Library, GitHub or web were accessed. Reads stayed within authorized released material, current implementation, own probes and installed runtime modules. No implementation changes were made. This was a bounded Python review of shared expansion/expression logic, not exhaustive language or cross-runtime coverage. No remaining review dependency.
