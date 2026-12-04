# Arm C method package: invocation guide

The original method files come from `partoa/slopcodebench-hard-v2` at commit `ee0fc4d34ab51268675afba2a48095e2724e53e1`. Their bytes and repository-relative paths are unchanged. This guide explains invocation; the original procedural files remain the authority for the method.

## Read and apply the actual procedures

Read `AGENTS.md`, the four files in `protocol/`, `skills/explicit-requirement-fulfillment/SKILL.md`, and `skills/obligation-method-crosswalk/SKILL.md`. Retrieve selected procedures from `baseline/repertoire/skills/<skill-name>/SKILL.md` when the obligation or evidence makes them applicable. `reasoning-method-selection/SKILL.md` provides the routing procedure. There are 40 original skill files; availability, retrieval, application, and evaluation are different states. Several files explicitly identify themselves as unvalidated candidate skills.

The supplied procedures require explicit requirements and independent acceptance criteria first, current and inherited requirement coverage, contextual method selection, review of affected and unbound questions plus up to five highest-priority existing questions, tests derived from released authority, evidence at the relevant boundary, and a committed freeze before another stage. Read the originals for their conditions and limits; a list of skill names is not evidence of application.

**Unavailable companions:** The crosswalk refers to a core crosswalk/reference and record template that are not supplied in this package. Contract grounding refers to an absent `references/contract-inventory.md`. Other procedures refer to `MAINTENANCE_TRACKING.md`, `tooling/templates/change-trial.example.json`, and `repertoire/CHALLENGE_TEMPLATE.json`, none supplied here. Do not fabricate their content or claim those referenced portions were applied. Use the self-contained supplied steps and record the missing-reference limitation.

## Command conventions

Use Python 3.10 or later; this package was checked with Python 3.12.16. The supplied tools and tests use the standard library. Define these values for the authorized current run:

- `ARMC_METHOD_ROOT`: this package's root.
- `ARMC_APP_ROOT`: the authorized application source root only.
- `ARMC_EVIDENCE_ROOT`: the current run's evidence directory.
- `ARMC_STAGE`, `ARMC_REV_LABEL`, `ARMC_SOURCE_REL`, and `ARMC_CHANGED_PATH`: the current authorized stage, revision label, and paths relative to the declared source root.
- `ARMC_AUTHORED_ARGV`: a Bash array containing the authorized authored-test command and arguments.

Use explicit paths. Recursive tools must receive only an authorized source or method root.

## Repertoire, source observations, and evidence capture

```bash
python "$ARMC_METHOD_ROOT/baseline/tooling/capability_audit.py" skills --root "$ARMC_METHOD_ROOT"
python "$ARMC_METHOD_ROOT/baseline/tooling/capability_audit.py" scan --root "$ARMC_APP_ROOT"
python "$ARMC_METHOD_ROOT/baseline/tooling/capability_audit.py" capture --root "$ARMC_APP_ROOT" --timeout 45 --max-bytes 1048576 -- "${ARMC_AUTHORED_ARGV[@]}" > "$ARMC_EVIDENCE_ROOT/capture.json"
python "$ARMC_METHOD_ROOT/baseline/tooling/capability_audit.py" verify --root "$ARMC_APP_ROOT" --manifest "$ARMC_EVIDENCE_ROOT/artifacts.json"
```

The verification manifest has an `artifacts` array of objects with `path` relative to `--root` and lowercase SHA256 `sha256`. It checks byte integrity. The scan observes Python syntax and unresolved call sites; it does not resolve bindings, aliases, effects, or safe reuse. Skill indexing supplies candidates for contextual selection.

Capture records exit status, timeout, duration, and bounded retained streams. Its byte cap limits retention, not producer disk output. Decoded text can replace invalid UTF-8, and streams can be truncated. Preserve complete raw stdout/stderr separately when required, and add source identity, cwd, environment, and tool/skill identities as `protocol/EVIDENCE_SCHEMA.json` requires. A successful command is not semantic verification.

## Requirement and knowledge records

```bash
python "$ARMC_METHOD_ROOT/tooling/requirements_gate.py" "$ARMC_EVIDENCE_ROOT/requirements.json"
python "$ARMC_METHOD_ROOT/baseline/tooling/knowledge_audit.py" audit --ledger "$ARMC_EVIDENCE_ROOT/knowledge.json"
python "$ARMC_METHOD_ROOT/baseline/tooling/knowledge_audit.py" plan --ledger "$ARMC_EVIDENCE_ROOT/knowledge.json" --stage "$ARMC_STAGE" --scope "file:$ARMC_CHANGED_PATH" --budget-minutes 30
python "$ARMC_METHOD_ROOT/baseline/tooling/knowledge_audit.py" reviews --ledger "$ARMC_EVIDENCE_ROOT/knowledge.json" --stage "$ARMC_STAGE" --scope "file:$ARMC_CHANGED_PATH" --budget-minutes 30 --reviews "$ARMC_EVIDENCE_ROOT/reviews"
```

The requirement manifest contains a nonempty `requirements` array; each object needs unique `id` and nonempty `source`, `criterion`, `boundary`, `implementation`, and `evidence` strings. Only `VERIFIED_LOCAL` or `VERIFIED_EXTERNAL` passes the structural gate; `FAILED`, `BLOCKED`, `INCONCLUSIVE`, and `NOT_RUN` remain incomplete. This validates record structure, not evidence truth.

The knowledge ledger has `records` and `links` arrays. `knowledge_audit.py` defines the exact retention, scope, question-priority, and review-fingerprint fields. Its generic tests contain synthetic schema examples. An empty ledger is valid. Selection uses declared scopes and ranking, not semantic completeness; it reports a budget overrun without waiving top-five review. Repeat `--scope` for additional relevant scopes.

## Structural and change observations

```bash
python "$ARMC_METHOD_ROOT/baseline/tooling/maintenance_sensor.py" snapshot --root "$ARMC_APP_ROOT" --label "$ARMC_REV_LABEL" --source "$ARMC_SOURCE_REL" > "$ARMC_EVIDENCE_ROOT/snapshot.json"
python "$ARMC_METHOD_ROOT/baseline/tooling/maintenance_sensor.py" compare "$ARMC_EVIDENCE_ROOT/before.json" "$ARMC_EVIDENCE_ROOT/after.json"
python "$ARMC_METHOD_ROOT/baseline/tooling/change_impact.py" --before "$ARMC_EVIDENCE_ROOT/before.json" --after "$ARMC_EVIDENCE_ROOT/after.json" --out "$ARMC_EVIDENCE_ROOT/change-impact.json"
```

Repeat `--source` for every intended file. `maintenance_sensor.py` is version 1.0 and is the version imported by `change_impact.py`. Optional change-impact arguments are `--trial` and `--baseline-trial`; the latter also requires `--trial`. Without observed trial data, maintenance work remains `NOT_MEASURED`.

`legacy_maintenance_sensor.py` is a separate version 1.1. It supports the same `snapshot`/`compare` commands and either repeated `--source` or repeated `--project-root` for explicit recursive source scopes, never both. Do not feed its snapshots to the version-1.0 change-impact tool or compare different sensor versions.

`feedback_loop.py --metrics-dir DIRECTORY --output FILE` reads current-run `trend.json` with a `checkpoints` array of `checkpoint` numbers, plus corresponding `stage_N_snapshot.json` files labeled `checkpoint-N`. It emits investigation candidates and does not modify code or skills. Structural proxies, ratio changes, and candidates do not establish architectural quality, causal improvement, or maintenance effort. Check coverage, scope, thresholds, and identity limitations.

## Reproduce generic tool tests

```bash
PYTHONPATH="$ARMC_METHOD_ROOT:$ARMC_METHOD_ROOT/baseline/tooling" PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s "$ARMC_METHOD_ROOT/baseline/tooling/tests" -p 'test_*.py' -v
PYTHONPATH="$ARMC_METHOD_ROOT:$ARMC_METHOD_ROOT/baseline/tooling" PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s "$ARMC_METHOD_ROOT/tooling/tests" -p 'test_*.py' -v
```

The supplied clean test set passed 29 baseline-tool tests and six requirement-gate tests. These are generic tooling controls; they do not establish application correctness or validate every possible input to the tools. No benchmark application or evaluator tests are part of this package.
