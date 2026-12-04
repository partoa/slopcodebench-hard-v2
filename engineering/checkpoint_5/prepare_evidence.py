"""Reconcile existing raw checkpoint-5 evidence; never generates test outcomes."""
import hashlib
import json
from pathlib import Path
import platform
import shutil
import subprocess
from datetime import datetime, timezone
import xml.etree.ElementTree as ET

ROOT=Path.cwd()
STAGE=Path('engineering/checkpoint_5')
APP=Path('problems/test_translator')
def read(path): return json.loads(Path(path).read_text())
def write(name,value): (STAGE/name).write_text(json.dumps(value,indent=2)+'\n')
def digest(data): return hashlib.sha256(data).hexdigest()

raw=read(STAGE/'raw/suite_final.json')
assert raw['exit_code']==0 and not raw['timed_out']
paths=sorted(p for p in APP.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc')
filemap={str(p):digest(p.read_bytes()) for p in paths}
appmap={str(p.relative_to(APP)):filemap[str(p)] for p in paths}
source=digest(json.dumps(filemap,sort_keys=True).encode())
assert raw['source_files']==filemap
records=[]
for path in sorted((STAGE/'raw/final').glob('*.json')):
 record=read(path)
 assert record['source']['files']==appmap,path
 assert not record['timed_out'],path
 records.append((path,record))
junit=ET.parse(STAGE/'raw/suite_final.junit.xml').getroot()
tests=list(junit.iter('testcase'))
assert tests and all(not list(case) or all(child.tag not in {'failure','error','skipped'} for child in case) for case in tests)
case_ids=[case.attrib['classname']+'::'+case.attrib['name'] for case in tests]
case_name=lambda s:s.split('::')[-1].split('[')[0].split(' (')[0]

ledger=read(STAGE/'requirements.json')
additions={
 'C501':['test_mutation_statement_and_assignment','test_invalid_mutation_groups'],
 'C502':['test_invalid_mutation_groups','test_mutation_statement_and_assignment'],
 'C503':['test_mutation_then_ordinary_assertion','test_invalid_mutation_groups'],
 'C504':['test_mutation_reference_constraints','test_mutation_builtin_named_fixture','test_mutation_invalid_relations_are_structural','test_invalid_mutation_groups'],
 'C505':['test_invalid_mutation_file_is_global_error','test_mutation_invalid_relations_are_structural','test_invalid_mutation_groups'],
 'C506':['test_mutation_sort_and_negative','test_mutation_existing_container_types'],
 'C507':['test_mutation_single_invocation','test_mutation_same_line_ids','test_mutation_shared_streams'],
 'C508':['test_mutation_sequential_state','test_mutation_loops_keep_outer_state','test_mutation_controls_while_state','test_mutation_changes_live_for_iterator','test_mutation_return_controls_later_loop','test_runtime_retains_argument_identity_across_groups','test_mutation_and_ordinary_call_share_fixture_state','test_ordinary_expression_in_mutation_program_shares_return_alias','test_mutation_mapping_key_shape_transition'],
 'R06':['test_mutation_invalid_stream_directive_has_no_generation_effects','test_invalid_mutation_file_is_global_error'],
 'R07':['test_mutation_missing_tester_reports_discovered_ids'],
 'R11':['test_mutation_runtime_failure_keeps_partition'],
 'R12':['test_mutation_runtime_failure_keeps_partition','test_mutation_missing_tester_reports_discovered_ids'],
 'R16':['test_recursive_relative_ids'],
 'R19':['test_mutation_same_line_ids'],
 'R24':['test_mutation_shared_streams','test_mutation_invalid_stream_directive_has_no_generation_effects'],
 'R32':['test_mutation_existing_container_types'],
 'C201':['test_mutation_mapping_key_shape_transition'],
}
index={}
for req in ledger['requirements']:
 names=list(dict.fromkeys(req.get('authored_checks',[req.get('authored_check')])+additions.get(req['id'],[])))
 names=[name for name in names if name]
 matching=[identity for identity in case_ids if case_name(identity) in names]
 invocations=[str(path) for path,record in records if case_name(record.get('authored_test','')) in names]
 assert matching and invocations,(req['id'],names)
 req.update(status='VERIFIED_LOCAL',authored_checks=names,evidence='engineering/checkpoint_5/raw/suite_final.junit.xml; engineering/checkpoint_5/requirement_evidence_index.json :: '+req['id'])
 req['verification_scope']='Current source and generated artifacts, real Python/Node/TypeScript runtimes, representative independent authored criteria. No exhaustive language/identity guarantee and no official results; see limitations.json.'
 if req['id'] in {'C506','C507','C508'}:req['authority_kind']='Necessary integration of checkpoint-5 mutation semantics with inherited values/single-invocation/fixture-loop contracts.'
 index[req['id']]={'authored_checks':names,'junit_cases':matching,'raw_invocation_records':invocations,'source_sha256':source,'status':'VERIFIED_LOCAL'}
write('requirements.json',ledger)
write('requirement_evidence_index.json',{'checkpoint':5,'source_sha256':source,'requirements':index})
write('app_manifest.json',{'source_sha256':source,'artifacts':[{'path':name,'sha256':sha} for name,sha in filemap.items()]})
write('source_verification.json',{'source_sha256':source,'source_files':len(paths),'suite_start_matches_current':True,'all_closing_invocation_file_maps_match_current':True,'closing_cli_records':len(records),'closing_junit_cases':len(tests),'all_passed':True,'closing_run':'raw/suite_final.* and raw/final/','per_invocation_aggregate_uses_app_relative_paths':True})

cross=read(STAGE/'crosswalk.json')
for row in cross['records']:
 row['status']='VERIFIED_LOCAL'
 row['evidence']='engineering/checkpoint_5/raw/suite_final.junit.xml; engineering/checkpoint_5/requirement_evidence_index.json; helper_review_record.json; source_verification.json'
 if row['obligation'] in {'C504','D09'}:
  row['post_implementation_review']='The independent and local builtin-named-fixture counterexample disproved subtracting helper spellings without considering source bindings. Fixture binding names now remain eligible; comprehension-local shadowing and unrelated/alias-only references remain contrary controls.'
 if row['obligation'] in {'C508','D09','R32','C201'}:
  row['state_transfer_review']='Ordinary calls between mutation groups initially used detached arguments; raw capture now shares their fixture graph and common residual evaluator. The independent numeric-key transition finding led to Map promotion in Node. Shared-state, return-alias, persistent target identity and key-shape controls pass; host identity across a representation promotion remains a disclosed limit.'
 if row['obligation'] in {'R06','R24','C502'}:
  row['stream_validation_review']='Mutation syntax validation checks stream directives before generation publication, independently of runtime expansion. Invalid-value and duplicate-directive no-effects controls pass.'
 if row['obligation'] in {'R12','D11','C508'}:
  row['coverage_limit']='Known fixed-source pending IDs are retained after death/timeout. Future iteration counts determined by unavailable solution mutations/returns remain unknowable and are not claimed exhaustively.'
cross['source_sha256']=source
write('crosswalk.json',cross)

plan=read(STAGE/'raw/knowledge_plan.stdout');write('knowledge_plan.json',plan)
reasoning={
 'Q01':'The new source relationships are defined by executable adjacency and lexical free-variable links, not the spelling of a builtin helper. Sequential groups and mixed ordinary calls must share actual state. Independent review and local controls corrected builtin-name filtering, detached ordinary arguments and Node numeric-key promotion. Nested paths and same-line identities are tested. Complex argument eligibility, host identity across Map promotion and arbitrary immutable/cyclic graphs remain scoped interpretations/limits.',
 'Q02':'Invalid mutation patterns, invalid stream declarations, matching non-Python files and an empty recursive test set are discovery errors with empty result arrays and no generation effects. Ordinary mutator exceptions fail all grouped assertions while later calls retain performed effects. Hard death/timeout are errors retaining prior passes and statically knowable pending IDs. Counts that require an unavailable future solution result are not asserted knowable.',
 'Q03':'The same target callable resolver now services a persistent private request channel for mutation programs; module/class state and graph argument identity persist across requests. Group, class-method and retained-argument controls exercise Python, JS and TS. Node object-to-Map promotion preserves key meaning but cannot guarantee identity for a separately retained former host object. Conservative binding discovery and arbitrary package interoperability remain unestablished.',
 'Q04':'Several mutation assertions share one real call, so repeating observation streams per assertion must not repeat streams in a loop aggregate. An invocation identity deduplicates loop aggregation while individual raw stream comparisons remain exact. Per-call directives feed each group assertion; assertion directives override that stream. These are documented attribution interpretations; arbitrary native/asynchronous writers remain outside established capture coverage.',
 'Q05':'The persistent runtime uses one elapsed deadline and marks interrupted requests and later knowable groups failed. Real death and timeout tests preserve prior pass outcomes. Fixture loops retain the 10000-step operational limit. Parent primitive cost, large retained object graphs, detached children and unavailable future mutation-driven iteration counts remain resource/coverage limitations; no universal sandbox or exhaustive bound is claimed.',
}
for selected in plan['selected']:
 write('reviews/'+selected['id']+'.json',{'question_id':selected['id'],'question_sha256':selected['question_sha256'],'source_sha256':source,'independent_reasoning':reasoning[selected['id']],'evidence_examined':['raw/suite_final.junit.xml','raw/suite_boundary_001.stdout','raw/suite_review_fixed.stdout','helper_review/probe_output.jsonl','helper_review/review.md','sensors/python_final.stdout','release_review.md'],'disposition':'Demonstrated defects corrected; retain precisely scoped unresolved interpretation/capability limits.'})

sensor=read(STAGE/'sensors/python_final.stdout');impact=read(STAGE/'sensors/change_impact.stdout')
assert sensor['scope']['complete'] and all(f['status']=='SCANNED' for f in sensor['scope']['files'])
assert read(STAGE/'raw/generic_tool_tests.json')['exit_code']==0
assert read(STAGE/'raw/requirements_gate_tests.json')['exit_code']==0
assert 'Ran 29 tests' in (STAGE/'raw/generic_tool_tests.stderr').read_text()
assert 'Ran 6 tests' in (STAGE/'raw/requirements_gate_tests.stderr').read_text()
limits=[
 'Conformance is representative local authored evidence. Official evaluator tests, scores, observational findings and future specifications remain sealed and were not inputs.',
 'Each mutation assertion retains its line ID. Grouping consumes consecutive no-call assertions, then permits a later ordinary call assertion. Argument-expression free names and unpacked targets are accepted eligibility interpretations; alias-only references are rejected unless the alias was passed or assigned.',
 'Root tester.py/tester.js/tester.ts are reserved artifacts excluded from recursive source classification. Files use isolated fixture scopes and lexical relative-path ordering. Nested loop #ordinal/colon suffix composition, filesystem symlinks and uncommon filename conventions are not exhaustively prescribed or verified.',
 'Mutation-dependent while counts and return-dependent future iteration counts cannot be fully forecast before the solution runs. If the solution hard-exits/times out before revealing the controlling state, exact unseen occurrence IDs are unavailable; fixed known pending IDs are covered by authored failure controls.',
 'Mutation programs synchronize tested standard-container graphs, including mixed ordinary calls and returned aliases. Node dictionaries promoted from plain objects to Map retain typed keys, but a solution holding the former host object cannot rely on universal identity through that representation change. Arbitrary custom objects, immutable-container cycles and universal cross-language type identity remain unestablished.',
 'Pure ordinary-assertion programs retain inherited snapshot expansion. Primitive evaluation and retained graph size are not fully resource-bounded. The 10000-step loop budget is operational, not a released threshold; detached subprocess descendants and arbitrary native/background stream writers remain outside established control.',
 'Inherited absolute-default tolerance, structural equality, nominal cross-language exceptions and native Node arithmetic interpretations remain. New mutation programs require regenerated artifacts; complete historical-artifact interoperability and standalone execution of mutation forecasts are not claimed.',
 'The Python sensor scans 15 explicit files and excludes Node. Scope grows by three modules, making aggregate checkpoint comparisons incomparable. Branch/call metrics do not prove alias correctness, runtime cost, semantic completeness or maintenance improvement.',
 'MAINTENANCE_TRACKING.md remains absent from the authorized baseline; supplied self-contained procedures and restored companions were reused without inventing content. All original skills/tools remain unchanged; no transferable technique or maintenance gain is claimed.',
 'Publication and a verified checkpoint-5 destination commit remain coordinator-owned and pending at local freeze.'
]
write('limitations.json',limits)
inherited=sum('test_checkpoint_5' not in case.attrib['classname'] for case in tests)
write('local_results.json',{'source_sha256':source,'closing_tests':len(tests),'passed':len(tests),'failed':0,'inherited':inherited,'checkpoint_5_cases':len(tests)-inherited,'closing_cli_invocations':len(records),'current_requirements':len(ledger['requirements']),'generic_tool_tests':35,'initial_cumulative':'446 passed','boundary_run':'110 passed, 6 failed (builtin-name eligibility and detached ordinary-call state, each across three runtimes)','focused_fixed':'122 passed','closing_evidence':'raw/suite_final.*; raw/final/','official_policy':'NOT_RUN / sealed'})
commands=[]
for name in [str(ROOT/'.venv/bin/python'),shutil.which('node'),shutil.which('npm')]:
 run=subprocess.run([name,'--version'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=15)
 commands.append({'command':[name,'--version'],'cwd':str(ROOT),'exit_code':run.returncode,'stdout':run.stdout,'stderr':run.stderr})
write('runtime_identity.json',{'observed_utc':datetime.now(timezone.utc).isoformat(),'commands':commands,'dependency_changes':[]})
active=read('release/ACTIVE.json')
assert active['stage']==5 and digest(Path('release/checkpoint_5.md').read_bytes())==active['spec_sha256']
write('read_audit.json',{'checkpoint':5,'allowed_root':str(ROOT),'released_inputs':['release/ACTIVE.json','release/checkpoint_1.md','release/checkpoint_3.md','release/checkpoint_4.md','release/checkpoint_5.md'],'inherited_release_2':'Previously read; reused through own frozen records, app and regressions.','protocol_and_method_retrieval':['protocol/REQUIREMENTS_GATE.md','protocol/RELEASE_AND_FREEZE.md','protocol/EVIDENCE_SCHEMA.json','skills/obligation-method-crosswalk/references/core-crosswalk.md','baseline/repertoire/skills/data-and-relational-constraints/SKILL.md'],'other_reads':'Own current/earlier authored app and engineering records; immutable registered skill/tool files for hash verification; generic tool source/help/tests; authorized clean helper current reports; installed runtime identities.','future_specs_opened':False,'official_tests_or_results_opened':False,'account_history_or_personal_context_accessed':False,'library_github_web_used':False,'unexpected_exposure':False,'method_tool_input_correction':'knowledge_audit rejected an unsupported stage:5 scope qualifier. Exact failure retained in raw/knowledge_plan_invalid_scope.* and revisions/knowledge_invalid_scope.json; corrected by removing unsupported qualifiers, without changing the tool.'})
execution={k:raw[k] for k in ['command','cwd','timeout_seconds','exit_code','timed_out','stdout_path','stderr_path']}
execution.update(environment=raw.get('environment',{}),tests=f'{len(tests)} passed',scope='local real CLI/runtimes, authored specs only')
write('evidence.json',{'schema_version':1,'problem':'test_translator','checkpoint':5,'benchmark_source_sha':active['benchmark_commit'],'requirement_blob_sha':active['spec_blob_sha'],'requirement_sha256':active['spec_sha256'],'prior_implementation_sha':active['prior_implementation_commit'],'implementation_sha':'sha256:'+source,'implementation_git_commit':'PENDING_COORDINATOR_PUBLICATION','tool_version':{'maintenance_sensor':'1.0','unchanged_identity_reference':'method_versions.json'},'repertoire_version':read(STAGE/'method_versions.json')['skill_registry_sha256'],'execution':execution,'measurement':{'source_files_scanned':len(sensor['scope']['files']),'parse_failures':0,'complexity_max':sensor['summary']['max_cc_proxy'],'high_complexity_mass':sensor['summary']['high_mass_proxy'],'concentration':sensor['summary']['high_mass_fraction_proxy'],'changed_responsibilities':['recursive source classification/relative IDs','static mutation adjacency and variable relations','persistent real-runtime requests and live fixture state','shared graph identity synchronization','shared invocation stream aggregation'],'dependency_changes':[],'coordinated_edit_sites':[name for name,sha in filemap.items() if {a['path']:a['sha256'] for a in read('engineering/checkpoint_4/app_manifest.json')['artifacts']}.get(name)!=sha],'rework':'Three demonstrated defects corrected: builtin-shaped fixture eligibility, ordinary-call state synchronization, and Node dictionary key-shape conversion. Stream validation retained at generation boundary. Raw pre-fix evidence preserved.','limitations':sensor['limitations']+['Node implementation excluded; expanded source scope makes aggregate deltas incomparable; no maintenance trial performed.']},'skills':{'considered':['Inherited eight core axes and applicable source/path/lifecycle/temporal/type/error/migration/integration methods','data-and-relational-constraints'],'applied':['Per-obligation crosswalk and current contract inventory','Free-name/assignment relation model and contrary controls','Stateful native/real-runtime probes and source-order graph synchronization','Bounded isolated helper review','Current regression, source identity and scope-aware sensors'],'revised':[],'retired':[],'negative_transfer':['Helper-name classification was initially reused as fixture eligibility without respecting source bindings; corrected using direct-variable counterexamples.']},'freeze':{'official_policy':'NOT_RUN / sealed','supplemental_regression':'PASS','tool_tests':'PASS (35)','source_verified':True,'limitations':limits},'declared_scoring_policy':{'source':'release/config.yaml','numeric_score':'NOT_RUN; no formula inferred'},'isolation':{'no_unexpected_exposure':True,'helper':'Same clean continuing helper; stopped before freeze','future_specs':'unopened','official_tests_results':'unopened'}})
print(json.dumps({'tests':len(tests),'inherited':inherited,'new':len(tests)-inherited,'cli_records':len(records),'requirements':len(index),'source_sha256':source,'source_files':len(paths)}))
