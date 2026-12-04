# Checkpoint 3 architecture, method and evidence review

## Local result

The final real-CLI regression passed **268 cases**: **193 applicable inherited** and **75 checkpoint-3 cases**, with **605 raw CLI invocations**. All 68 explicit released requirements have current representative evidence at the selected runtime boundary. Three inherited parameterizations rejecting numeric `>` were superseded by primitive number comparisons; no other inherited case was retired. The independent helper is stopped.

Current app/test/document identity: `98ee741634be12ea62a2362a13ac8f2b45762e2619e8f7add47d65b9a660044a`. Every final invocation's file map and the suite-start file map match the current 18-file tree. The 35 generic tooling controls passed against unchanged original tools. Raw failed and successful attempts remain alongside the final run.

## Ownership and realized changes

`expressions.py` owns primitive name classification, allowed AST grammar, exactly-once prefix tracing and returned-value expression evaluation. It uses native evaluation only after syntax/name validation with an explicit primitive namespace. The solution is invoked by the existing Python or Node runtime exactly once per eligible case. `discovery.py` owns source IDs and legacy specialized truth/tolerance forms; `semantics.py` owns structural equality, tolerance and expression/exception outcomes. `values.py`, embedded into Python artifacts, and the Node template own tagged container graphs. `generation.py` provides shared read-only metadata lookup for normal and usage-error discovery.

The native trace marker stops before the selected call and captures arguments. A second AST replaces that call with the runtime-observed primitive result. Short-circuit prefixes therefore cannot manufacture an invocation; first-iterable comprehensions can consume a result once, while repeated call contexts reject. Returned-value equality uses inherited structural/default-tolerance semantics; other primitive comparisons retain native Python meaning.

## Actual method use and rework

The inherited contract inventory and eight-axis crosswalk were reviewed for every released obligation. Classification-contracts was applied to selected calls, primitive helpers, prohibited calls, and error outcomes; temporal-order-and-causality was applied to prefix reachability, one invocation, repeated contexts and post-call evaluation. These skills were read before this implementation. Independent helper oracles were derived before code review. No technique was invented or retroactively claimed as previously used.

The first cumulative run passed 259 cases, but the bounded independent review found two gaps: a builtin-named entrypoint escaped counting as a callback, and tree-only serialization lost shared inner lists made by repetition. Selected-name references are now rejected outside the direct call; shared container definitions/references are retained in argument and return transport. Nine cross-runtime regressions were added, bringing the new suite to 75 cases; all 75 passed the focused rerun. A subsequent concrete error-path review demonstrated six failing builtin-name/invalid-option ID cases. Normal and usage-error paths now share metadata lookup, with safe provisional binding solely for missing/corrupt-artifact error coverage. The final 268-case run passed.

Actual coordinated edit sites were expression classification plus discovery, metadata lookup plus both CLI paths, and reference-aware transport in Python/Node plus parent decoding. The findings changed local implementation assumptions. The supplied methods already call for classification, order, boundary and independent-oracle checks, so no evidence justified rewriting a skill or claiming transferable improvement. Agent time/tokens and maintenance effort were not measured; command durations are only execution observations.

## Sensor review

The version-1.0 Python sensor scanned all 11 requested files with no parse failures, finding 73 functions, maximum CC proxy 28, total mass proxy 2351.240444, high-complexity mass proxy 1578.249914, and high-mass fraction 0.671241. The largest functions are literal_value (28), encode_value (25), trace_expression (24), parse_message (20) and decode_value (20). Classification and graph transport account for added decisions; no refactor was performed solely to lower a scalar.

Adding expressions.py changed the registered source scope relative to checkpoint 2. The change-impact tool returned its expected incomparable/investigate disposition (exit 2); maintenance outcome remains UNESTABLISHED, with no matched task trial or baseline effort. The earlier pre-usage-fix sensor files are retained; `sensors/python_freeze.stdout` is the actual frozen-source snapshot. The Node template is excluded from this Python-only scope, as established by the inherited scanner capability control. Repeated-call syntax is not binding, alias or effect analysis and would not by itself establish the callback finding. No syntax-based performance or safety inference is made.

## Limits retained

- Conformance is representative local authored evidence. Official benchmark tests, scores and observational findings remain sealed and were not inputs.
- The primitive namespace and methods are explicit; exhaustive Python builtin coverage is not claimed. Multiple syntactic entrypoint sites, indirect selected-name callbacks, skipped-call branches and repeated comprehension call contexts are rejected under the documented conservative trace policy.
- Primitive evaluation uses decoded standard values. Tested shared container references are preserved, but arbitrary custom-object behavior, immutable-container cycles, universal cross-language type identity and mutation effects on later solution state are unestablished.
- Global tolerance remains absolute with zero default; returned-value equality is structural/tolerant, while ordered and membership operations use Python primitive semantics. Existing nominal cross-language exception-name and native Node arithmetic policies remain.
- New capabilities require current generated artifacts. Full historical-artifact compatibility is unverified; legacy outcome-only progress remains readable for its existing cases.
- Conservative Node binding, arbitrary native/background stream writers and detached descendants remain outside exhaustive coverage. Parent primitive evaluation is not bounded by the solution subprocess timeout. No operating-system sandbox is claimed.
- The Python sensor covers 11 explicit application sources and excludes Node. Scope expansion prevents a direct cross-checkpoint maintenance comparison; static syntax metrics do not prove semantic binding, alias/effect safety, runtime cost or maintenance gains.
- MAINTENANCE_TRACKING.md remains unavailable from the authorized baseline; its contents were not invented. Existing self-contained procedures and restored companions were reused. No skill/tool evolution or transferable gain is claimed.
- Publication and a verified checkpoint-3 destination commit remain coordinator-owned and pending.
