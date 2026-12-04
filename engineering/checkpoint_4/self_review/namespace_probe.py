import json,subprocess,sys
from pathlib import Path
root=Path.cwd();case=root/'engineering/checkpoint_4/self_review/namespace_case';case.mkdir(exist_ok=True)
source='_record_prefix=0\nfor x in [1]:\n    assert _record_prefix or solve(x)\n'
(case/'tests.py').write_text(source)
(case/'solution.py').write_text('def solve(x):\n    return x\n')
commands=[[sys.executable,str(root/'problems/test_translator/babel_code_goat.py'),'generate',str(case),'--entrypoint','solve','--lang','python']]
for command in commands:
 process=subprocess.run(command,cwd=root,capture_output=True,text=True,timeout=15)
 print(json.dumps({'command':command,'cwd':str(root),'exit_code':process.returncode,'stdout':process.stdout,'stderr':process.stderr}))
seen=[]
def solve(x):
 seen.append(x)
 return x
exec(compile(source,'<authored-native-oracle>','exec'),{'solve':solve})
print(json.dumps({'native_assertion':'PASS','native_invocations':seen,'expected_generate_exit':0}))
