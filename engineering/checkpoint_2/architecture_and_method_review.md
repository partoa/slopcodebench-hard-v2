# Checkpoint 2 architecture and actual method delta

The unchanged core method, baseline skill/tool versions, initial source firewall and tool-capability caveats are reused by reference from checkpoint 1. The new release was inventoried before implementation: 18 new explicit obligations, 40 inherited rows, and six old negative parameterizations explicitly superseded by the new dictionary/set grammar. The migration-and-compatibility skill was newly retrieved and applied to the wire/progress transition and cumulative regression scope. No generic skill/tool was modified or promoted.

## Concrete structural decision

Container, tolerance and regex meaning now belongs to one Python `semantics.py` boundary. Target runtimes still load and invoke the actual same-language solution. They emit tagged return/exception/stream observations. Python's safe literal/value codec is embedded in generated Python testers from its single owned source; Node owns the target representation adapter. The CLI retains the public JSON/exit contract, and the execution layer retains complete-ID reconciliation and tester immutability.

This avoids maintaining separate implementations of Python regex and all numeric/container comparison policies in both target templates. It is a responsibility decision based on the new contract, not a branch-count target. A policy correction still requires coordinated parser metadata and observation/evaluator integration when the distinction spans those responsibilities. The helper findings demonstrated that composition must be tested: source presence alone did not establish invocation-origin or arithmetic fidelity.

Legacy outcome-only progress is still accepted for ordinary older artifacts. Newly added capabilities are verified with artifacts produced by the current generator; the full historical-artifact capability matrix is not established. Regeneration is documented for newly added features. No test invocation modifies the selected existing tester.

## Evidence-driven corrections

1. The first inherited run had 52 failures and 91 passes. One stale Node call to the removed evaluator caused the failures; the observation loop was wired correctly afterward.
2. The new feature run had 46 passes and three malformed-regex failures. `re.error` was not normalized as discovery failure; it now reaches the exact empty error envelope.
3. A cumulative run passed 192 cases. A fresh, read-only helper then supplied four independent native-Python contrasts demonstrating three defects: decimal-string rationalization changed explicit arithmetic semantics; equal infinities incorrectly bypassed subtraction; and runner truth inspection could manufacture a typed solution exception.
4. Comparison policies now retain the source operation and literal tolerance type. `math.isclose` calls Python math.isclose; explicit absolute-difference assertions execute native subtraction with the stated strict/inclusive operator. General Decimal equality retains precision. Invocation exceptions are recorded separately from inspection failures, and unnecessary inspection is skipped for raise expectations.
5. The final cumulative run passes 196 cases: 143 applicable inherited cases and 53 checkpoint-2/review controls. The final source map was rechecked after execution. All five highest-priority inherited questions received new source-specific reviews.

The three invalid assumptions from the helper findings were retired locally. Existing generic methods were sufficient to reason about the corrections, and no generalizable technique improvement or causal Arm C advantage is claimed. The helper is an additional resource: one fresh agent, initial account/history absence confirmed, current-spec/code-only access, no implementation edits, and completed/stopped before freeze. Its five probes and native comparisons remain in `helper_review/`. This is bounded independent reasoning, not official benchmark certification.

## Structural sensor observations and limits

Maintenance sensor 1.0 parsed all ten explicitly requested Python sources and reported 46 named functions, peak CC proxy 28, total mass proxy 1641.0824572401955, and high-complexity mass 996.5551039644538 (fraction 0.6072547418734572 at threshold 10). The largest local proxy is `values.py:literal_value`, which owns the expanded safe constructor grammar. Other concentration lies in value encoding, message/assertion parsing and recursive structural comparison. These are inspection cues. Current corrections remain localized to their owned parsing, transport and comparison boundaries; no evidence justifies fragmenting those functions solely to lower the proxy.

The scope grew from nine Python sources to ten when `semantics.py` was added. The supplied change-impact tool correctly returns `INCOMPARABLE_SCOPE_COVERAGE_OR_THRESHOLD` and exit 2; no cross-checkpoint scalar improvement is claimed. The Python sensor does not analyze the Node template or prove semantics of generated code. The prior JavaScript unsupported-source control and tool capability audit remain applicable to this unchanged sensor, while actual generated runtimes are exercised by current tests. All 35 generic tool controls were rerun and passed; the unchanged tool/skill hashes were reverified.

`MAINTENANCE_TRACKING.md` remains unavailable. Its contents were not invented. No maintenance-effort measurement, token estimate or sensor repair is claimed.

## Remaining interpretation and capability limits

The default global tolerance is absolute, with zero default; dictionary keys retain exact identity while value comparisons can be tolerant. Positive infinity is supported; negative/NaN tolerance is rejected. Cross-container sequence equivalence and Counter/plain-mapping adaptation remain documented translation choices. Node uses Map/Set/arrays and a precision-preserving Decimal transport wrapper; ordinary Node arithmetic still uses its native numeric semantics. Supported defaultdict factories are registered builtins or None, not arbitrary factory code. Cross-language typed exceptions use names/inheritance without an invented RangeError-to-ValueError mapping.

The inherited conservative Node binding, native/background stream and detached descendant limits remain. No security sandbox or exhaustive package/runtime compatibility is claimed. These limits are distinct from the demonstrated current-source requirement cases and are retained openly in the question/freeze records.
