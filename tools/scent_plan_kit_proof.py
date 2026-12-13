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
 return {'passed':True,'python_node_same_plan_completed':True,'moved_exact_sources':True,'stale_collision_refused':True,'physical_validation':False}
