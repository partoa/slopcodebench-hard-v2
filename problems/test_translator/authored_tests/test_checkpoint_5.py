"""Checkpoint 5 oracles derived from the current release before implementation."""
import pytest

from test_checkpoint_1 import IDENTITY, LANGUAGES, artifacts, generate, result
from test_checkpoint_4 import loop_run

BUMP = {
    'python': 'def solve(a, x=1):\n    a.append(x)\n    return a\n',
    'javascript': 'function solve(a, x=1) { a.push(x); return a; }',
    'typescript': 'function solve(a: number[], x: number=1): number[] { a.push(x); return a; }',
}
SORT = {
    'python': 'def solve(a):\n    a.sort()\n',
    'javascript': 'function solve(a) { a.sort((a,b)=>a-b); }',
    'typescript': 'function solve(a: number[]): void { a.sort((a,b)=>a-b); }',
}


@pytest.mark.parametrize('language', LANGUAGES)
def test_mutation_sort_and_negative(language, invoke, make_case):
    """C501/C506: explicit release example observes mutation; no-op is contrary control."""
    source = 'a = [2,0,2,1,1,0]\nsolve(a)\nassert a == [0,0,1,1,2,2]\n'
    tests, path, _ = loop_run(invoke, make_case, language, source, ['tests.py:3'], solution=SORT[language])
    path.write_text(IDENTITY[language])
    result(invoke('test', path, tests, '--lang', language), 'fail', [], ['tests.py:3'])


@pytest.mark.parametrize('language', LANGUAGES)
@pytest.mark.parametrize('source,ids', [
    ('r = solve(7)\nassert r == 7\n', ['tests.py:2']),
    ('r: int = solve(7)\nassert r == 7\n', ['tests.py:2']),
    ('a = [3,1]\nsolve(a)\n# ordinary comment\n\nassert len(a) == 2\n', ['tests.py:5']),
])
def test_mutation_statement_and_assignment(language, source, ids, invoke, make_case):
    """C501/C502/C504: assignment result references, annotations and comment adjacency."""
    loop_run(invoke, make_case, language, source, ids, solution=IDENTITY[language])


@pytest.mark.parametrize('language', LANGUAGES)
def test_mutation_single_invocation(language, invoke, make_case):
    """C507: a counter exposes accidental invocation once per grouped assert."""
    code = ('calls=0\ndef solve(a):\n    global calls\n    calls+=1\n    a.append(calls)\n'
            if language == 'python' else 'let calls=0; function solve(a) { a.push(++calls); }')
    source = 'a=[]\nsolve(a)\nassert a == [1]\nassert len(a) == 1\nassert a[0] == 1\n'
    loop_run(invoke, make_case, language, source, ['tests.py:3','tests.py:4','tests.py:5'], solution=code)


@pytest.mark.parametrize('language', LANGUAGES)
def test_mutation_sequential_state(language, invoke, make_case):
    """C508: actual shared state, intervening primitive mutation, rebinding and return alias."""
    source = ('a=[]\nsolve(a)\nassert a==[1]\n'
              'a.append(3)\nr=solve(a,2)\nassert a==[1,3,2]\nassert r is a\n'
              'solve(a,4)\nassert a==[1,3,2,4]\na=[]\nsolve(a,9)\nassert a==[9]\n')
    loop_run(invoke, make_case, language, source, [f'tests.py:{i}' for i in [3,6,7,9,12]], solution=BUMP[language])


@pytest.mark.parametrize('language', LANGUAGES)
def test_mutation_aliases_and_shared_arguments(language, invoke, make_case):
    """D09: nested aliases and argument identity survive the runtime boundary."""
    code = ('def solve(a,b):\n    assert a is b[0]\n    a.append(7)\n    return b\n'
            if language == 'python' else 'function solve(a,b) { if (a!==b[0]) throw Error(); a.push(7); return b; }')
    source = 'a=[]\nb=[a]\nr=solve(a,b)\nassert a==[7]\nassert r[0] is a\nassert b==[[7]]\n'
    loop_run(invoke, make_case, language, source, ['tests.py:4','tests.py:5','tests.py:6'], solution=code)


@pytest.mark.parametrize('language', LANGUAGES)
def test_mutation_primitive_assert_effects(language, invoke, make_case):
    """D09: grouped primitive assertions share post-call state and source order."""
    source = 'a=[]\nsolve(a,2)\nassert a.pop()==2\nassert a==[]\nsolve(a,3)\nassert a==[3]\n'
    loop_run(invoke, make_case, language, source, ['tests.py:3','tests.py:4','tests.py:6'], solution=BUMP[language])


@pytest.mark.parametrize('language', LANGUAGES)
def test_mutation_loops_keep_outer_state(language, invoke, make_case):
    """C508: exact inherited loop IDs with accumulated outer fixture mutation."""
    source='a=[]\nfor i in range(3):\n    solve(a,i)\n    assert a==list(range(i+1))\n    assert len(a)==i+1\n'
    ids=['tests.py:2']+[f'tests.py:{line}:{i}' for i in range(3) for line in [4,5]]
    loop_run(invoke, make_case, language, source, ids, solution=BUMP[language])


@pytest.mark.parametrize('language', LANGUAGES)
def test_mutation_controls_while_state(language, invoke, make_case):
    """C508: real mutation determines subsequent while condition and iteration count."""
    code = 'def solve(a):\n    return a.pop()\n' if language == 'python' else 'function solve(a) { return a.pop(); }'
    source = 'a=[1,2,3]\ni=3\nwhile a:\n    r=solve(a)\n    assert r==i\n    assert len(a)==i-1\n    i-=1\n'
    ids=['tests.py:3']+[f'tests.py:{line}:{i}' for i in range(3) for line in [5,6]]
    loop_run(invoke, make_case, language, source, ids, solution=code)


@pytest.mark.parametrize('language', LANGUAGES)
def test_mutation_changes_live_for_iterator(language, invoke, make_case):
    """D09: updates occur in place so an existing iterator sees removal."""
    code = 'def solve(a):\n    a.pop()\n' if language == 'python' else 'function solve(a) { a.pop(); }'
    source='a=[1,2,3,4]\nfor x in a:\n    solve(a)\n    assert len(a)>=2\n'
    loop_run(invoke, make_case, language, source, ['tests.py:2','tests.py:4:0','tests.py:4:1'], solution=code)


@pytest.mark.parametrize('language', LANGUAGES)
def test_mutation_then_ordinary_assertion(language, invoke, make_case):
    """C503: a completed mutation group ends before the next ordinary call assertion."""
    source='a=[]\nsolve(a,2)\nassert a==[2]\nassert solve(a,3)==[2,3]\n'
    loop_run(invoke, make_case, language, source, ['tests.py:3','tests.py:4'], solution=BUMP[language])


INVALID = [
    'a=[]\nsolve(a)\n',
    'a=[]\nsolve(a)\na.append(1)\nassert a==[1]\n',
    'a=[]\nsolve(a)\npass\nassert a==[]\n',
    'a=[]\nsolve(a)\nassert solve(a)==[]\n',
    'a=[]\nb=[]\nsolve(a)\nassert b==[]\n',
    'a=[]\nsolve(a)\nassert True\n',
    'a=[]\nsolve(a)\nassert a==[]\nassert 2==2\n',
    'a=[]\nsolve(a)\nassert all(a==1 for a in [1])\n',
    'a=[]\nr=len(solve(a))\nassert r==0\n',
    'a=[]\nr=0\nr+=solve(a)\nassert r==0\n',
]


@pytest.mark.parametrize('source', INVALID)
def test_invalid_mutation_groups(source, invoke, make_case):
    """C501–C505: violate one structural/variable relation, retain artifact non-effects."""
    tests, path = make_case(source, BUMP['python'], 'python')
    for name in ['tester.py','tester.js','tester.ts']:
        (tests/name).write_text('sentinel')
    before=artifacts(tests)
    process=invoke('generate',tests,'--entrypoint','solve','--lang','python')
    assert process.returncode != 0
    assert artifacts(tests)==before
    result(invoke('test',path,tests,'--lang','python'),'error',[],[])
    assert artifacts(tests)==before


@pytest.mark.parametrize('language', LANGUAGES)
def test_mutation_reference_constraints(language, invoke, make_case):
    """C504: a lexical load in the first comprehension iterator is a genuine reference."""
    source='a=[]\nsolve(a,2)\nassert [a for a in a]==[2]\n'
    loop_run(invoke, make_case, language, source, ['tests.py:3'], solution=BUMP[language])


@pytest.mark.parametrize('language', LANGUAGES)
def test_recursive_plain_python_files(language, invoke, make_case):
    """C509/C510/R14: no root tests.py; plain .py names at every recursive level."""
    tests,path=make_case('assert solve(1)==1\n',IDENTITY[language],language)
    (tests/'tests.py').unlink()
    for relative,text in [('plain.py','assert solve(2)==2\n'),('sub/plain.py','assert solve(3)==3\n'),('sub/deep/data.py','assert solve(4)==4\n')]:
        file=tests/relative
        file.parent.mkdir(parents=True,exist_ok=True)
        file.write_text(text)
    (tests/'readme.txt').write_text('ordinary asset')
    generate(invoke,tests,language)
    before=artifacts(tests)
    result(invoke('test',path,tests,'--lang',language),'pass',['plain.py:1','sub/deep/data.py:1','sub/plain.py:1'],[])
    assert artifacts(tests)==before


@pytest.mark.parametrize('language', LANGUAGES)
def test_recursive_relative_ids(language, invoke, make_case):
    """C513/C514: forward slash paths with spaces/Unicode and same-line ordinals."""
    tests,path=make_case('assert solve(0)==0\n',IDENTITY[language],language)
    folder=tests/'nested λ';folder.mkdir()
    (folder/'test file.py').write_text('\nassert solve(1)==1; assert solve(2)==9\n')
    generate(invoke,tests,language)
    result(invoke('test',path,tests,'--lang',language),'fail',['nested λ/test file.py:2#0','tests.py:1'],['nested λ/test file.py:2#1'])


@pytest.mark.parametrize('name',['test_one.js','my_test.txt','tests.ts','unit_tests.json','nested/test_notes.md','nested/value_tests.cpp'])
def test_non_python_testlike_files(name, invoke, make_case):
    """C511: each explicit filename family rejects, independently of file contents."""
    tests,path=make_case('assert solve(1)==1\n',IDENTITY['python'],'python')
    bad=tests/name;bad.parent.mkdir(parents=True,exist_ok=True);bad.write_text('not Python')
    assert invoke('generate',tests,'--entrypoint','solve','--lang','python').returncode!=0
    assert artifacts(tests)=={}
    result(invoke('test',path,tests,'--lang','python'),'error',[],[])


@pytest.mark.parametrize('source',[None,'','# comment\n','a=[]\n','def fixture():\n    a=[1]\n'])
def test_no_discovered_tests(source, invoke, make_case):
    """C512: recursive fixture-only or empty inputs cannot report vacuous pass."""
    tests,path=make_case(source or '',IDENTITY['python'],'python')
    if source is None: (tests/'tests.py').unlink()
    assert invoke('generate',tests,'--entrypoint','solve','--lang','python').returncode!=0
    result(invoke('test',path,tests,'--lang','python'),'error',[],[])


@pytest.mark.parametrize('language', LANGUAGES)
def test_invalid_mutation_file_is_global_error(language, invoke, make_case):
    """C505: one invalid recursive file invalidates discovery as a whole."""
    tests,path=make_case('assert solve(1)==1\n',IDENTITY[language],language)
    generate(invoke,tests,language)
    (tests/'sub').mkdir();(tests/'sub'/'bad.py').write_text('a=[]\nsolve(a)\nassert True\n')
    before=artifacts(tests)
    assert invoke('generate',tests,'--entrypoint','solve','--lang',language).returncode!=0
    result(invoke('test',path,tests,'--lang',language),'error',[],[])
    assert artifacts(tests)==before


@pytest.mark.parametrize('language', LANGUAGES)
def test_mutation_same_line_ids(language, invoke, make_case):
    """C514/C507: each assertion keeps its own ordinal and one shared call."""
    source='a=[]; solve(a); assert a==[1]; assert len(a)==1\n'
    loop_run(invoke,make_case,language,source,['tests.py:1#0','tests.py:1#1'],solution=BUMP[language])


@pytest.mark.parametrize('language', LANGUAGES)
def test_mutation_shared_streams(language, invoke, make_case):
    """R28/R29/D09: exact call streams support each assert, loop aggregation counts once."""
    code=('def solve(a):\n    print("x")\n    a.append(1)\n' if language=='python'
          else 'function solve(a) { console.log("x"); a.push(1); }')
    source=('a=[]\n# expect_stdout: "x\\nx\\n"\nfor i in range(2):\n'
            '    # expect_stdout: "x\\n"\n    solve(a)\n    assert len(a)==i+1\n    assert a[i]==1\n')
    loop_run(invoke,make_case,language,source,['tests.py:3','tests.py:6:0','tests.py:7:0','tests.py:6:1','tests.py:7:1'],solution=code)


@pytest.mark.parametrize('language', LANGUAGES)
def test_mutation_assertion_failure_and_tolerance(language, invoke, make_case):
    """Inherited comparison/partition behavior applies to post-call assertion values."""
    source='a=[]\nsolve(a,1.01)\nassert a==[1.0]\nassert len(a)==1\n'
    tests,path,_=loop_run(invoke,make_case,language,source,['tests.py:4'],['tests.py:3'],solution=BUMP[language])
    result(invoke('test',path,tests,'--lang',language,'--tol','0.02'),'pass',['tests.py:3','tests.py:4'],[])


@pytest.mark.parametrize('language', LANGUAGES)
def test_mutation_builtin_named_fixture(language, invoke, make_case):
    """C504: a real fixture variable remains eligible when its name shadows a helper."""
    source='list=[]\nsolve(list)\nassert list==[1]\n'
    loop_run(invoke,make_case,language,source,['tests.py:3'],solution=BUMP[language])


@pytest.mark.parametrize('language', LANGUAGES)
def test_mutation_and_ordinary_call_share_fixture_state(language, invoke, make_case):
    """C508/D09: an ordinary call between valid groups observes and updates that same fixture."""
    source='a=[]\nsolve(a,1)\nassert a==[1]\nassert solve(a,2)==[1,2]\nsolve(a,3)\nassert a==[1,2,3]\n'
    loop_run(invoke,make_case,language,source,['tests.py:3','tests.py:4','tests.py:6'],solution=BUMP[language])


@pytest.mark.parametrize('language', LANGUAGES)
def test_runtime_retains_argument_identity_across_groups(language, invoke, make_case):
    """D09: persistent target state holds the same argument object at the next call."""
    code=('previous=None\ndef solve(a):\n    global previous\n    if previous is not None:\n        assert previous is a\n    previous=a\n    a.append(1)\n'
          if language=='python' else 'let previous; function solve(a) { if(previous!==undefined && previous!==a) throw Error(); previous=a; a.push(1); }')
    source='a=[]\nsolve(a)\nassert a==[1]\nsolve(a)\nassert a==[1,1]\n'
    loop_run(invoke,make_case,language,source,['tests.py:3','tests.py:5'],solution=code)


@pytest.mark.parametrize('language', LANGUAGES)
@pytest.mark.parametrize('kind',['set','dict','nested'])
def test_mutation_existing_container_types(language, kind, invoke, make_case):
    """R32/C201–C204/D09: released sets, mappings and nested graphs survive mutation transfer."""
    choices={
      'set': ('a={1}\nsolve(a)\nassert a=={1,2}\n','def solve(a):\n    a.add(2)\n','function solve(a) { a.add(2); }'),
      'dict': ('a={"x":1}\nsolve(a)\nassert a=={"x":1,"y":2}\n','def solve(a):\n    a["y"]=2\n','function solve(a) { a.y=2; }'),
      'nested': ('a={"x":[1]}\nsolve(a)\nassert a=={"x":[1,2]}\n','def solve(a):\n    a["x"].append(2)\n','function solve(a) { a.x.push(2); }'),
    }
    source,py,js=choices[kind]
    loop_run(invoke,make_case,language,source,['tests.py:3'],solution=py if language=='python' else js)


@pytest.mark.parametrize('language', LANGUAGES)
def test_mutation_return_controls_later_loop(language, invoke, make_case):
    """C508: a directly assigned result can parameterize a later loop."""
    source='n=solve(3)\nassert n==3\nfor i in range(n):\n    r=solve(i)\n    assert r==i\n'
    loop_run(invoke,make_case,language,source,['tests.py:2','tests.py:3','tests.py:5:0','tests.py:5:1','tests.py:5:2'],solution=IDENTITY[language])


@pytest.mark.parametrize('language', LANGUAGES)
def test_mutation_exception_fails_group_but_keeps_state(language, invoke, make_case):
    """R10/R11/D09: ordinary invocation exceptions fail the group, then retain performed mutation."""
    code=('def solve(a):\n    a.append(1)\n    if len(a)==1:\n        raise ValueError("first")\n'
          if language=='python' else 'function solve(a) { a.push(1); if(a.length===1) throw Error("first"); }')
    source='a=[]\nsolve(a)\nassert a==[1]\nassert len(a)==1\nsolve(a)\nassert a==[1,1]\n'
    loop_run(invoke,make_case,language,source,['tests.py:6'],['tests.py:3','tests.py:4'],solution=code)


@pytest.mark.parametrize('language', LANGUAGES)
@pytest.mark.parametrize('fault',['death','timeout'])
def test_mutation_runtime_failure_keeps_partition(language, fault, invoke, make_case):
    """R11/R12/D11: retain prior pass; interrupted and later known group IDs all fail."""
    if language=='python':
        action='import os\n        os._exit(7)' if fault=='death' else 'while True:\n            pass'
        code='def solve(a,x):\n    if x==2:\n        '+action+'\n    a.append(x)\n'
    else:
        action='process.exit(7)' if fault=='death' else 'while(true) {}'
        code='function solve(a,x) { if(x===2) { '+action+' } a.push(x); }'
    source='a=[]\nsolve(a,1)\nassert a==[1]\nsolve(a,2)\nassert a==[1,2]\nassert len(a)==2\nsolve(a,3)\nassert a==[1,2,3]\n'
    tests,path=make_case(source,code,language);generate(invoke,tests,language);before=artifacts(tests)
    result(invoke('test',path,tests,'--lang',language,'--timeout','0.5'),'error',['tests.py:3'],['tests.py:5','tests.py:6','tests.py:8'])
    assert artifacts(tests)==before


@pytest.mark.parametrize('language', LANGUAGES)
def test_mutation_missing_tester_reports_discovered_ids(language, invoke, make_case):
    """R07/R12: missing artifact still reports statically knowable mutation assertion IDs."""
    tests,path=make_case('a=[]\nsolve(a)\nassert a==[1]\n',BUMP[language],language)
    result(invoke('test',path,tests,'--lang',language),'error',[],['tests.py:3'])
    assert artifacts(tests)=={}


@pytest.mark.parametrize('language', LANGUAGES)
def test_mutation_zero_loop_and_class_method(language, invoke, make_case):
    """C404/R37: zero loops add no body assertions; a class mutator resolves on reached calls."""
    code=('class Answer:\n    def solve(self,a):\n        a.append(1)\n'
          if language=='python' else 'class Answer { solve(a) { a.push(1); } }')
    source='a=[]\nfor x in []:\n    solve(a)\n    assert a==[1]\nsolve(a)\nassert a==[1]\n'
    loop_run(invoke,make_case,language,source,['tests.py:6'],['tests.py:2'],solution=code)


@pytest.mark.parametrize('source',[
 'a=[]\nb=a\nsolve(a)\nassert b==[1]\n',
 'for a in []:\n    solve(a)\n    assert True\n',
])
def test_mutation_invalid_relations_are_structural(source,invoke,make_case):
    """C504/C505: alias-only references and invalid unentered groups still violate file constraints."""
    tests,path=make_case(source,BUMP['python'],'python')
    assert invoke('generate',tests,'--entrypoint','solve','--lang','python').returncode!=0
    result(invoke('test',path,tests,'--lang','python'),'error',[],[])


@pytest.mark.parametrize('language', LANGUAGES)
def test_mutation_mapping_key_shape_transition(language,invoke,make_case):
    """Independent review: valid integer keys added between groups retain their type and value."""
    code=('def solve(d):\n    d["a"]=1\n' if language=='python' else
          'function solve(d) { if (typeof d.set === "function") d.set("a",1); else d.a=1; }')
    source='d={}\nsolve(d)\nassert d=={"a":1}\nd[1]=2\nsolve(d)\nassert d[1]==2\nassert d=={"a":1,1:2}\n'
    loop_run(invoke,make_case,language,source,['tests.py:3','tests.py:6','tests.py:7'],solution=code)


@pytest.mark.parametrize('language', LANGUAGES)
def test_ordinary_expression_in_mutation_program_shares_return_alias(language,invoke,make_case):
    """D09: the common expression evaluator sees returned and fixture aliases in one graph."""
    source='a=[]\nsolve(a,1)\nassert a==[1]\nassert solve(a,2) is a\nsolve(a,3)\nassert a==[1,2,3]\n'
    loop_run(invoke,make_case,language,source,['tests.py:3','tests.py:4','tests.py:6'],solution=BUMP[language])


@pytest.mark.parametrize('source',[
 'a=[]\n# expect_stdout: 7\nsolve(a)\nassert a==[1]\n',
 'a=[]\nsolve(a)\n# expect_stdout: "x"\n# expect_stdout: "x"\nassert a==[1]\n',
])
def test_mutation_invalid_stream_directive_has_no_generation_effects(source,invoke,make_case):
    """R06/R24: mutation dispatch must retain pre-publication stream directive validation."""
    tests,path=make_case(source,BUMP['python'],'python')
    for name in ['tester.py','tester.js','tester.ts']:(tests/name).write_text('sentinel')
    before=artifacts(tests)
    assert invoke('generate',tests,'--entrypoint','solve','--lang','python').returncode!=0
    assert artifacts(tests)==before
    result(invoke('test',path,tests,'--lang','python'),'error',[],[])
