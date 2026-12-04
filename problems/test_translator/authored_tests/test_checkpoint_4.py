"""Released loop/ID oracles, independent primitive values, and lifecycle contrasts."""
import pytest

from test_checkpoint_1 import IDENTITY, LANGUAGES, artifacts, generate, result

ADD = {
    'python': 'def solve(a,b):\n    return a+b\n',
    'javascript': 'function solve(a,b) { return a+b; }',
    'typescript': 'function solve(a: number,b: number): number { return a+b; }',
}


def loop_run(invoke, make_case, language, source, passed, failed=(), solution=None, entrypoint='solve', flags=()):
    tests, path = make_case(source, solution or IDENTITY[language], language)
    generate(invoke, tests, language, entrypoint=entrypoint)
    before = artifacts(tests)
    response = result(invoke('test', path, tests, '--lang', language, *flags),
                      'fail' if failed else 'pass', list(passed), list(failed))
    assert artifacts(tests) == before
    return tests, path, response


@pytest.mark.parametrize('language', LANGUAGES)
def test_basic_for_loop(language, invoke, make_case):
    """C401/C402/C415/C416/C418: exact released starred-args example and IDs."""
    source = 'cases = [((1,2),3), ((2,3),5)]\nfor args, exp in cases:\n    assert add(*args) == exp\n'
    loop_run(invoke, make_case, language, source, ['tests.py:2','tests.py:3:0','tests.py:3:1'],
             solution=ADD[language].replace('solve','add'), entrypoint='add')


@pytest.mark.parametrize('language', LANGUAGES)
def test_body_failure_does_not_fail_nonempty_loop(language, invoke, make_case):
    """C403: loop iteration and body assertion success are independent dimensions."""
    source = 'for x in [1,2]:\n    assert solve(x) == 1\n'
    loop_run(invoke, make_case, language, source, ['tests.py:1','tests.py:2:0'], ['tests.py:2:1'])


@pytest.mark.parametrize('language', LANGUAGES)
@pytest.mark.parametrize('header', ['for x in []:', 'for x in range(0):', "for x in '':", 'while False:'])
def test_zero_iterations(language, header, invoke, make_case):
    """C404/C407/C408: exact loop-only fail, exit 1 and no body assertion IDs."""
    source = header + '\n    assert solve(0) == 0\n'
    loop_run(invoke, make_case, language, source, [], ['tests.py:1'])


@pytest.mark.parametrize('language', LANGUAGES)
@pytest.mark.parametrize('header', ['for x in 3:', 'for x in missing:', "for x in range('bad'):", 'while missing:'])
def test_loop_evaluation_failure(language, header, invoke, make_case):
    """C405: a primitive loop-evaluation failure is a failed loop, not lost discovery."""
    loop_run(invoke, make_case, language, header+'\n    assert solve(0) == 0\n', [], ['tests.py:1'])


PATTERNS = [
    ('for a,b in [(1,2),(3,4)]:\n    assert solve(a,b) == a+b\n', 1, 2),
    ('cases = [(1,2,3),(4,5,9)]\nfor _, (a,b,exp) in enumerate(cases):\n    assert solve(a,b) == exp\n', 2, 3),
    ('cases = [(1,2,3),(4,5,9)]\nfor i in range(len(cases)):\n    a,b,exp = cases[i]\n    assert solve(a,b) == exp\n', 2, 4),
    ('cases = [(1,2),(3,4)]\ni = 0\nwhile i < len(cases):\n    a,b = cases[i]\n    assert solve(a,b) == a+b\n    i += 1\n', 3, 5),
    ('cases = enumerate(zip([1,3],[2,4]))\nfor i, (a,b) in cases:\n    assert solve(a,b) == a+b\n', 2, 3),
]


@pytest.mark.parametrize('language', LANGUAGES)
@pytest.mark.parametrize('source,loop_line,body_line', PATTERNS)
def test_iteration_patterns(language, source, loop_line, body_line, invoke, make_case):
    """C409–C412: released for/enumerate/index/while patterns plus composed primitive iterators."""
    loop_run(invoke, make_case, language, source,
             [f'tests.py:{loop_line}', f'tests.py:{body_line}:0', f'tests.py:{body_line}:1'], solution=ADD[language])


@pytest.mark.parametrize('language', LANGUAGES)
def test_nested_loops(language, invoke, make_case):
    """C413: each inner occurrence has its own outcome; an empty one has no body IDs.

    Colon nesting is the documented implementation policy; cardinality/source origin
    and unique iteration outcomes are the explicit released constraints.
    """
    source = 'outer_cases = [[1,2],[]]\nfor case in outer_cases:\n    for x in case:\n        assert solve(x) > 0\n'
    loop_run(invoke, make_case, language, source,
             ['tests.py:2','tests.py:3:0','tests.py:4:0:0','tests.py:4:0:1'], ['tests.py:3:1'])


@pytest.mark.parametrize('language', LANGUAGES)
def test_nested_while_loops(language, invoke, make_case):
    """Iteration state is local to each nested occurrence and survives increments."""
    source = 'i=0\nwhile i<2:\n    j=0\n    while j<2:\n        assert solve(i+j) == i+j\n        j+=1\n    i+=1\n'
    loop_run(invoke, make_case, language, source,
             ['tests.py:2','tests.py:4:0','tests.py:5:0:0','tests.py:5:0:1','tests.py:4:1','tests.py:5:1:0','tests.py:5:1:1'])


@pytest.mark.parametrize('language', LANGUAGES)
def test_multiple_body_assertions(language, invoke, make_case):
    """C417: distinct body assertions preserve iteration order and independent IDs."""
    source = 'for x in [1,2]:\n    assert solve(x) == x\n    assert solve(x+1) > x\n'
    loop_run(invoke, make_case, language, source,
             ['tests.py:1','tests.py:2:0','tests.py:3:0','tests.py:2:1','tests.py:3:1'])


@pytest.mark.parametrize('language', LANGUAGES)
def test_iteration_execution_order(language, invoke, make_case):
    """A counter is a temporal oracle against sorting expanded cases by source line."""
    source = 'for i in range(2):\n    assert solve(0) == i*2+1\n    assert solve(0) == i*2+2\n'
    codes = {'python': 'counter=0\ndef solve(x):\n    global counter\n    counter+=1\n    return counter\n',
             'javascript': 'let counter=0; function solve(x) { return ++counter; }',
             'typescript': 'let counter=0; function solve(x: number): number { return ++counter; }'}
    loop_run(invoke, make_case, language, source,
             ['tests.py:1','tests.py:2:0','tests.py:3:0','tests.py:2:1','tests.py:3:1'], solution=codes[language])


@pytest.mark.parametrize('language', LANGUAGES)
def test_loop_body_traceability(language, invoke, make_case):
    """C406: raw streams witness exactly one invocation for every expanded assertion."""
    source = "# expect_stdout: 'call\\ncall\\n'\nfor x in [1,2]:\n    # expect_stdout: 'call\\n'\n    assert solve(x) == x\n"
    codes = {'python': "def solve(x):\n    print('call')\n    return x\n",
             'javascript': "function solve(x) { console.log('call'); return x; }",
             'typescript': "function solve(x: number): number { console.log('call'); return x; }"}
    loop_run(invoke, make_case, language, source, ['tests.py:2','tests.py:4:0','tests.py:4:1'], solution=codes[language])


@pytest.mark.parametrize('language', LANGUAGES)
@pytest.mark.parametrize('source', [
    'for x in [1,2]:\n    assert solve(x) == solve(x)\n',
    'for a in [1,2]:\n    for b in [3,4]:\n        assert solve(a,b) == solve(b,a)\n',
    'for x in [1]:\n    import os\n    assert solve(x) == x\n',
    'for x in helper():\n    assert solve(x) == x\n',
])
def test_loop_traceability_rejection(language, source, invoke, make_case):
    """C414/C303/R06: parameterization does not authorize extra calls or imports."""
    tests, path = make_case('assert solve(1) == 1\n', IDENTITY[language], language)
    generate(invoke, tests, language)
    before = artifacts(tests)
    (tests/'tests.py').write_text(source)
    assert invoke('generate', tests, '--entrypoint','solve','--lang',language).returncode != 0
    assert artifacts(tests) == before
    result(invoke('test', path, tests, '--lang',language), 'error', [], [])


@pytest.mark.parametrize('language', LANGUAGES)
def test_fixture_binding_snapshots(language, invoke, make_case):
    """Later iteration and assignment state cannot rewrite earlier case expectations."""
    source = 'cases = range(2)\nfor x in cases:\n    expected = x\n    assert solve(x) == expected\n    assert solve(x) == list(cases)[x]\nexpected=99\nassert solve(3) == 3\n'
    loop_run(invoke, make_case, language, source,
             ['tests.py:2','tests.py:4:0','tests.py:5:0','tests.py:4:1','tests.py:5:1','tests.py:7'])


@pytest.mark.parametrize('language', LANGUAGES)
def test_shared_starred_arguments(language, invoke, make_case):
    """One starred call preserves shared objects across its two positional arguments."""
    source = 'shared=[]\nargs=(shared,shared)\nfor _ in [0]:\n    assert solve(*args) == [1]\n'
    codes = {'python': 'def solve(a,b):\n    a.append(1)\n    return b\n',
             'javascript': 'function solve(a,b) { a.push(1); return b; }',
             'typescript': 'function solve(a: number[],b: number[]): number[] { a.push(1); return b; }'}
    loop_run(invoke, make_case, language, source, ['tests.py:3','tests.py:4:0'], solution=codes[language])


@pytest.mark.parametrize('language', LANGUAGES)
def test_fixture_target_patterns(language, invoke, make_case):
    """Nested/starred targets and container iteration preserve assigned primitive values."""
    source = "pairs={'a':1,'b':2}\nfor key,value in pairs.items():\n    assert solve([key,value]) == [key,value]\nfor first,*rest in [(1,2,3),(4,5,6)]:\n    assert solve([first,rest]) == [first,rest]\n"
    loop_run(invoke, make_case, language, source,
             ['tests.py:2','tests.py:3:0','tests.py:3:1','tests.py:4','tests.py:5:0','tests.py:5:1'])


@pytest.mark.parametrize('language', LANGUAGES)
def test_function_scoped_loops(language, invoke, make_case):
    """Inherited uncalled/nested def discovery composes with new fixture scopes."""
    source = 'cases=[1,2]\ndef untouched():\n    for x in cases:\n        assert solve(x) == x\ndef outer():\n    cases=[3]\n    def inner():\n        for x in cases:\n            assert solve(x) == x\n'
    loop_run(invoke, make_case, language, source,
             ['tests.py:3','tests.py:4:0','tests.py:4:1','tests.py:8','tests.py:9:0'])


@pytest.mark.parametrize('language', LANGUAGES)
def test_same_line_loop_ids(language, invoke, make_case):
    """Owned suffix-composition policy preserves old same-line origin disambiguation."""
    source = 'for x in [1,2]:\n    assert solve(x)==x; assert solve(x)>0\nfor x in [3]: assert solve(x)==x\n'
    loop_run(invoke, make_case, language, source,
             ['tests.py:1','tests.py:2#0:0','tests.py:2#1:0','tests.py:2#0:1','tests.py:2#1:1','tests.py:3#0','tests.py:3#1:0'])


@pytest.mark.parametrize('language', LANGUAGES)
def test_break_continue_parameterization(language, invoke, make_case):
    """Native primitive control flow preserves original iteration indices and skipped bodies."""
    source = 'for x in range(4):\n    if x==0:\n        continue\n    assert solve(x)==x\n    if x==2:\n        break\nelse:\n    assert solve(99)==99\n'
    loop_run(invoke, make_case, language, source, ['tests.py:1','tests.py:4:1','tests.py:4:2'])


@pytest.mark.parametrize('language', LANGUAGES)
def test_loop_only_does_not_resolve_callable(language, invoke, make_case):
    """No body invocation is required to evaluate an empty loop's own criterion."""
    loop_run(invoke, make_case, language, 'for x in []:\n    assert solve(x)\n', [], ['tests.py:1'], solution='\n')


def test_nonterminating_parameterization_is_bounded(invoke, make_case):
    """Operational bound, not a released numeric threshold: discovery must terminate."""
    loop_run(invoke, make_case, 'python', 'i=0\nwhile True:\n    i+=1\n', [], ['tests.py:2'])


@pytest.mark.parametrize('language', LANGUAGES)
@pytest.mark.parametrize('existing', [False,True])
def test_top_level_fixture_assignment(language, existing, invoke, make_case):
    """C418: the old assignment-rejection input is now a required positive case."""
    tests, path = make_case('value = 1\nassert solve(value) == 1\n', IDENTITY[language], language)
    if existing:
        for extension in ('py','js','ts'):
            (tests/('tester.'+extension)).write_text('old sentinel')
    generate(invoke, tests, language)
    result(invoke('test', path, tests, '--lang',language), 'pass', ['tests.py:2'], [])


@pytest.mark.parametrize('language', LANGUAGES)
def test_mutating_prefix_and_argument_order(language, invoke, make_case):
    """Independent helper finding: completed prefix operations must not be replayed.

    The argument-side mutation control preserves post-argument binding state.
    """
    source = 'values=[1,2]\nfor x in [0]:\n    assert values.pop() + solve(x) == 2\nassert solve(len(values)) == 1\nvalues=[2,3]\nfor x in [0]:\n    assert solve(values.pop()) == len(values)+2\nvalues=[1,2]\nfor x in [0]:\n    assert values.pop() + solve(x) == 3\n'
    loop_run(invoke, make_case, language, source,
             ['tests.py:2','tests.py:3:0','tests.py:4','tests.py:6','tests.py:7:0','tests.py:9'], ['tests.py:10:0'])


@pytest.mark.parametrize('language', LANGUAGES)
def test_loop_import_alias_scope(language, invoke, make_case):
    """Loop blocks share their enclosing scope; primitive import aliases survive an iteration."""
    source = 'for x in [1]:\n    from math import isclose as near\n    assert near(solve(x), 1)\nassert near(solve(1), 1)\n'
    loop_run(invoke, make_case, language, source, ['tests.py:1','tests.py:3:0','tests.py:4'])


@pytest.mark.parametrize('language', LANGUAGES)
def test_loop_partial_progress_after_process_death(language, invoke, make_case):
    """R11/R12 with new loop observations: retain the reached loop, fail all unexecuted bodies."""
    source = 'for x in [1,2]:\n    assert solve(x)==x\nassert solve(3)==3\n'
    codes = {'python': 'import os\ndef solve(x):\n    os._exit(3)\n',
             'javascript': 'function solve(x) { process.exit(3); }',
             'typescript': 'function solve(x: number): never { process.exit(3); }'}
    tests, path = make_case(source, codes[language], language)
    generate(invoke, tests, language)
    result(invoke('test',path,tests,'--lang',language), 'error', ['tests.py:1'],
           ['tests.py:2:0','tests.py:2:1','tests.py:3'])


@pytest.mark.parametrize('language', LANGUAGES)
def test_trace_instrumentation_preserves_fixture_names(language, invoke, make_case):
    """Internal instrumentation names cannot change valid fixture short-circuit behavior."""
    source = '_record_prefix=0\n_record_prefix_=0\nfor x in [1]:\n    assert _record_prefix or _record_prefix_ or solve(x)\n'
    loop_run(invoke, make_case, language, source, ['tests.py:3','tests.py:4:0'])
