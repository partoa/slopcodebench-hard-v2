# Checkpoint 3 release and oracle review — before implementation

Authority: release/checkpoint_3.md at the active pinned blob. All 58 prior explicit obligations remain applicable; one prior invalid-grammar case (`assert solve(1) > 0`) is explicitly superseded by primitive number comparison coverage. Its three language parameterizations are retired and replaced by positive/negative number comparisons. The other 193 inherited cases remain applicable. Ten new rows split the general traceability/primitive clauses and three explicit examples. Inventory was derived before application edits; results begin NOT_RUN.

## Actual method application

The inherited eight-axis crosswalk and contract inventory procedure are reused. Classification-contracts and temporal-order-and-causality were read at this release. Their concrete use is the following decision boundary and ordered trace probe; they are not claimed as validated transferable gains.

| Expression condition | Classification and effect | Authority / uncertainty |
| --- | --- | --- |
| Exactly one selected entrypoint call, reached through primitive prefixes | Eligible test; evaluate invocation once and apply expression to its returned value | Single-call clause |
| Two syntactic selected call sites, even conditionally exclusive | Unsupported; reject before generation effects | Multiple calls unsupported; conservative static policy |
| Unknown named call or method receiver not built from permitted primitive context | Unsupported; reject before generation effects | No multi-function clause |
| Registered number/string/container builtin or method, or tolerance helper | Permitted operation; native Python primitive semantics over observed values | Primitive clause; exhaustive allowed set is unspecified |
| Single call in a short-circuited branch never reached | Unsupported; do not manufacture a passing invocation | Exactly one invocation; precise error taxonomy unspecified |
| Call in a repeated comprehension body/filter | Unsupported because invocation count is not statically one | Conservative trace policy; call in first iterable can be once |
| Primitive manipulation duplicates the returned value | Eligible; this duplicates data, not invocation | Derived from invocation count |

The selected entrypoint takes priority over a coincident builtin name when metadata is available. Discovery must not infer that `len` is necessarily a primitive if selected as the entrypoint. Testing may read valid artifact metadata before discovery to establish this identity, while preserving discovery-error empty coverage and no artifact writes.

## Independent oracles

Use the published RHS/membership/sorted examples with passing and neighboring failing values. Native Python calculations justify arithmetic/string/container results; exact stdout `called\n` proves one invocation in composed expressions. Unknown helper and multiple-call contrasts must reject generation with byte/mtime preservation and yield discovery error with empty ID lists on test. A primitive expression that raises after a normal solution return must fail an ordinary assertion, never be classified as an invocation exception. Existing numeric/tolerance, exception, stream and artifact regressions remain mandatory.

A clean cp2 helper was continued with only released cp3 text and its own current-run history. Before seeing code it independently proposed RHS, membership, sorted/indexing/arithmetic, value-repetition, unknown calls, multi-call short circuits, and invocation-count contrasts. It explicitly marks exhaustive builtin coverage and skipped-call handling as under-specified. It waits for implementation-ready review; no evaluator or other agent knowledge is input.

## Architecture and known limits to review

Add one expression module to own allowed operations, call identity and trace compilation. Evaluate pure argument/prefix expressions without executing tests.py or solution code. Capture the sole call's arguments with a terminating trace marker, then replace the call with its observed primitive return value for result evaluation. Keep actual invocation and engine inspection exceptions separate. Preserve specialized direct truth assertions and existing tolerance policies when applicable. Common comparison retains inherited structural/default tolerance behavior when a returned value participates.

Parent-side expression evaluation uses decoded primitive values; arbitrary custom object behavior, shared mutable object identity with later solution state, and unrestricted callbacks are not established. Comprehensions are supported only where their entrypoint call is once, not in repeated contexts. Primitive helper breadth will be documented rather than described as exhaustive. No packages, skill edits or tool edits are planned. Missing MAINTENANCE_TRACKING.md remains a disclosed baseline reference limit.
