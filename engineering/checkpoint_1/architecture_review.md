# Checkpoint 1 architecture and sensor review

## Responsibility assessment

The application has four principal boundaries:

| Boundary | Owned decisions and invariants | Concrete evidence |
| --- | --- | --- |
| `discovery.py` and `values.py` | Parse the released Python grammar without execution; preserve physical origins and literal meaning; enumerate each test exactly once. | Nested functions with unevaluable defaults, duplicate-line IDs, literal families and rejected executable statements. |
| `generation.py` | Fully validate/render before publishing one target artifact; failure cannot alter any tester; substitution must not reinterpret inserted data. | Existing/absent sentinel files, missing/invalid inputs, marker-like callable names. |
| `execution.py` and `cli.py` | Require the existing selected tester, run a real process, reconcile the complete discovered-ID partition, and own the one-line JSON result and exit mapping. | Missing artifacts/solutions, syntax/callable failures, abrupt exits, timeouts, corrupt metadata/progress and noisy imports. |
| Runtime templates | Resolve the actual solution callable, decode values, evaluate assertions and stream expectations, and persist completed outcomes. | Python/JavaScript/typed TypeScript functions and methods; independent deep-equality, stream and runtime-failure controls. |

The Node runtime template owns common JavaScript and TypeScript behavior; native TypeScript transformation is its only target-specific preparation. The Python template owns Python module/class and descriptor behavior. Their shared serialized case schema is stable for this release; no abstract framework or cache was added.

## Measured Python structure

`maintenance_sensor.py` **1.0** inspected nine explicitly listed Python sources, including both entrypoints and the Python template. All nine parsed. It reports 31 named functions, maximum CC proxy **16**, total mass proxy **762.6080040990735**, high-complexity mass **261.8448828009851**, and a high-mass fraction **0.3433544906341788** at threshold 10. These are the supplied tool's AST proxies, not benchmark metrics or a maintenance-quality grade.

The maximum is `execution.py:reconcile`. Its decisions enforce identifier types, membership, uniqueness, completion and coverage at one public-result boundary. `parse_raise` and value encode/decode naturally branch over the allowed grammar/types. The source and concrete changes do not currently justify splitting these cohesive validations merely to lower the metric. `run_tests` has the highest mass proxy because it owns process preparation and reconciliation; no repeated preparation or caching claim follows from lexical call counts.

The before/after comparison is restricted to the same Python source set and threshold. The small total-mass change follows the rendering/metadata correction. High mass is unchanged. No maintenance ease, cost improvement or causal benefit is established. The provided change-impact report correctly leaves measured work **NOT_MEASURED** and the maintenance conclusion **UNESTABLISHED**. A one-checkpoint feedback run has no trend candidates; that is insufficient history, not proof of a healthy long-term trend.

## Coverage and sensor controls

The program also contains a Node `.js` template. The Python sensor does **not** measure it. An explicit negative control asking the Python sensor to inspect that file returns exit 2 and `UNSCANNED`, as expected. The capability scan covers seven `.py` files under `babel_goat`; its `COMPLETE_FOR_SYNTAX` label is confined to that Python syntax scope. Neither tool resolves bindings, aliases, effects, generated JavaScript semantics or runtime cost.

The 29 supplied baseline-tool tests and six requirement-gate tests all pass. Those controls include malformed input, nested scopes, module work, truncated capture, timeout, duplicate records and proxy-dilution cases. They establish only the exercised tool behaviors. The actual Node binding defects were found by source reasoning and real-runtime contrasting checks, not by the Python sensor. No measurement fix or expanded language coverage is claimed. The response to the blind spot is an explicit narrower claim and runtime evidence; no unvalidated generic sensor change is introduced.

The referenced `MAINTENANCE_TRACKING.md` was not supplied. The coordinator confirmed its absence from the authorized sources. The self-contained sensor/code procedures and restored companions were used, and no claim is made to have read that absent file.

## Change localization and debt

Two corrective batches followed owned evidence. The first changed only the Node callable-resolution boundary after six failing parameterized checks. The second corrected rendering/metadata validation in `generation.py`/`discovery.py` and narrowed Node candidate selection after seven failing checks. Five underlying defect families were identified across those thirteen failing cases. The initial versions of changed source files are retained in `revisions/`.

The binding correction introduced a helper for supplied prototype ownership because runtime ambient functions must not masquerade as solution methods. This boundary remains useful independent of any metric. The rendering correction performs substitution in one pass so inserted values cannot become control markers. Metadata validation reuses the entrypoint validator with an explicit string guard. No dependency was installed, and no generic skill/tool source was changed.

Residual pressure is concentrated in Node loading and stream capture. Name candidate discovery is conservative rather than a full ECMAScript binder. Common stream API interception does not establish arbitrary native/background I/O coverage. These are retained questions with explicit evidence limits. The real regression suite is the protection for further authorized changes; static metrics alone cannot close those questions.
