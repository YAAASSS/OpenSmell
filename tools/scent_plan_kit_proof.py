"""Normal installed CLI plus explicit Python/Node software execution proof."""
import json
from pathlib import Path

def verify(kit,python,output,run):
 output=Path(output);output.mkdir()
 graph=output/'source.osmell';policy=output/'policy.json';prepared=output/'prepared.json'
 run([python,'-I','-m','opensmell','import-mpegv-scent',kit/'data/authored-scent.xml','--source',kit/'data/authored-scent-source.json','--effect','authored_a','--effect','authored_b','--output',graph])
 source=graph.read_bytes();p=(kit/'data/scent-plan-policy.json').read_bytes();policy.write_bytes(p)
 cmd=[python,'-I','-m','opensmell','prepare-scent-plan',graph,'--policy',policy,'--output',prepared]
 run(cmd);raw=prepared.read_bytes();run(cmd,expected=2);assert prepared.read_bytes()==raw
 graph.unlink();policy.unlink();prepared.rename(output/'moved.json');prepared=output/'moved.json'
 view=run([python,'-I','-m','opensmell','inspect-scent-plan',prepared]);(output/'view.json').write_text(view.stdout)
 for choice,data in [('graph',source),('policy',p)]:
  target=output/(choice+'.recovered');run([python,'-I','-m','opensmell','extract-scent-plan-source',prepared,'--source',choice,'--output',target]);assert target.read_bytes()==data
 reports=[]
 reports.append(json.loads(run([python,'-I',kit/'try_scent_plan.py',prepared]).stdout))
 command=json.dumps([str(python),'-I','-m','opensmell','simulate-device'])
 reports.append(json.loads(run(['node',kit/'try_scent_plan.cjs',output/'view.json',command,'opensmell-local-simulator-001']).stdout))
 assert reports[0]['plan']==reports[1]['plan']
 for report in reports:assert report['software_observation']['state']=='completed' and not report['physical_validation']
 d=json.loads(raw);d['plan']['commands'][0]['intensity']=.8;(output/'stale.json').write_text(json.dumps(d))
 run([python,'-I',kit/'try_scent_plan.py',output/'stale.json'],expected=1)
 (output/'result.json').write_text(json.dumps({'passed':True,'reports':reports,'moved_exact_sources':True,'stale_collision_refused':True,'physical_validation':False},indent=2)+'\n')
 # Reuse the normal dossier compiler/loader/executor with two retained policies.
 graph=output/'comparison-source.osmell';graph.write_bytes(source)
 pa=output/'a.json';pb=output/'b.json';pa.write_bytes(p);pb.write_bytes((kit/'data/scent-plan-policy-b.json').read_bytes())
 dossier=output/'dossier'
 run([python,'-I',kit/'prepare_scent_comparison.py',graph,pa,pb,'--output-directory',dossier])
 graph.unlink();pa.unlink();pb.unlink();dossier.rename(output/'moved-dossier');dossier=output/'moved-dossier'
 import base64
 profiles=json.loads((dossier/'profiles.json').read_bytes())['profiles']
 for identity,expected in [('a1',p),('b',(kit/'data/scent-plan-policy-b.json').read_bytes()),('a2',p)]:
  retained=json.loads(base64.b64decode(profiles[identity]['prepared']['data']))
  assert base64.b64decode(retained['source']['data'])==source
  assert base64.b64decode(retained['policy']['data'])==expected
 # Explicit5second software variants avoid a timing race in Stop evidence.
 graph=output/'stop-source.osmell';graph.write_bytes(source)
 for name,raw_policy in [('stop-a',p),('stop-b',(kit/'data/scent-plan-policy-b.json').read_bytes())]:
  value=json.loads(raw_policy);value['duration']=5;(output/(name+'.json')).write_text(json.dumps(value))
 stop_dossier=output/'stop-dossier'
 run([python,'-I',kit/'prepare_scent_comparison.py',graph,output/'stop-a.json',output/'stop-b.json','--output-directory',stop_dossier])
 graph.unlink();(output/'stop-a.json').unlink();(output/'stop-b.json').unlink()
 for label,cmd,device in [('python',[str(python),'-I','-m','opensmell','simulate-device'],'opensmell-local-simulator-001'),('node',['node',str(kit/'software/device.cjs')],'opensmell-node-simulator-001')]:
  receipt=output/(label+'-dossier.json')
  args=[python,'-I','-m','opensmell','run-experiment',dossier,'--software-command-json',json.dumps(cmd),'--expected-device-id',device,'--action','complete','--output',receipt]
  run(args);report=json.loads(receipt.read_bytes());assert report['status']=='completed'
  steps=report['sequence']['steps'];assert [s['state'] for s in steps]==['completed']*3
  assert [s['plan']['commands'][0]['intensity'] for s in steps]==[.25,.75,.25]
  assert len({s['execution']['execution_id'] for s in steps})==3
  before=receipt.read_bytes();run(args,expected=2);assert receipt.read_bytes()==before
  run([python,'-I','-m','opensmell','run-experiment',stop_dossier,'--software-command-json',json.dumps(cmd),'--expected-device-id',device,'--action','stop-first','--output',output/(label+'-stop.json')])
  stopped=json.loads((output/(label+'-stop.json')).read_bytes());assert stopped['status']=='stopped'
  assert [s['state'] for s in stopped['sequence']['steps']]==['stopped','not_attempted','not_attempted']
 # The ordinary run-sequence entry accepts the same exported offline artifacts.
 run([python,'-I','-m','opensmell','run-sequence',dossier/'plan-001.json',dossier/'plan-002.json','--software-command-json',command,'--expected-device-id','opensmell-local-simulator-001','--output',output/'sequence.json'])
 changed=json.loads((dossier/'plan-002.json').read_bytes());changed['plan']['commands'][0]['intensity']=.8;(dossier/'plan-002.json').write_text(json.dumps(changed))
 # Loader refuses before the lazy command can be started (even a nonexistent one).
 run([python,'-I','-m','opensmell','run-experiment',dossier,'--software-command-json','["must-not-launch"]','--expected-device-id','opensmell-local-simulator-001','--action','complete','--output',output/'refused-dossier.json'],expected=1)
 return {'passed':True,'python_node_same_plan_completed':True,'moved_exact_sources':True,'stale_collision_refused':True,'physical_validation':False}
