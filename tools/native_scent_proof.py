"""Installed Node-prepared Scent dossier to actual dry-load host sketch. No physical IO."""
import base64,json,os,shutil
from pathlib import Path


def verify(kit,host,compiler,python,node,output,env,run):
 output.mkdir();identity='opensmell-esp32-dry-load-001'
 node_path=str(compiler.parent) if os.name=='nt' else str(output/'empty-path')
 assert all(shutil.which(n,path=node_path) is None for n in ('python','python3','py'))
 no_python={**env,'PATH':node_path}
 inputs=output/'caller-inputs';inputs.mkdir()
 graph=inputs/'source.osmell';graph.write_bytes((kit/'data/authored-scent-dossier/source.osmell').read_bytes())
 for name in ('a','b'):shutil.copyfile(kit/f'native-scent-policy-{name}.json',inputs/f'{name}.json')
 source={p.name:p.read_bytes() for p in inputs.iterdir()}
 initial=output/'prepared';dossier=output/'moved dossier'
 command=[node,kit/'prepare_native_scent.cjs','--graph',graph,'--policy-a',inputs/'a.json','--policy-b',inputs/'b.json','--output-directory',initial]
 run(command,environment=no_python);initial.rename(dossier);shutil.rmtree(inputs)
 # Independent Python recompilation of Node-produced fixed files, no original paths.
 run([python,'-I','-c',"from opensmell.experimental.experiment_run import load_prepared_experiment;import sys;load_prepared_experiment(sys.argv[1])",dossier])
 before={p.name:p.read_bytes() for p in dossier.iterdir()}
 cli=[node,kit/'node_modules/@opensmell/graph-reader/experiment-cli.cjs']
 native_command=json.dumps([str(host),'--realtime','--simulate-enable'])
 run([*cli,dossier,'--software-command-json',native_command,'--expected-device-id',identity,'--output',output/'complete.json'],environment=no_python)
 complete=json.loads((output/'complete.json').read_bytes())
 assert [s['state'] for s in complete['steps']]==['completed']*3
 assert len(set(s['request_id'] for s in complete['steps']))==3
 assert base64.b64decode(complete['prepared_experiment']['retained_inputs']['source.osmell']['data'])==source['source.osmell']
 profiles=json.loads((dossier/'profiles.json').read_bytes())['profiles']
 for i,key in enumerate(('first','second','third'),1):
  p=json.loads(base64.b64decode(profiles[key]['prepared']['data']))
  assert base64.b64decode(p['policy']['data'])==source['b.json' if key=='second' else 'a.json']
  assert base64.b64decode(complete['steps'][i-1]['input']['data'])==before[f'plan-{i:03d}.json']
 for action,states in [('stop-second',['completed','stopped','not_attempted']),('lose-second',['completed','unknown','not_attempted']),('refuse-unarmed',['rejected','not_attempted','not_attempted'])]:
  run([node,kit/'try_native_experiment.cjs',dossier,'--native-host',host,'--expected-device-id',identity,'--action',action,'--output',output/(action+'.json')],expected=1,environment=no_python)
  assert [s['state'] for s in json.loads((output/(action+'.json')).read_bytes())['steps']]==states
 # Existing-output collision through normal CLI must not invoke even an explicit spy.
 spy=output/'unexpected-child';spy_command=json.dumps([str(node),'-e',"require('node:fs').writeFileSync("+json.dumps(str(spy))+",'bad')"])
 run([*cli,dossier,'--software-command-json',spy_command,'--expected-device-id',identity,'--output',output/'complete.json'],expected=2,environment=no_python)
 assert not spy.exists() and {p.name:p.read_bytes() for p in dossier.iterdir()}==before
 # Separate deterministic native process with fake time and GPIO; not receipt telemetry.
 run([python,'-I','-c',r'''
import json,sys
from pathlib import Path
from opensmell.experimental.native_replay import _NativePipe
pipe=_NativePipe(Path(sys.argv[1]));d=Path(sys.argv[2]);trace=[];duties=[]
def exchange(req):
 line=req if isinstance(req,str) else json.dumps(req)
 raw,value=pipe.exchange(line+'\n');trace.append({'request_line':line+'\n','response_line':raw});return value
try:
 exchange('!enable 0');exchange('!enable 1')
 caps=exchange({'protocol_version':'0.1','type':'get_capabilities'})
 assert caps['device_id']=='opensmell-esp32-dry-load-001' and caps['max_duration']==5
 for i,pwm in [(1,64),(2,191),(3,64)]:
  p=json.loads((d/f'plan-{i:03d}.json').read_bytes())['plan']
  reply=exchange({'protocol_version':'0.1','type':'render','duration':p['duration'],'commands':p['commands']});assert reply['type']=='ok'
  pins=exchange('!pins')['host_pwm'];assert pins==[pwm,0,0];duties.append(pins)
  exchange('!advance 1000')
  assert exchange({'type':'execution_status','profile':'local-simulator-lifecycle-v1','execution_id':reply['execution_id']})['state']=='completed'
  assert exchange('!pins')['host_pwm']==[0,0,0]
finally:pipe.close()
Path(sys.argv[3]).write_text(json.dumps({'scope':'Separate deterministic actual-sketch replay with fake GPIO/time; not receipt telemetry or ESP32 execution','physical_validation':False,'capabilities':caps,'duties':duties,'trace':trace},indent=2)+'\n')
''',host,dossier,output/'pins.json'])
 result={'result':'passed','physical_validation':False,'node_prepare_without_python':True,'python_independent_revalidation':True,'moved_original_inputs_removed':True,'exact_original_policies_plans':True,'complete_stop_loss_unarmed':True,'distinct_request_ids':True,'collision_no_child':True,'separate_mock_PWM':[64,191,64]}
 (output/'result.json').write_text(json.dumps(result,indent=2)+'\n');return result
