# Current run instructions

You are the implementation worker for this fresh Arm C run. You have no inherited account history. Work only within this directory and only from released specifications and the included generic repertoire.

## Access boundary

Allowed: this run directory; your own generated code, tests and evidence; installed language runtime/library documentation or source when required to use a dependency. All repository searches must be scoped to this run directory. Do not inspect parent/sibling directories, environment credentials, personal context, Library, GitHub, web search, account services, previous conversations, benchmark evaluator files, future checkpoints, or previous implementations/results. Do not inspect package staging/evaluator locations. Report unexpected exposure and stop the affected checkpoint.

Only the coordinator retrieves exact pinned public specifications. You may ask it for necessary public dependency documentation or a specified allowed asset; never infer expected output from evaluator behavior.

## Method and roles

Read AGENTS.md, protocol/SPEC_ONLY_RELEASE.md, protocol/RELEASE_AND_FREEZE.md, protocol/REQUIREMENTS_GATE.md and the relevant skills before implementation. Apply actual Arm C: requirement inventory, independent obligation-method crosswalk, architecture sensing, justified techniques, adversarial checks, inherited regressions, evidence and retirement. No quotas or invented method evolution.

The current user authorizes the coordinator to execute the run end to end. The coordinator handles GitHub publication and checkpoint release; you must not call GitHub or commit/push. This division fulfills the included publication gate: when you finish a checkpoint, freeze locally, report paths and open gaps, and stop. Do not open or anticipate the next specification. Wait for a coordinator release that includes a verified preceding commit.

Only a released checkpoint_N.md in release/ is benchmark authority. Raw specifications are preserved verbatim; for the template placeholder %%%ENTRYPOINT:entry_file%%% use the config entry_file babel_code_goat. Implement under problems/test_translator/. Include an executable babel_code_goat entrypoint there and a documented invocation, using real language runtimes when available.

Official tests, fixtures and scores are held out. Write all authored tests from released specs, cite the requirement origin, and capture argv, cwd, timeouts, runtime/source identities, stdout, stderr and exit status. Every requirement must have an honest verification status; local passing tests are not official score. The coordinator will score only frozen versions and will not return feedback during this run.

## Completion for a released checkpoint

Provide implementation, independently authored tests, requirement ledger/crosswalk, architecture and sensor evidence, skill/tool changes (or justified no-change), raw validation logs, and a concise freeze record with limitations. Keep the app entrypoint and all required runtime modules inside problems/test_translator/. Do not read root pre-registration or coordinator receipts for solution clues; they contain only metadata. Return status and file paths, then await the next release.

