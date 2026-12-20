"""Installed copied workspace and normal analysis CLI; no inferred measurement."""
import base64,json,shutil
from pathlib import Path


def verify(kit,python,output,run):
 output=Path(output);output.mkdir();inputs=output/'caller';inputs.mkdir()
 run([python,'-I','-m','opensmell','import-mpegv-scent',kit/'data/authored-scent.xml','--source',kit/'data/authored-scent-source.json','--effect','authored_a','--effect','authored_b','--output',inputs/'source.osmell'])
 for name,src in [('policy-a.json','scent-plan-policy.json'),('policy-b.json','scent-plan-policy-b.json'),('observations.osmell','authored-scent-observations.osmell'),('bindings.csv','authored-scent-bindings.csv')]:
  (inputs/name).write_bytes((kit/'data'/src).read_bytes())
 original={n:p.read_bytes() for n,p in ((p.name,p) for p in inputs.iterdir())}
 def prepare(where,inp):
  return run([python,'-I',kit/'scent_workspace.py','prepare','--graph',inp/'source.osmell','--policy-a',inp/'policy-a.json','--policy-b',inp/'policy-b.json','--observations',inp/'observations.osmell','--bindings',inp/'bindings.csv','--output-directory',where])
 workspace=output/'workspace';prepared=json.loads(prepare(workspace,inputs).stdout)
 assert prepared['execution']=='not_attempted' and not list(workspace.glob('*receipt*'))
 assert not (workspace/'analysis').exists()
 run([python,'-I',kit/'scent_workspace.py','prepare','--graph',inputs/'source.osmell','--policy-a',inputs/'policy-a.json','--policy-b',inputs/'policy-b.json','--observations',inputs/'observations.osmell','--bindings',inputs/'bindings.csv','--output-directory',workspace],expected=1)
 shutil.rmtree(inputs);workspace.rename(output/'moved');workspace=output/'moved'
 for name,raw in original.items():assert (workspace/'inputs'/name).read_bytes()==raw
 receipts={};analyses={}
 for label,cmd,identity in [('python',[str(python),'-I','-m','opensmell','simulate-device'],'opensmell-local-simulator-001'),('node',['node',str(kit/'software/device.cjs')],'opensmell-node-simulator-001')]:
  report=output/(label+'-receipt.json')
  run([python,'-I','-m','opensmell','run-experiment',workspace/'dossier','--software-command-json',json.dumps(cmd),'--expected-device-id',identity,'--action','complete','--output',report])
  receipts[label]=report
  analysis=output/(label+'-analysis');analyses[label]=analysis
  run([python,'-I',kit/'scent_workspace.py','analyze',workspace,'--report',report,'--output-directory',analysis])
  result=json.loads((analysis/'analysis.json').read_bytes())
  assert result['status']=='joined' and len(result['tables']['measurements'])==9
  assert [t['receipt_state'] for t in result['tables']['trials']]==['completed']*3
  assert base64.b64decode(result['inputs']['observations']['data'])==original['observations.osmell']
  assert base64.b64decode(result['inputs']['bindings']['data'])==original['bindings.csv']
 assert (analyses['python']/'measurements.csv').read_bytes()==(analyses['node']/'measurements.csv').read_bytes()
 # The SDK's existing installed analysis command composes directly, too.
 direct=output/'direct-analysis'
 run([python,'-I','-m','opensmell','analyze-experiment',workspace/'dossier','--report',receipts['python'],'--observations',workspace/'inputs/observations.osmell','--bindings',workspace/'inputs/bindings.csv','--output-directory',direct])
 assert (direct/'measurements.csv').read_bytes()==(analyses['python']/'measurements.csv').read_bytes()
 workspace.rename(output/'moved-again');workspace=output/'moved-again'
 run([python,'-I',kit/'scent_workspace.py','analyze',workspace,'--report',receipts['python'],'--output-directory',output/'reanalysis'])
 assert (output/'reanalysis/measurements.csv').read_bytes()==(direct/'measurements.csv').read_bytes()
 before=(direct/'analysis.json').read_bytes()
 run([python,'-I',kit/'scent_workspace.py','analyze',workspace,'--report',receipts['python'],'--output-directory',direct],expected=1)
 assert (direct/'analysis.json').read_bytes()==before
 changed=workspace/'inputs/policy-a.json';changed.write_bytes(original['policy-a.json']+b'\n')
 run([python,'-I',kit/'scent_workspace.py','analyze',workspace,'--report',receipts['python'],'--output-directory',output/'refused'],expected=1)
 assert not (output/'refused').exists();changed.write_bytes(original['policy-a.json'])
 obs=json.loads(original['observations.osmell']);obs['provenance']='Explicit caller replacement, not relabeled by recipe'
 (workspace/'inputs/observations.osmell').write_text(json.dumps(obs,indent=3))
 run([python,'-I',kit/'scent_workspace.py','analyze',workspace,'--report',receipts['python'],'--output-directory',output/'caller-analysis'])
 assert json.loads((output/'caller-analysis/analysis.json').read_bytes())['observation_projection']['context']['provenance']==obs['provenance']
 assert (direct/'analysis.json').read_bytes()==before
 # Explicit five-second variants for reliable Stop; provided observations stay.
 stop_inputs=output/'stop-inputs';stop_inputs.mkdir()
 for name,raw in original.items():
  if name.startswith('policy-'):
   p=json.loads(raw);p['duration']=5;raw=json.dumps(p).encode()
  (stop_inputs/name).write_bytes(raw)
 stop_workspace=output/'stop-workspace';prepare(stop_workspace,stop_inputs);shutil.rmtree(stop_inputs)
 report=output/'stop-receipt.json'
 run([python,'-I','-m','opensmell','run-experiment',stop_workspace/'dossier','--software-command-json',json.dumps([str(python),'-I','-m','opensmell','simulate-device']),'--expected-device-id','opensmell-local-simulator-001','--action','stop-first','--output',report])
 run([python,'-I',kit/'scent_workspace.py','analyze',stop_workspace,'--report',report,'--output-directory',output/'stop-analysis'],expected=3)
 stopped=json.loads((output/'stop-analysis/analysis.json').read_bytes())
 assert [t['receipt_state'] for t in stopped['tables']['trials']]==['stopped','not_attempted','not_attempted']
 assert len(stopped['tables']['measurements'])==9
 from .node_scent_proof import verify as verify_node_scent
 node_scent,node_analysis,node_dossier=verify_node_scent(kit,python,workspace/'dossier',stop_workspace/'dossier',original['observations.osmell'],original['bindings.csv'],output/'independent-node',run)
 assert (node_analysis/'measurements.csv').read_bytes()==(direct/'measurements.csv').read_bytes()
 from .analysis_restore_proof import capture,verify as verify_restore
 cases={label:capture(path,workspace/'dossier') for label,path in analyses.items()}
 cases['node-sdk']=capture(node_analysis,node_dossier)
 cases['stop']=capture(output/'stop-analysis',stop_workspace/'dossier')
 # Only analysis bytes and independent expected-file bytes remain in memory.
 # Remove all original source workspaces, reports and analyses before recovery.
 for path in list(output.iterdir()):
  if path.is_dir():shutil.rmtree(path)
  else:path.unlink()
 restored=verify_restore(python,output/'analysis-only-recovery',cases,run)
 assert all(v['dossier_version']=='0.2' for v in restored['cases'].values())
 return {'passed':True,'independent_node_scent':node_scent,'analysis_only_recovery':restored,'normal_installed_analyze_experiment':True,'moved_reanalysis_equal':True,'python_node_measurement_csv_equal':True,'exact_caller_sources':True,'caller_not_relabeled':True,'stop_values_separate':True,'stale_collision_refused':True,'physical_validation':False}
