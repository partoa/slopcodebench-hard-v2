"""Independent oracles from release/checkpoint_2.md; all runs use the public CLI."""
import pytest

from test_checkpoint_1 import IDENTITY, LANGUAGES, artifacts, generate, result


def run_case(invoke, make_case, language, source, passed, failed=(), flags=(), solution=None):
    tests, path = make_case(source, solution or IDENTITY[language], language)
    generate(invoke, tests, language)
    response = result(invoke("test", path, tests, "--lang", language, *flags),
                      "fail" if failed else "pass", list(passed), list(failed))
    return tests, path, response


@pytest.mark.parametrize("language", LANGUAGES)
def test_dict_keys(language, invoke, make_case):
    """C201: keys retain valid native hashable identity, including mixed key types."""
    value = "{1: 'integer', '1': 'string', None: [3], (2, 'x'): 4, frozenset({7,8}): Decimal('1.25'), Decimal('2.0000000000000000001'): 'decimal'}"
    source = "from decimal import Decimal\nassert solve(" + value + ") == " + value + "\nassert solve({True: 3, 1: 4}) == {1: 4}\nassert solve({(1, (2, 3)): 'nested'}) == {(1, (2, 3)): 'nested'}\n"
    run_case(invoke, make_case, language, source, ["tests.py:2", "tests.py:3", "tests.py:4"])


@pytest.mark.parametrize("language", LANGUAGES)
def test_set_and_frozenset(language, invoke, make_case):
    """C202/C203: unordered membership, empty forms, frozenset keys and negative controls."""
    source = "assert solve({3,1,2}) == {2,3,1}\nassert solve(set()) == set()\nassert solve(frozenset([(1,2), (3,4)])) == frozenset([(3,4), (1,2)])\nassert solve({frozenset({1,2}), frozenset({3})}) == {frozenset({3}), frozenset({2,1})}\nassert solve({1,2}) == {1,3}\nassert solve(frozenset()) != frozenset({0})\n"
    run_case(invoke, make_case, language, source, ["tests.py:1", "tests.py:2", "tests.py:3", "tests.py:4", "tests.py:6"], ["tests.py:5"])


@pytest.mark.parametrize("language", LANGUAGES)
def test_collections(language, invoke, make_case):
    """C204–C206: count, sequence and mapping meaning are independently contrasted."""
    source = "from collections import Counter, deque, defaultdict\nassert solve(Counter('ababa')) == Counter({'a':3,'b':2,'z':0})\nassert solve(Counter({'x':2,'y':-1})) != Counter({'x':2,'y':1})\nassert solve(deque([1,2,3], maxlen=2)) == deque([2,3])\nassert solve(deque([1,2])) == deque([2,1])\nassert solve(defaultdict(int, {1:[2]})) == {1:[2]}\nassert solve(defaultdict(list, {'x':[1]})) == defaultdict(int, {'x':[1]})\nassert solve(Counter([(1,2), (1,2), frozenset({3})])) == Counter({(1,2):2, frozenset({3}):1})\nassert solve(Counter()) == Counter(zero=0)\n"
    run_case(invoke, make_case, language, source, [f"tests.py:{i}" for i in [2,3,4,6,7,8,9]], ["tests.py:5"])


def test_defaultdict_factory(invoke, make_case):
    """C206: a Python argument retains the default factory, not just its current entries."""
    source = "from collections import defaultdict\nassert solve(defaultdict(list, {'old':[1]})) == {'old':[1], 'new':[7]}\n"
    code = "def solve(value):\n    value['new'].append(7)\n    return value\n"
    run_case(invoke, make_case, "python", source, ["tests.py:2"], solution=code)


@pytest.mark.parametrize("language", LANGUAGES)
def test_decimal(language, invoke, make_case):
    """C207: Decimal precision is retained, while nearby unequal values remain unequal."""
    source = "from decimal import Decimal\nassert solve(Decimal('1.000000000000000000001')) == Decimal('1.000000000000000000001')\nassert solve(Decimal('1.000000000000000000001')) == Decimal('1.000000000000000000002')\nassert solve(Decimal('1.00')) == 1\nassert solve(Decimal('1e1001')) == Decimal('1e1001')\nassert not solve(Decimal('0'))\nassert solve(Decimal('-0.25')) != '-0.25'\n"
    run_case(invoke, make_case, language, source, [f"tests.py:{i}" for i in [2,4,5,6,7]], ["tests.py:3"])


@pytest.mark.parametrize("language", LANGUAGES)
def test_nested_containers(language, invoke, make_case):
    """C208: nesting composes container meaning without using serialized ordering."""
    value = "{'s': {(1,2),(3,4)}, 'c': Counter('aa'), 'd': deque([Decimal('2.5'), {None:frozenset({'x'})}])}"
    expected = "{'d': deque([Decimal('2.5'), {None:frozenset({'x'})}]), 's': {(3,4),(1,2)}, 'c': Counter({'a':2,'z':0})}"
    source = "from collections import Counter, deque\nfrom decimal import Decimal\nassert solve(" + value + ") == " + expected + "\nassert solve(" + value + ") == " + expected.replace("2.5", "2.75") + "\n"
    run_case(invoke, make_case, language, source, ["tests.py:3"], ["tests.py:4"])


@pytest.mark.parametrize("language", LANGUAGES)
def test_tolerance_flag(language, invoke, make_case):
    """C209: --tol belongs to test, and invalid generate usage has no tester effects."""
    tests, solution = make_case("assert solve(1.125) == 1.0\n", IDENTITY[language], language)
    generate(invoke, tests, language)
    before = artifacts(tests)
    assert invoke("generate", tests, "--entrypoint", "solve", "--lang", language, "--tol", "0.25").returncode != 0
    assert artifacts(tests) == before
    result(invoke("test", solution, tests, "--lang", language, "--tol", "0.25"), "pass", ["tests.py:1"], [])
    result(invoke("test", solution, tests, "--lang", language, "--tol", "inf"), "pass", ["tests.py:1"], [])
    result(invoke("test", solution, tests, "--lang", language, "--tol", "nonnumeric"), "error", [], ["tests.py:1"])
    assert artifacts(tests) == before


@pytest.mark.parametrize("language", LANGUAGES)
def test_default_tolerance(language, invoke, make_case):
    """C210: default tolerance is inclusive for floating comparisons; integer equality stays exact."""
    source = "assert solve(1.125) == 1.0\nassert solve(1.125) != 1.0\nassert solve(1.0) == 1\nassert solve(1) == 2\n"
    tests, solution = make_case(source, IDENTITY[language], language)
    generate(invoke, tests, language)
    result(invoke("test", solution, tests, "--lang", language), "fail", ["tests.py:2", "tests.py:3"], ["tests.py:1", "tests.py:4"])
    result(invoke("test", solution, tests, "--lang", language, "--tol", "0.125"), "fail", ["tests.py:1", "tests.py:3"], ["tests.py:2", "tests.py:4"])
    result(invoke("test", solution, tests, "--lang", language, "--tol", "0.124"), "fail", ["tests.py:2", "tests.py:3"], ["tests.py:1", "tests.py:4"])


@pytest.mark.parametrize("language", LANGUAGES)
def test_nested_tolerance(language, invoke, make_case):
    """C211: nested values and unordered matching cannot depend on serialization/greedy order."""
    source = "from decimal import Decimal\nfrom collections import Counter\nassert solve({'a':[1.125,Decimal('2.125')], 'b':{1.125,3.0}}) == {'a':[1.0,Decimal('2.0')], 'b':{1.0,3.0}}\nassert solve(Counter(a=2.125)) == Counter(a=2.0)\nassert solve({0.125,-0.125}) == {0.0,0.25}\nassert solve({0.125,-0.125}) == {0.0,0.5}\n"
    run_case(invoke, make_case, language, source, ["tests.py:3", "tests.py:4", "tests.py:5"], ["tests.py:6"], ["--tol", "0.125"])


@pytest.mark.parametrize("language", LANGUAGES)
def test_isclose_overrides(language, invoke, make_case):
    """C212: relative, absolute, omitted defaults and local precedence have contrasting oracles."""
    source = "import math\nfrom math import isclose as near\nassert math.isclose(solve(1000.0), 1001.0, abs_tol=0, rel_tol=0.001)\nassert math.isclose(solve(1.125), 1.0, abs_tol=0.1, rel_tol=0)\nassert math.isclose(solve(1.125), 1.0, abs_tol=0.125, rel_tol=0)\nassert not math.isclose(solve(1.125), 1.0, abs_tol=0.1, rel_tol=0)\nassert near(1.0, solve(1.0000000001))\n"
    run_case(invoke, make_case, language, source, ["tests.py:3", "tests.py:5", "tests.py:6", "tests.py:7"], ["tests.py:4"], ["--tol", "1"])


@pytest.mark.parametrize("language", LANGUAGES)
def test_abs_tolerance(language, invoke, make_case):
    """C213/C214: strict/inclusive thresholds use exactly representable boundary numbers."""
    source = "assert abs(solve(1.25) - 1.0) < 0.25\nassert abs(solve(1.25) - 1.0) <= 0.25\nassert abs(1.0 - solve(1.125)) < 0.25\nassert abs(solve(1.5) - 1.0) <= 0.25\n"
    run_case(invoke, make_case, language, source, ["tests.py:2", "tests.py:3"], ["tests.py:1", "tests.py:4"], ["--tol", "10"])


@pytest.mark.parametrize("language", LANGUAGES)
def test_decimal_tolerance(language, invoke, make_case):
    """C215: decimal differences retain precision in default and per-assert tolerance."""
    source = "import math\nfrom decimal import Decimal\nassert solve(Decimal('1.00000000000000000001')) == Decimal('1')\nassert math.isclose(solve(Decimal('1.00000000000000000001')), Decimal('1'), abs_tol=Decimal('1e-20'), rel_tol=0)\nassert abs(solve(Decimal('1.00000000000000000001')) - Decimal('1')) < Decimal('1e-20')\nassert abs(solve(Decimal('1.00000000000000000001')) - Decimal('1')) <= Decimal('1e-20')\nassert solve(Decimal('1.25')) == 1.25\n"
    run_case(invoke, make_case, language, source, ["tests.py:3", "tests.py:4", "tests.py:6", "tests.py:7"], ["tests.py:5"], ["--tol", "1e-19"])


EXCEPTIONS = {
    "python": "class Smaller(ValueError):\n    pass\ndef solve(kind):\n    if kind == 'value':\n        raise ValueError('bad code 42')\n    if kind == 'type':\n        raise TypeError('bad code 42')\n    if kind == 'sub':\n        raise Smaller('bad code 42')\n    return 0\n",
    "javascript": "class ValueError extends Error {} class Smaller extends ValueError {} function solve(kind) { if(kind === 'value') throw new ValueError('bad code 42'); if(kind === 'type') throw new TypeError('bad code 42'); if(kind === 'sub') throw new Smaller('bad code 42'); return 0; }",
    "typescript": "class ValueError extends Error {} class Smaller extends ValueError {} function solve(kind: string): number { if(kind === 'value') throw new ValueError('bad code 42'); if(kind === 'type') throw new TypeError('bad code 42'); if(kind === 'sub') throw new Smaller('bad code 42'); return 0; }",
}


@pytest.mark.parametrize("language", LANGUAGES)
def test_typed_raises(language, invoke, make_case):
    """C216: expected subtype, wrong type and no exception, one ID per block."""
    source = "".join("try:\n    solve('" + kind + "')\n    assert False\nexcept ValueError:\n    pass\n" for kind in ["value", "type", "return", "sub"])
    run_case(invoke, make_case, language, source, ["tests.py:1", "tests.py:16"], ["tests.py:6", "tests.py:11"], solution=EXCEPTIONS[language])


@pytest.mark.parametrize("language", LANGUAGES)
def test_message_matching(language, invoke, make_case):
    """C217/C218: substring and Python regex semantics, including a named group and flags."""
    rules = ['"bad" in str(e)', '"BAD" in str(e)', 're.search(r"^bad code \\d+$", str(e))',
             're.search(r"^GOOD", str(e))', 're.search(r"(?P<word>bad) code (?P<num>\\d+)", str(e))',
             're.search(r"^BAD CODE \\d+$", str(e), re.IGNORECASE)']
    source = "import re\n" + "".join("try:\n    solve('value')\n    assert False\nexcept ValueError as e:\n    assert " + rule + "\n" for rule in rules)
    run_case(invoke, make_case, language, source, ["tests.py:2", "tests.py:12", "tests.py:22", "tests.py:27"], ["tests.py:7", "tests.py:17"], solution=EXCEPTIONS[language])


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize("invalid", ["assert solve({[1]: 2}) == {}\n", "assert solve(set([[1]])) == set()\n", "import re\ntry:\n    solve('value')\n    assert False\nexcept ValueError as e:\n    assert re.search('(', str(e))\n"])
def test_new_invalid_forms_preserve_artifacts(language, invalid, invoke, make_case):
    """Inherited R06/R13 and C201/C218: invalid hashability or regex never publishes a tester."""
    tests, solution = make_case("assert solve(1) == 1\n", IDENTITY[language], language)
    generate(invoke, tests, language)
    before = artifacts(tests)
    (tests / "tests.py").write_text(invalid)
    assert invoke("generate", tests, "--entrypoint", "solve", "--lang", language).returncode != 0
    assert artifacts(tests) == before
    result(invoke("test", solution, tests, "--lang", language), "error", [], [])


@pytest.mark.parametrize("language", LANGUAGES)
def test_native_tolerance_semantics(language, invoke, make_case):
    """C212–C214: independent native-Python contrasts from the bounded fresh-helper review."""
    source = "import math\nassert abs(solve(0) - 0.1) < 0.2\nassert math.isclose(solve(1), 0.3, abs_tol=5e-17, rel_tol=0)\nassert abs(solve(2) - 1e309) <= 0.0\nassert math.isclose(solve(2), 1e309, abs_tol=0, rel_tol=0)\nassert solve(2) == 1e309\nassert abs(solve(3) - 0) <= 0.1\n"
    code = {"python": "def solve(x):\n    return [0.3, 0.1 + 0.2, float('inf'), 0.1][x]\n",
            "javascript": "function solve(x) { return [0.3, 0.1 + 0.2, Infinity, 0.1][x]; }",
            "typescript": "function solve(x: number): number { return [0.3, 0.1 + 0.2, Infinity, 0.1][x]; }"}
    run_case(invoke, make_case, language, source, ["tests.py:2", "tests.py:5", "tests.py:6", "tests.py:7"], ["tests.py:3", "tests.py:4"], solution=code[language])


def test_runner_inspection_cannot_manufacture_expected_exception(invoke, make_case):
    """C216/C217: only a solution invocation exception can satisfy a raise expectation."""
    code = "class TruthBomb(list):\n    def __bool__(self):\n        raise ValueError('bad')\ndef solve(raises):\n    if raises:\n        raise ValueError('bad')\n    return TruthBomb()\n"
    source = "try:\n    solve(False)\n    assert False\nexcept ValueError as e:\n    assert 'bad' in str(e)\ntry:\n    solve(True)\n    assert False\nexcept ValueError as e:\n    assert 'bad' in str(e)\nassert solve(False) == []\nassert solve(False)\n"
    run_case(invoke, make_case, "python", source, ["tests.py:6", "tests.py:11"], ["tests.py:1", "tests.py:12"], solution=code)
