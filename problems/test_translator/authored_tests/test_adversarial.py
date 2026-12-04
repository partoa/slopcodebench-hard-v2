"""Grounded challenges to current checkpoint obligations, not hidden-test probes."""
import json

import pytest

from test_checkpoint_1 import IDENTITY, LANGUAGES, generate, result


@pytest.mark.parametrize("language", ["javascript", "typescript"])
def test_binding_discovery_tolerates_noncode_words(language, invoke, make_case):
    """R36/R39: a valid named function remains callable when strings/comments contain declaration words."""
    source = "const words = 'class default function return const await'; // class if\n" + IDENTITY[language]
    tests, solution = make_case("assert solve(4) == 4\n", source, language)
    generate(invoke, tests, language)
    result(invoke("test", solution, tests, "--lang", language), "pass", ["tests.py:1"], [])


@pytest.mark.parametrize("language", ["javascript", "typescript"])
@pytest.mark.parametrize("name", ["toString", "parseInt"])
def test_class_method_names_can_overlap_runtime_globals(language, name, invoke, make_case):
    """R37/R39: runtime globals and inherited Object methods cannot hide the supplied instance method."""
    code = f"class DifferentName {{ {name}() {{ return 'owned method'; }} }}"
    tests, solution = make_case("assert ENTRYPOINT() == 'owned method'\n", code, language)
    generate(invoke, tests, language, entrypoint=name)
    result(invoke("test", solution, tests, "--lang", language), "pass", ["tests.py:1"], [])


@pytest.mark.parametrize("language", LANGUAGES)
def test_abrupt_exit_retains_completed_and_covers_unexecuted(language, invoke, make_case):
    """R11/R12: partial execution retains completed outcome and fails every unexecuted test."""
    code = {"python": "import os\ndef solve(x):\n    if x == 2:\n        os._exit(6)\n    return x\n",
            "javascript": "function solve(x) { if(x === 2) process.exit(6); return x; }",
            "typescript": "function solve(x: number): number { if(x === 2) process.exit(6); return x; }"}
    tests, solution = make_case("assert solve(1) == 1\nassert solve(2) == 2\nassert solve(3) == 3\n", code[language], language)
    generate(invoke, tests, language)
    result(invoke("test", solution, tests, "--lang", language), "error", ["tests.py:1"], ["tests.py:2", "tests.py:3"])


@pytest.mark.parametrize("language", LANGUAGES)
def test_raise_streams_and_unexpected_exception(language, invoke, make_case):
    """R23–R25: an expected exception does not bypass exact raw output requirements."""
    code = {"python": "import sys\ndef solve():\n    print('before', end='')\n    sys.stderr.write('!')\n    raise RuntimeError('controlled')\n",
            "javascript": "function solve() { process.stdout.write('before'); process.stderr.write('!'); throw new Error('controlled'); }",
            "typescript": "function solve(): never { process.stdout.write('before'); process.stderr.write('!'); throw new Error('controlled'); }"}
    source = '# expect_stdout: "before"\n# expect_stderr: "!"\ntry:\n    solve()\n    assert False\nexcept Exception:\n    pass\n# expect_stdout: "before "\ntry:\n    solve()\n    assert False\nexcept Exception:\n    pass\nassert solve() == 1\n'
    tests, solution = make_case(source, code[language], language)
    generate(invoke, tests, language)
    result(invoke("test", solution, tests, "--lang", language), "fail", ["tests.py:3"], ["tests.py:9", "tests.py:14"])


@pytest.mark.parametrize("language", LANGUAGES)
def test_empty_container_truth_is_consistent_with_python_source(language, invoke, make_case):
    """Interpretation Q01: Python test-source truth semantics; not a separately explicit coercion rule."""
    source = "assert not solve([])\nassert not solve({})\nassert not solve(())\nassert solve([0])\nassert solve({'x': 0})\n"
    tests, solution = make_case(source, IDENTITY[language], language)
    generate(invoke, tests, language)
    result(invoke("test", solution, tests, "--lang", language), "pass", [f"tests.py:{i}" for i in range(1, 6)], [])


@pytest.mark.parametrize("progress", [
    {"passed": ["tests.py:1", "tests.py:1"], "failed": [], "complete": True},
    {"passed": ["unknown"], "failed": [], "complete": True},
    {"passed": "tests.py:1", "failed": [], "complete": True},
    {"passed": [], "failed": [], "complete": True},
])
def test_invalid_private_progress_fails_closed(progress, invoke, make_case):
    """D02 supporting R11/R12: a controlled corrupt tester cannot forge a public partition."""
    tests, solution = make_case("assert solve(1) == 1\n", IDENTITY["python"], "python")
    target = generate(invoke, tests, "python")
    header = target.read_text().splitlines()[:2]
    target.write_text("\n".join(header) + "\nimport pathlib, sys\npathlib.Path(sys.argv[2]).write_text(" + repr(json.dumps(progress)) + ")\n")
    result(invoke("test", solution, tests, "--lang", "python"), "error", [], ["tests.py:1"])


@pytest.mark.parametrize("language", LANGUAGES)
def test_blank_line_metamorphism_changes_only_ids(language, invoke, make_case):
    """R16/R19: adding comment/blank lines changes physical IDs while preserving outcomes."""
    tests, solution = make_case("assert solve(2) == 2\nassert solve(3) == 4\n", IDENTITY[language], language)
    generate(invoke, tests, language)
    result(invoke("test", solution, tests, "--lang", language), "fail", ["tests.py:1"], ["tests.py:2"])
    (tests / "tests.py").write_text("# added comment\n\nassert solve(2) == 2\nassert solve(3) == 4\n")
    result(invoke("test", solution, tests, "--lang", language), "fail", ["tests.py:3"], ["tests.py:4"])


@pytest.mark.parametrize("language", LANGUAGES)
def test_entrypoint_names_do_not_reenter_template_substitution(language, invoke, make_case):
    """R01/R36 plus literal preservation: valid names that resemble rendering markers stay data."""
    name = "__CASES_LITERAL__" if language == "python" else "__CASES_JSON__"
    code = IDENTITY[language].replace("solve", name)
    tests, solution = make_case("assert ENTRYPOINT('__CONFIG_JSON__') == '__CONFIG_JSON__'\n", code, language)
    generate(invoke, tests, language, entrypoint=name)
    result(invoke("test", solution, tests, "--lang", language), "pass", ["tests.py:1"], [])


@pytest.mark.parametrize("metadata", [[], {"version": 1, "language": "python", "entrypoint": 7}])
def test_corrupt_tester_metadata_keeps_error_envelope(metadata, invoke, make_case):
    """R09/R11/R12: corruption in an existing artifact cannot bypass the public result contract."""
    tests, solution = make_case("assert solve(1) == 1\n", IDENTITY["python"], "python")
    target = generate(invoke, tests, "python")
    target.write_text("#!/usr/bin/env python3\n# BABEL_GOAT_CONFIG " + json.dumps(metadata) + "\n")
    before = target.read_bytes(), target.stat().st_mtime_ns
    result(invoke("test", solution, tests, "--lang", "python"), "error", [], ["tests.py:1"])
    assert (target.read_bytes(), target.stat().st_mtime_ns) == before


@pytest.mark.parametrize("language", ["javascript", "typescript"])
def test_class_lookup_does_not_select_incidental_primitive_method(language, invoke, make_case):
    """R37: the method belongs to the supplied class, not a primitive local's prototype."""
    code = "const incidental = 3; const wrapper = new Number(4); class Answer { valueOf() { return 17; } }"
    tests, solution = make_case("assert ENTRYPOINT() == 17\n", code, language)
    generate(invoke, tests, language, entrypoint="valueOf")
    result(invoke("test", solution, tests, "--lang", language), "pass", ["tests.py:1"], [])
