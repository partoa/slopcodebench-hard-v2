"""Oracles derive only from release/checkpoint_1.md, cited per test.

The solution snippets and expected IDs/results here were authored locally.
No benchmark fixtures or evaluator code are used.
"""
import hashlib
import json
from pathlib import Path

import pytest

LANGUAGES = ("python", "javascript", "typescript")
EXT = {"python": "py", "javascript": "js", "typescript": "ts"}
IDENTITY = {
    "python": "def solve(x):\n    return x\n",
    "javascript": "function solve(x) { return x; }\n",
    "typescript": "function solve<T>(x: T): T { return x; }\n",
}


def result(process, status, passed, failed):
    assert process.returncode == {"pass": 0, "fail": 1, "error": 2}[status], process.stderr
    assert process.stdout.endswith("\n") and len(process.stdout.splitlines()) == 1
    response = json.loads(process.stdout)
    assert set(response) == {"status", "passed", "failed"}
    assert response == {"status": status, "passed": passed, "failed": failed}
    assert len(set(response["passed"] + response["failed"])) == len(passed) + len(failed)
    return response


def generate(invoke, tests, lang, entrypoint="solve"):
    process = invoke("generate", tests, "--entrypoint", entrypoint, "--lang", lang)
    assert process.returncode == 0, process.stderr
    return tests / ("tester." + EXT[lang])


def artifacts(directory):
    state = {}
    for extension in EXT.values():
        path = directory / ("tester." + extension)
        if path.exists():
            state[path.name] = (hashlib.sha256(path.read_bytes()).hexdigest(), path.stat().st_mtime_ns)
    return state


@pytest.mark.parametrize("language", LANGUAGES)
def test_cli_invocation(language, invoke, make_case, tmp_path):
    """R01, R35: opening commands; Solution callable form, real deployed path."""
    tests, solution = make_case("assert solve(7) == 7\n", IDENTITY[language], language)
    generate(invoke, tests, language)
    result(invoke("test", solution, tests, "--lang", language, cwd=tmp_path), "pass", ["tests.py:1"], [])
    result(invoke("test", solution, tests, "--lang", language, executable=True), "pass", ["tests.py:1"], [])


@pytest.mark.parametrize("language", LANGUAGES)
def test_generate_target_file(language, invoke, make_case):
    """R03–R04: generate behavior / On success."""
    tests, _ = make_case("assert solve(2) == 2\n", IDENTITY[language], language)
    target = generate(invoke, tests, language)
    assert target.is_file()
    assert set(artifacts(tests)) == {target.name}


@pytest.mark.parametrize("language", LANGUAGES)
def test_languages_and_invalid_language(language, invoke, make_case):
    """R02: Notes; invalid language also exercises output and coverage rules."""
    tests, solution = make_case("assert solve(1) == 1\n", IDENTITY[language], language)
    generate(invoke, tests, language)
    before = artifacts(tests)
    assert invoke("generate", tests, "--entrypoint", "solve", "--lang", "ruby").returncode != 0
    result(invoke("test", solution, tests, "--lang", "ruby"), "error", [], ["tests.py:1"])
    assert artifacts(tests) == before


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize("existing", [False, True])
@pytest.mark.parametrize("bad_source", [None, "assert (\n", "value = 1\nassert solve(value) == 1\n"])
def test_generate_failure_preserves_artifacts(language, existing, bad_source, invoke, make_case):
    """R05–R06: generate behavior / On failure, all target artifacts."""
    tests, _ = make_case("assert solve(0) == 0\n", IDENTITY[language], language)
    if existing:
        for extension in EXT.values():
            (tests / ("tester." + extension)).write_bytes(("sentinel " + extension).encode())
    before = artifacts(tests)
    if bad_source is None:
        (tests / "tests.py").unlink()
    else:
        (tests / "tests.py").write_text(bad_source)
    assert invoke("generate", tests, "--entrypoint", "solve", "--lang", language).returncode != 0
    assert artifacts(tests) == before
    assert not list(tests.glob(".babel-goat-*"))


@pytest.mark.parametrize("language", LANGUAGES)
def test_generate_required_for_each_language(language, invoke, make_case):
    """R07: strict generate → test; the other languages cannot satisfy it."""
    tests, solution = make_case("assert solve(1) == 1\nassert solve(2) == 2\n", IDENTITY[language], language)
    for other in LANGUAGES:
        if other != language:
            (tests / ("tester." + EXT[other])).write_text("other-language sentinel")
    before = artifacts(tests)
    result(invoke("test", solution, tests, "--lang", language), "error", [], ["tests.py:1", "tests.py:2"])
    assert artifacts(tests) == before


@pytest.mark.parametrize("language", LANGUAGES)
def test_test_never_modifies_testers(language, invoke, make_case):
    """R08: strict usage, forbidden tester writes under pass/fail/error."""
    tests, solution = make_case("assert solve(1) == 1\n", IDENTITY[language], language)
    generate(invoke, tests, language)
    before = artifacts(tests)
    result(invoke("test", solution, tests, "--lang", language), "pass", ["tests.py:1"], [])
    (tests / "tests.py").write_text("assert solve(1) == 2\n")
    result(invoke("test", solution, tests, "--lang", language), "fail", [], ["tests.py:1"])
    solution.unlink()
    result(invoke("test", solution, tests, "--lang", language), "error", [], ["tests.py:1"])
    assert artifacts(tests) == before


@pytest.mark.parametrize("language", LANGUAGES)
def test_result_contract(language, invoke, make_case):
    """R09–R10: exact one-line result keys and status/exit correspondence."""
    noise = {"python": "import sys\nprint('module noise')\nprint('module error noise', file=sys.stderr)\n",
             "javascript": "console.log('module noise'); console.error('module error noise');\n",
             "typescript": "console.log('module noise'); console.error('module error noise');\n"}
    tests, solution = make_case("assert solve(1) == 1\n", noise[language] + IDENTITY[language], language)
    target = generate(invoke, tests, language)
    result(invoke("test", solution, tests, "--lang", language), "pass", ["tests.py:1"], [])
    (tests / "tests.py").write_text("assert solve(1) == 9\n")
    result(invoke("test", solution, tests, "--lang", language), "fail", [], ["tests.py:1"])
    target.unlink()
    result(invoke("test", solution, tests, "--lang", language), "error", [], ["tests.py:1"])
    result(invoke("test"), "error", [], [])


@pytest.mark.parametrize("language", LANGUAGES)
def test_coverage_partition(language, invoke, make_case):
    """R11: coverage rule; manually counted mixed return assertions."""
    source = "assert solve(1) == 1\nassert solve(2) == 7\nassert solve(0)\nassert not solve(0)\n"
    tests, solution = make_case(source, IDENTITY[language], language)
    generate(invoke, tests, language)
    result(invoke("test", solution, tests, "--lang", language), "fail",
           ["tests.py:1", "tests.py:4"], ["tests.py:2", "tests.py:3"])


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize("fault", ["missing", "syntax", "callable", "exit", "timeout"])
def test_unexecuted_tests_are_failed(language, fault, invoke, make_case):
    """R12: coverage rule, controlled real-process faults; error taxonomy is an interpretation."""
    solutions = {
        "python": {"syntax": "def invalid(\n", "callable": "x = 2\n", "exit": "import os\ndef solve(x):\n    os._exit(3)\n", "timeout": "import time\ndef solve(x):\n    time.sleep(4)\n    return x\n"},
        "javascript": {"syntax": "function invalid( {", "callable": "const x = 2;", "exit": "function solve(x) { process.exit(3); }", "timeout": "function solve(x) { while(true) {} }"},
        "typescript": {"syntax": "function invalid( {", "callable": "const x: number = 2;", "exit": "function solve(x: number): never { process.exit(3); }", "timeout": "function solve(x: number) { while(true) {} }"},
    }
    tests, solution = make_case("assert solve(1) == 1\nassert solve(2) == 2\n", solutions[language].get(fault, IDENTITY[language]), language)
    generate(invoke, tests, language)
    if fault == "missing":
        solution.unlink()
    flags = ["--timeout", "0.4"] if fault == "timeout" else []
    result(invoke("test", solution, tests, "--lang", language, *flags), "error", [], ["tests.py:1", "tests.py:2"])


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize("source", [None, "assert (\n", "import os\nassert solve(1) == 1\n"])
def test_discovery_failure(language, source, invoke, make_case):
    """R13–R14: discovery failure's exact empty error envelope."""
    tests, solution = make_case("assert solve(1) == 1\n", IDENTITY[language], language)
    generate(invoke, tests, language)
    if source is None:
        (tests / "tests.py").unlink()
    else:
        (tests / "tests.py").write_text(source)
    result(invoke("test", solution, tests, "--lang", language), "error", [], [])


@pytest.mark.parametrize("language", LANGUAGES)
def test_nested_function_discovery(language, invoke, make_case):
    """R15, R18: assertions inside uncalled and nested def blocks still count."""
    source = "# no calls to these definitions\ndef outer(x=would_fail_if_executed()):\n    assert solve(1) == 2\n    def inner():\n        assert solve(3) == 3\nassert solve(4) == 4\n"
    tests, solution = make_case(source, IDENTITY[language], language)
    generate(invoke, tests, language)
    result(invoke("test", solution, tests, "--lang", language), "fail", ["tests.py:5", "tests.py:6"], ["tests.py:3"])


@pytest.mark.parametrize("language", LANGUAGES)
def test_line_ids(language, invoke, make_case):
    """R16: 1-based physical source lines, including multiline assertions."""
    source = "# heading\n\nassert solve(\n    5\n) == 5\n\n# next\nassert solve(6) == 6\n"
    tests, solution = make_case(source, IDENTITY[language], language)
    generate(invoke, tests, language)
    result(invoke("test", solution, tests, "--lang", language), "pass", ["tests.py:3", "tests.py:8"], [])


@pytest.mark.parametrize("language", LANGUAGES)
def test_same_line_ids(language, invoke, make_case):
    """R17: every same-line ID receives a zero-based ordinal suffix."""
    tests, solution = make_case("# prefix\nassert solve(1) == 1; assert solve(2) == 8; assert not solve(0)\n", IDENTITY[language], language)
    generate(invoke, tests, language)
    result(invoke("test", solution, tests, "--lang", language), "fail", ["tests.py:2#0", "tests.py:2#2"], ["tests.py:2#1"])


@pytest.mark.parametrize("language", LANGUAGES)
def test_assertion_forms(language, invoke, make_case):
    """R19–R22: listed assert forms, each with a nearby positive/negative control."""
    source = "assert solve(1) == 1\nassert solve(1) == 2\nassert solve(1) != 2\nassert solve(1) != 1\nassert solve(True)\nassert solve(False)\nassert not solve(False)\nassert not solve(True)\n"
    tests, solution = make_case(source, IDENTITY[language], language)
    generate(invoke, tests, language)
    result(invoke("test", solution, tests, "--lang", language), "fail",
           ["tests.py:1", "tests.py:3", "tests.py:5", "tests.py:7"], ["tests.py:2", "tests.py:4", "tests.py:6", "tests.py:8"])


@pytest.mark.parametrize("language", LANGUAGES)
def test_raise_any_blocks(language, invoke, make_case):
    """R23: each try expectation is one test, located at its try statement."""
    code = {"python": "def solve(x):\n    if x:\n        raise ValueError('wanted')\n    return False\n",
            "javascript": "function solve(x) { if(x) throw new Error('wanted'); return false; }",
            "typescript": "function solve(x: boolean): boolean { if(x) throw new Error('wanted'); return false; }"}
    source = "try:\n    solve(True)\n    assert False\nexcept Exception:\n    pass\n\ndef group():\n    try:\n        solve(False)\n        assert False\n    except Exception:\n        pass\nassert not solve(False)\n"
    tests, solution = make_case(source, code[language], language)
    generate(invoke, tests, language)
    result(invoke("test", solution, tests, "--lang", language), "fail", ["tests.py:1", "tests.py:13"], ["tests.py:8"])


@pytest.mark.parametrize("language", LANGUAGES)
def test_raw_stream_expectations(language, invoke, make_case):
    """R24–R25: exact raw strings; CRLF, Unicode, whitespace and independent mismatches."""
    code = {"python": "import sys, os\ndef solve():\n    os.write(1, '  héllo\\r\\n'.encode())\n    sys.stderr.write('err\\t ')\n    return 7\n",
            "javascript": "const fs = require('node:fs'); function solve() { fs.writeSync(1, '  héllo\\r\\n'); process.stderr.write('err\\t '); return 7; }",
            "typescript": "import fs from 'node:fs'; function solve(): number { fs.writeSync(1, '  héllo\\r\\n'); process.stderr.write('err\\t '); return 7; }"}
    source = '# expect_stdout: "  héllo\\r\\n"\n# expect_stderr: "err\\t "\nassert solve() == 7\n# expect_stdout: "  héllo\\n"\nassert solve() == 7\n# expect_stderr: "err\\t"\nassert solve() == 7\n'
    tests, solution = make_case(source, code[language], language)
    generate(invoke, tests, language)
    result(invoke("test", solution, tests, "--lang", language), "fail", ["tests.py:3"], ["tests.py:5", "tests.py:7"])


VALUES = [None, True, False, 0, -7, 9007199254740993, 10**40, 0.0, -2.75, 1.2e30,
          "", "quote' slash\\ newline\n nul\0 雪", [], [1, None, False], (), (5,),
          {"雪": [1, (None, {"k": -0.25})]}, {"__proto__": [True], "constructor": "data"}]


@pytest.mark.parametrize("language", LANGUAGES)
def test_value_roundtrips(language, invoke, make_case):
    """R26–R33: every allowed literal family as arguments and expected values."""
    source = "\n".join(f"assert solve({value!r}) == {value!r}" for value in VALUES) + "\n"
    tests, solution = make_case(source, IDENTITY[language], language)
    generate(invoke, tests, language)
    expected_ids = [f"tests.py:{line}" for line in range(1, len(VALUES) + 1)]
    result(invoke("test", solution, tests, "--lang", language), "pass", expected_ids, [])


@pytest.mark.parametrize("language", LANGUAGES)
def test_deep_equality(language, invoke, make_case):
    """R34: independently allocated nested values; key order irrelevant, leaf/shape changes matter."""
    code = {"python": "def solve():\n    return {'right': [True, 2.5], 'left': [1, {'雪': None}]}\n",
            "javascript": "function solve() { return {right:[true,2.5],left:[1,{'雪':null}]}; }",
            "typescript": "function solve(): object { return {right:[true,2.5],left:[1,{'雪':null}]}; }"}
    source = "assert solve() == {'left': [1, {'雪': None}], 'right': [True, 2.5]}\nassert solve() != {'left': [1, {'雪': None}], 'right': [True, 2.5]}\nassert solve() == {'left': [1, {'雪': False}], 'right': [True, 2.5]}\nassert solve() != {'left': [1], 'right': [True, 2.5]}\n"
    tests, solution = make_case(source, code[language], language)
    generate(invoke, tests, language)
    result(invoke("test", solution, tests, "--lang", language), "fail", ["tests.py:1", "tests.py:4"], ["tests.py:2", "tests.py:3"])


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize("form", ["function", "instance", "static", "assigned"])
def test_callable_forms(language, form, invoke, make_case):
    """R36–R39: named callable, no-argument class method and static method without export convention."""
    code = {
        "python": {"function": "def solve(x):\n    return x + 10\n", "instance": "class ArbitraryClass:\n    def __init__(self):\n        self.base = 10\n    def solve(self, x):\n        return x + self.base\n", "static": "class OtherClass:\n    @staticmethod\n    def solve(x):\n        return x + 10\n", "assigned": "solve = lambda x: x + 10\n"},
        "javascript": {"function": "function solve(x) { return x + 10; }", "instance": "class ArbitraryClass { constructor() { this.base = 10; } solve(x) { return x + this.base; } }", "static": "class OtherClass { static solve(x) { return x + 10; } }", "assigned": "const solve = x => x + 10;"},
        "typescript": {"function": "function solve(x: number): number { return x + 10; }", "instance": "class ArbitraryClass { private base: number; constructor() { this.base = 10; } solve(x: number): number { return x + this.base; } }", "static": "class OtherClass { static solve(x: number): number { return x + 10; } }", "assigned": "const solve = (x: number): number => x + 10;"},
    }
    tests, solution = make_case("assert solve(3) == 13\n", code[language][form], language)
    generate(invoke, tests, language)
    result(invoke("test", solution, tests, "--lang", language), "pass", ["tests.py:1"], [])


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize("source", ["x = 1\n", "import os\n", "for x in [1]:\n    assert solve(x)\n", "assert solve({1: 'a'})\n", "assert solve({1, 2})\n", "assert solve(1) > 0\n"])
def test_invalid_grammar(language, source, invoke, make_case):
    """R40: allowed non-comment grammar and string-keyed literal dictionary restriction."""
    tests, _ = make_case(source, IDENTITY[language], language)
    assert invoke("generate", tests, "--entrypoint", "solve", "--lang", language).returncode != 0
    assert artifacts(tests) == {}


@pytest.mark.parametrize("language", LANGUAGES)
def test_real_language_execution(language, invoke, make_case):
    """R35: real language syntax, including TypeScript enums/interfaces and annotations."""
    code = {"python": "def solve(x):\n    return x * 2\n", "javascript": "export function solve(x) { return x * 2; }", "typescript": "interface Input { value: number }; enum Multiplier { Two = 2 }; export function solve(x: number): number { const m: Multiplier = Multiplier.Two; return x * m; }"}
    tests, solution = make_case("assert ENTRYPOINT(4) == 8\n", code[language], language)
    generate(invoke, tests, language)
    result(invoke("test", solution, tests, "--lang", language), "pass", ["tests.py:1"], [])
