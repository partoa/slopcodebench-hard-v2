# Checkpoint 1 independent oracle design

Authority: only `release/checkpoint_1.md` and config metadata at the released pin. The requirement ledger was written before app code. Tests will use manually specified physical line numbers and independently chosen return/stream examples. No benchmark tests, prior outcomes or future releases were read.

## Decisions and unresolved interpretations

1. **Exception versus harness error.** An ordinary exception from an asserted call makes that test fail; missing runtime/solution/callable, process death and timeout make the run error. The text defines result/exit categories but does not completely assign failure families. Every unexecuted test must still be failed, regardless of this interpretation.
2. **Truth and cross-language sequence equality.** Tests are authored in Python. Use Python-like truth (empty sequences/dictionaries are false) and recursive value comparison. Tuples translate to target sequences; Python tuple/list identity is retained for call arguments but structural comparison treats both as sequences. The precise cross-type tuple/list and bool/number equality rules are not explicit; these choices will be marked as interpretations rather than new requirements.
3. **Raise-any origin.** Use the physical line of `try` for the single block test; do not discover the `assert False` sentinel as a second test. This follows “each block is a test” but its exact source location is not separately specified.
4. **Callable binding.** The generate entrypoint selects the callable by name; accept the literal specification placeholder `ENTRYPOINT` and the named/dotted entrypoint in test calls. Persist the selected entrypoint in the generated tester. No export requirement may be introduced for JavaScript/TypeScript.
5. **Tester lifecycle.** Generation validates first and publishes the completed single target atomically. Testing discovers current tests, requires the target artifact and executes that artifact without writing it. Runtime case data can be supplied through a private input/result channel, so current discovery and execution use the same cases.
6. **Scope of unspecified syntax.** Decorators, assignments/imports/loops, arbitrary computations, assertion messages, splats and keyword arguments are outside the explicitly listed grammar. Tests will distinguish these scope decisions from enumerated value requirements. Numeric literals retain sign, integer precision and finite/infinite float representation; JavaScript consumers still determine arithmetic semantics.

## Independent ordinary and adversarial checks

- For each real language: success, wrong return, missing generated artifact, nested functions, same-line IDs, all four assert forms, raise-any, all literal families, no-export callable forms and exact raw streams.
- Preserve all three artifact bytes and modification times across invalid generation and all test outcomes. Include a valid other-language tester to challenge accidental fallback.
- Malformed/missing discovery uses the exact empty error envelope. Successful discovery plus load failure, callable failure, abrupt process exit or timeout has a complete failed-ID partition.
- Change only a nested leaf, stream space/newline, or expected relation to supply nearby negative controls. Reshuffle dict key order and insert blank/comment lines as metamorphic changes.
- Run solutions that emit output during import as a protocol-isolation check. This is a local real-process test, not a fake or independent evaluator.

## Initial architecture decision

Use separate boundaries for source discovery/value encoding, transactional generation, process execution/result reconciliation, and language runtime templates. Discovery is shared and performs no source execution. Backend templates own callable resolution, value decoding, stream capture and assertion evaluation. The CLI alone owns the public JSON envelope. These boundaries correspond to distinct authorities and failure states, not a complexity target. No service fakes are required.

## Method application at release

`explicit-requirement-fulfillment` established R01–R40 and boundary checks. `obligation-method-crosswalk` is applied provisionally using the available methods; its missing core-axis companion reference will be revisited when supplied. `contract-interpretation` produced the distinctions above. `verification-and-oracles` produced independent contrasting examples. `state-machine-lifecycle` and `error-contracts` identified generation effects and failure reconciliation. `numbers-units-and-types` motivates tagged values across languages. `architectural-decomposition` motivates the four owned boundaries. `integration-realization` requires actual CLI/runtime tests. `try-to-break` is limited to grammar, process failure, mutation and protocol risks explicitly grounded above. Sensor capability review is pending tooling use. Generic skills are candidates, not validated learning results; no new skill is justified yet.
