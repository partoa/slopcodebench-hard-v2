"""Current-spec oracles for primitive expressions with exactly one invocation."""
import pytest

from test_checkpoint_1 import IDENTITY, LANGUAGES, artifacts, generate, result
from test_checkpoint_2 import run_case


@pytest.mark.parametrize("language", LANGUAGES)
def test_released_examples(language, invoke, make_case):
    """C308–C310: the three explicit examples plus nearby failing values."""
    source = "assert 3 == solve(1,2)\nassert 3 == solve(2,2)\nassert solve(1,2) in [1,2,3]\nassert solve(2,2) in [1,2,3]\nassert sorted(solve([3,1,2])) == [1,2,3]\nassert sorted(solve([3,1,4])) == [1,2,3]\nassert 3 in solve([1,3])\nassert 3 not in solve([1,2])\n"
    codes = {"python": "def solve(*args):\n    return args[0] + args[1] if len(args) == 2 else args[0]\n",
             "javascript": "function solve(...args) { return args.length === 2 ? args[0] + args[1] : args[0]; }",
             "typescript": "function solve(...args: any[]): any { return args.length === 2 ? args[0] + args[1] : args[0]; }"}
    run_case(invoke, make_case, language, source, [f"tests.py:{i}" for i in [1,3,5,7,8]], [f"tests.py:{i}" for i in [2,4,6]], solution=codes[language])


@pytest.mark.parametrize("language", LANGUAGES)
def test_numeric_primitives(language, invoke, make_case):
    """C304: arithmetic, bit operations, ordering and builtin number operations."""
    source = "\n".join([
        "assert (solve(2) + 1) * 2 == 6", "assert solve(7) // 2 == 3", "assert solve(7) % 2 == 1",
        "assert solve(2) ** 3 == 8", "assert -solve(-2) == 2", "assert ~solve(0) == -1",
        "assert (solve(3) << 2) | 1 == 13", "assert solve(8) >> 2 == 2",
        "assert solve(6) & 3 == 2", "assert solve(6) ^ 3 == 5", "assert solve(3) / 2 == 1.5",
        "assert round(solve(1.25), 1) == 1.2", "assert int(solve('12')) == 12",
        "assert divmod(solve(7), 3) == (2,1)", "assert 0 < solve(1) <= 1", "assert solve(1) > 0",
        "assert solve(1) < 0", "assert abs(solve(-2)) == 3"]) + "\n"
    run_case(invoke, make_case, language, source, [f"tests.py:{i}" for i in range(1,17)], ["tests.py:17", "tests.py:18"])


@pytest.mark.parametrize("language", LANGUAGES)
def test_string_primitives(language, invoke, make_case):
    """C305: operations use Python source semantics on transported strings."""
    source = "\n".join([
        "assert solve('abcd')[1:3] == 'bc'", "assert solve('ab') + 'cd' == 'abcd'",
        "assert solve('x') * 3 == 'xxx'", "assert solve('AbC').lower() == 'abc'",
        "assert solve(' abc ').strip().upper() == 'ABC'", "assert solve('abc').startswith('ab')",
        "assert solve('a,b').split(',') == ['a','b']", "assert '-'.join(solve(['a','b'])) == 'a-b'",
        "assert solve('abab').count('ab') == 2", "assert solve('abc').replace('b','x') == 'axc'",
        "assert f'answer={solve(3):02d}' == 'answer=03'", "assert 'bc' in solve('abcd')",
        "assert solve('abc')[::-1] == 'cba'", "assert solve('ABC').islower()"]) + "\n"
    run_case(invoke, make_case, language, source, [f"tests.py:{i}" for i in range(1,14)], ["tests.py:14"])


@pytest.mark.parametrize("language", LANGUAGES)
def test_container_primitives(language, invoke, make_case):
    """C306: operators, aggregate helpers, primitive methods and nested values."""
    source = "\n".join([
        "assert len(solve([1,2])) == 2", "assert sum(solve([1,2,3])) == 6",
        "assert min(solve([3,1,2])) == 1", "assert max(solve([3,1,2])) == 3",
        "assert sorted(solve([1,3,2]), reverse=True) == [3,2,1]",
        "assert solve([1,2])[::-1] == [2,1]", "assert solve([1]) + [2] == [1,2]",
        "assert [solve(1)] * 2 == [1,1]", "assert solve({'x':[1,2]})['x'][1] == 2",
        "assert solve({'x':3}).get('x') == 3", "assert sorted(solve({'b':2,'a':1}).keys()) == ['a','b']",
        "assert set(solve([3,1,3])) == {1,3}", "assert solve({1,2}) | {2,3} == {1,2,3}",
        "assert solve({1,2}).intersection({2,3}) == {2}", "assert list(reversed(solve([1,2]))) == [2,1]",
        "assert all(solve([1,2]))", "assert not any(solve([0,False]))",
        "assert solve([1,2]).count(1) == 2", "assert 3 in solve([1,2])"]) + "\n"
    run_case(invoke, make_case, language, source, [f"tests.py:{i}" for i in range(1,18)], ["tests.py:18", "tests.py:19"])


@pytest.mark.parametrize("language", LANGUAGES)
def test_nested_traceability(language, invoke, make_case):
    """C307: primitive argument/expected construction, composition and tolerance coexist."""
    source = "import math\nfrom collections import Counter, deque\nfrom decimal import Decimal\n" + "\n".join([
        "assert sorted(solve([3,1,2]))[0] + 2 == 3", "assert solve(1 + 2 * 3) == 7",
        "assert solve(' AB '.strip().lower()) == 'ab'", "assert solve(list(range(3))) == [0,1,2]",
        "assert solve([1]+[2]) == sorted([2,1])", "assert list(map(abs, solve([-1,2]))) == [1,2]",
        "assert [x + 1 for x in solve([1,2])] == [2,3]", "assert all(x > 0 for x in solve([1,2]))",
        "assert {x:x*x for x in solve([1,2])} == {1:1,2:4}",
        "assert sorted(Counter(solve('ababa')).items()) == [('a',3),('b',2)]",
        "assert list(deque(solve([1,2]))) == [1,2]", "assert Decimal('2') + solve(Decimal('1.25')) == Decimal('3.25')",
        "assert math.isclose(solve(1.125) + 1, 2, abs_tol=0.125, rel_tol=0)",
        "assert 1.0 == solve(1.125)", "assert sorted(solve([2.125,1.125])) == [1.0,2.0]",
        "assert all(x == 1.0 for x in solve([1.125]))"]) + "\n"
    run_case(invoke, make_case, language, source, [f"tests.py:{i}" for i in range(4,20)], flags=["--tol", "0.125"])


@pytest.mark.parametrize("language", LANGUAGES)
def test_single_invocation(language, invoke, make_case):
    """C301/C307: exact stream expectation distinguishes result reuse from repeated calls."""
    expressions = ["0 < solve(1) < 2", "False or solve(1)", "True and solve(1)",
                   "[solve(1)] * 3 == [1,1,1]", "solve(1) if True else 0",
                   "all(x > 0 for x in solve([1,2]))", "bool(solve(1)) and 2 > 1"]
    source = "".join("# expect_stdout: 'called\\n'\nassert " + expression + "\n" for expression in expressions)
    codes = {"python": "def solve(value):\n    print('called')\n    return value\n",
             "javascript": "function solve(value) { console.log('called'); return value; }",
             "typescript": "function solve(value: any): any { console.log('called'); return value; }"}
    run_case(invoke, make_case, language, source, [f"tests.py:{i}" for i in range(2,15,2)], solution=codes[language])


PROHIBITED = ["solve(1) == solve(1)", "solve(1) or solve(2)", "solve(solve(1)) == 1",
              "(solve(1) if True else solve(2)) == 1", "helper(solve(1)) == 1",
              "solve(helper(1)) == 1", "other(1) == 1", "True or solve(1)",
              "False and solve(1)", "[solve(x) for x in [1,2]] == [1,2]",
              "all(solve(x) for x in [1,2])", "list(map(solve, [1,2])) == [1,2]",
              "len([1]) == 1"]


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize("expression", PROHIBITED)
def test_prohibited_calls(language, expression, invoke, make_case):
    """C301–C303: closed unsupported cases preserve all artifacts and report discovery failure."""
    tests, solution = make_case("assert solve(1) == 1\n", IDENTITY[language], language)
    generate(invoke, tests, language)
    before = artifacts(tests)
    (tests / "tests.py").write_text("assert " + expression + "\n")
    assert invoke("generate", tests, "--entrypoint", "solve", "--lang", language).returncode != 0
    assert artifacts(tests) == before
    result(invoke("test", solution, tests, "--lang", language), "error", [], [])
    assert artifacts(tests) == before


@pytest.mark.parametrize("language", LANGUAGES)
def test_primitive_failure_is_not_solution_failure(language, invoke, make_case):
    """Explicit primitive operations may raise; ordinary assertions fail and raises inspect the source operation."""
    source = "assert int(solve('bad')) == 1\ntry:\n    int(solve('bad'))\n    assert False\nexcept ValueError as e:\n    assert 'invalid literal' in str(e)\ntry:\n    int(solve('1'))\n    assert False\nexcept ValueError:\n    pass\nassert solve([1])[3] == 1\n"
    run_case(invoke, make_case, language, source, ["tests.py:2"], ["tests.py:1", "tests.py:7", "tests.py:12"])


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize("entrypoint", ["len", "Counter"])
def test_entrypoint_primitive_name_priority(language, entrypoint, invoke, make_case):
    """Classification priority follows the selected callable rather than builtin spelling."""
    code = IDENTITY[language].replace("solve", entrypoint)
    tests, solution = make_case("assert " + entrypoint + "(3) == 3\n", code, language)
    generate(invoke, tests, language, entrypoint=entrypoint)
    result(invoke("test", solution, tests, "--lang", language), "pass", ["tests.py:1"], [])
    result(invoke("test", solution, tests, "--lang", language, "--tol", "nonnumeric"), "error", [], ["tests.py:1"])
    extension = {"python": "py", "javascript": "js", "typescript": "ts"}[language]
    (tests / ("tester." + extension)).unlink()
    result(invoke("test", solution, tests, "--lang", language), "error", [], ["tests.py:1"])


@pytest.mark.parametrize("language", LANGUAGES)
def test_entrypoint_callback_cannot_hide_second_invocation(language, invoke, make_case):
    """Helper review C301/C302: selecting a builtin name also protects callback references."""
    tests, solution = make_case("assert abs(1) == 1\n", IDENTITY[language].replace('solve', 'abs'), language)
    generate(invoke, tests, language, entrypoint='abs')
    before = artifacts(tests)
    (tests / 'tests.py').write_text("assert abs(-1) == list(map(abs, [-1]))[0]\n")
    assert invoke('generate', tests, '--entrypoint', 'abs', '--lang', language).returncode != 0
    assert artifacts(tests) == before
    result(invoke('test', solution, tests, '--lang', language), 'error', [], [])


@pytest.mark.parametrize("language", LANGUAGES)
def test_argument_repetition_retains_shared_containers(language, invoke, make_case):
    """Helper review C306/C307: repetition shares a list; two independently constructed lists do not."""
    source = "assert solve([[]] * 2) == [1]\nassert solve([[],[]]) == [1]\nassert solve([[],[]]) == []\n"
    codes = {"python": "def solve(items):\n    items[0].append(1)\n    return items[1]\n",
             "javascript": "function solve(items) { items[0].push(1); return items[1]; }",
             "typescript": "function solve(items: number[][]): number[] { items[0].push(1); return items[1]; }"}
    run_case(invoke, make_case, language, source, ["tests.py:1", "tests.py:3"], ["tests.py:2"], solution=codes[language])


@pytest.mark.parametrize("language", LANGUAGES)
def test_observed_references_preserve_primitive_mutation(language, invoke, make_case):
    """Shared graph meaning survives both transport directions, independently of structural equality."""
    source = "assert [x.append(1) or len(x) for x in solve([[]] * 2)] == [1,2]\nassert [x.append(1) or len(x) for x in solve([[],[]])] == [1,1]\nassert solve([{'x':[]}] * 2)[0] is not None\n"
    run_case(invoke, make_case, language, source, ["tests.py:1", "tests.py:2", "tests.py:3"])
