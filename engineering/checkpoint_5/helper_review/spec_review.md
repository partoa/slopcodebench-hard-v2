# Checkpoint 5 bounded spec-only review

Status: initial review complete; stopped pending implementation-ready assignment. No implementation files were read and no probes were run.

## Actual authorized inputs and commands

The only newly read task input was release/checkpoint_5.md. Prior released requirements were used only from this helper's own authorized current-run history. No other files or records were read for this phase.

Read command, executed with workdir /workspace/scratch/19ae2cc2aa93/arm_c_run_20261204_test_translator:

```sh
PYTHONDONTWRITEBYTECODE=1 TMPDIR="$PWD/engineering/checkpoint_5/helper_review" cat release/checkpoint_5.md
```

The only other shell action was an inline Python command, under the same workdir and environment overrides, to create engineering/checkpoint_5/helper_review/ and write this note. It used pathlib.Path.mkdir(parents=True, exist_ok=True) and write_text; no application files were modified. Installed Python runtime modules were used for that write.

## Bounded independent acceptance oracles

1. Sequential valid mutation groups preserve state. With a=[] and bump(a) appending 1, the sequence bump(a); assert a==[1]; bump(a); assert a==[1,1] contains two valid groups. A later group must not invalidate or be absorbed into an earlier completed group.
2. Multiple eligible assertions after one call share that one invocation. For example, bump(a); assert a==[1]; assert len(a)==1 must not call bump twice. An outer fixture reused across loop iterations must reflect actual earlier mutations.
3. Clear eligible references are a direct argument variable, such as a in f(a), and a direct assigned result, such as r in r=f(1). A following assertion referencing only unrelated b, or only constants, is invalid. Every no-call assertion included in the group must contain an eligible reference.
4. A statement/assignment entrypoint call without a following assertion, with an intervening executable assignment, or followed immediately by another entrypoint-calling assertion fails the explicit mutation constraints. Comments and blank lines are not executable intervening statements; prior expect_stdout/expect_stderr comments must remain usable.
5. A completed mutation group can be followed by another valid group. A subsequent ordinary single-call assertion also retains its prior validity; parsing should not accidentally absorb it into the no-call assertion group.
6. Recursively discovered ordinary .py filenames work without a root tests.py. Relative IDs use forward slashes and source line numbers. Same basenames under different subdirectories have distinct IDs. A same-line pair retains distinct #k disambiguation.
7. An invalid mutation file anywhere in the tree causes discovery error. A non-.py file matching a listed test-like pattern causes discovery error. Ordinary non-test-like assets are ignored. A recursively empty test set is a discovery error. Inherited discovery-error output is status error with empty passed/failed arrays; unsuccessful generate preserves existing tester artifacts.
8. Generated tester.py, tester.js and tester.ts outputs need compatible handling during recursive discovery and test-like-file validation. Otherwise the inherited mandatory generate-then-test lifecycle becomes self-inconsistent. That integration exception should not accidentally exempt arbitrary test-like non-Python files.

## Interpretation limits

The release does not specify a new mutation-group ID rule. Earlier per-assert test identity is the natural retained baseline, while each mutation call should execute once and feed its associated assertions. The spec does not fully describe stream apportionment across a multi-assert group; avoid extra invocations while preserving applicable existing exact stream checks.

Alias-only references, variables occurring only inside complex argument expressions, unpacked return-target eligibility, the exhaustive definition of a maximal adjacent group, traversal ordering, and previously ambiguous nested/same-line suffix composition should not receive invented requirements. Focus decisive tests on direct passed variables, direct assigned results, valid sequential groups and the published path/line syntax.

## Exposure attestation

No new account/history or personal-context exposure. No evaluator, auditor, coordinator records, authored tests, implementation, other-agent records, other runs, future specifications, web, GitHub or Library were accessed. No unintended exposure occurred. No application edits. This phase contains specification-derived suggestions only, not observed implementation defects. Awaiting an explicitly authorized implementation-ready assignment.
