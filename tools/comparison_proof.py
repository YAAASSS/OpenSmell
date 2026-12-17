"""Installed public comparison recipe proof, shared by Node and extracted native gates."""
import base64
import json
from pathlib import Path
import shutil
from .node_trial_analysis_proof import verify as verify_analysis


def verify(kit,command,identity,python,node,output,env,run,node_env):
    output.mkdir()
    run([python,'-I','-m','opensmell','import-keller-cohort','data/synthetic_keller.csv','--rows','1','2','--source','data/synthetic_keller_source.json','--output','comparison-cohort.osmell'])
    raw=(kit/'comparison-cohort.osmell').read_bytes();graph=json.loads(raw)
    graph['future']={'odd':2**70+1,'unknown':[None,True]}
    raw=(json.dumps(graph,indent=3)+'\r\n').encode();(kit/'comparison-cohort.osmell').write_bytes(raw)
    observations=[r['observation_id'] for r in graph['org.opensmell.experimental.perceptual-csv-cohort']['results']]
    run([python,'prepare_comparison.py','--cohort','comparison-cohort.osmell','--observation',observations[0],'1','urn:caller:A','--observation',observations[0],'1','urn:caller:B','--profile','profiles/comparison.json','--duration','1','--output','not-two-observations'],expected=1)
    assert not (kit/'not-two-observations').exists()
    args=[]
    for i,oid in enumerate(observations):args+=['--observation',oid,'1','urn:caller:comparison:'+str(i)]
    run([python,'prepare_comparison.py','--cohort','comparison-cohort.osmell',*args,'--profile','profiles/comparison.json','--duration','1','--output','comparison-original'])
    for i,oid in enumerate(observations):
        run([python,'-I','-m','opensmell','export-observation-core','comparison-cohort.osmell','--observation-id',oid,'--result-index','1','--odor-id','urn:caller:comparison:'+str(i),'--output',f'comparison-{i}.osmell'])
    combine=[python,'-I','-m','opensmell','combine-core-selections','--selection','comparison-0.osmell','0','--selection','comparison-1.osmell','0']
    run([*combine,'--output','comparison-set.osmell'])
    expected=json.loads((kit/'comparison-set.osmell').read_bytes())
    assert expected==json.loads((kit/'comparison-original/source.osmell').read_bytes())
    selection_key='org.opensmell.experimental.core-perceptual-selections'
    for selection in expected[selection_key]['selections']:
        core=json.loads(base64.b64decode(selection['source']['data']))
        assert base64.b64decode(core['org.opensmell.experimental.observation-core-export']['source']['data'])==raw
    before=(kit/'comparison-set.osmell').read_bytes();run([*combine,'--output','comparison-set.osmell'],expected=2)
    assert (kit/'comparison-set.osmell').read_bytes()==before
    bad=combine.copy();bad[-1]='99';run([*bad,'--output','invalid-comparison-set.osmell'],expected=1)
    assert not (kit/'invalid-comparison-set.osmell').exists()
    # Normal installed prepare-experiment CLI also consumes the composed graph.
    run([python,'-I','-m','opensmell','prepare-experiment','comparison-original/trials.csv','--graph','comparison-set.osmell','--profile','profiles/comparison.json','--output-directory','comparison-cli'])
    cli_plan=json.loads((kit/'comparison-cli/plan-002.json').read_bytes());sdk_plan=json.loads((kit/'comparison-original/plan-002.json').read_bytes())
    assert cli_plan['plan']==sdk_plan['plan'] and cli_plan['source']['document']==sdk_plan['source']['document']
    shutil.move(kit/'comparison-original',kit/'comparison moved')
    run([python,'-I','-c',r'''
import hashlib,json,shutil
from pathlib import Path
from opensmell.experimental.experiment import prepare_experiment_profiles
p=Path('comparison moved');profile=json.loads((p/'profile.json').read_bytes())
bundle={'format':'org.opensmell.experimental.trial-profiles','version':'0.1','profiles':{k:json.loads(json.dumps(profile)) for k in ('first','second','third')}}
bundle['profiles']['third']['bindings'][0]['channel']=9;bundle['profiles']['third']['capabilities']['channels'].append({'channel':9,'min_intensity':0,'max_intensity':1})
prepare_experiment_profiles((p/'trials.csv').read_bytes(),(p/'source.osmell').read_bytes(),json.dumps(bundle).encode(),'comparison-live')
# Self-consistent inventory edits cannot replace the original selected Core data.
for name,modify in [('selection',lambda d:d['source']['document']['org.opensmell.experimental.core-perceptual-selections']['selections'][1].update(representation_index=99)),('plan',lambda d:d['plan']['commands'][0].update(intensity=.1))]:
 root=Path('comparison-stale-'+name);shutil.copytree(p,root);f=root/'plan-003.json';v=json.loads(f.read_bytes());modify(v);b=json.dumps(v).encode();f.write_bytes(b)
 m=root/'experiment.json';v=json.loads(m.read_bytes());v['files'][f.name].update(sha256=hashlib.sha256(b).hexdigest(),byte_count=len(b));m.write_text(json.dumps(v))
'''])
    run([python,'-I','-c',r'''
import hashlib,json,shutil
from pathlib import Path
r=Path('comparison-stale-composition');shutil.copytree('comparison moved',r)
f=r/'source.osmell';d=json.loads(f.read_bytes());d['resources'][1]['data']['measurements'][0]['value']=99;raw=json.dumps(d).encode();f.write_bytes(raw)
m=r/'experiment.json';v=json.loads(m.read_bytes());v['files']['source.osmell']={'sha256':hashlib.sha256(raw).hexdigest(),'byte_count':len(raw)}
for p in r.glob('plan-*.json'):
 a=json.loads(p.read_bytes());a['source'].update(document=d,sha256=hashlib.sha256(raw).hexdigest());b=json.dumps(a).encode();p.write_bytes(b);v['files'][p.name]={'sha256':hashlib.sha256(b).hexdigest(),'byte_count':len(b)}
m.write_text(json.dumps(v))
'''])
    for name in ('comparison-cohort.osmell','comparison-0.osmell','comparison-1.osmell','comparison-set.osmell'):(kit/name).unlink()
    shutil.copytree(kit/'comparison moved',output/'dossier')
    cli=[node,kit/'node_modules/@opensmell/graph-reader/experiment-cli.cjs']
    run([*cli,'comparison moved','--software-command-json',json.dumps(command),'--expected-device-id',identity,'--output',output/'complete.json'],environment=node_env)
    report=json.loads((output/'complete.json').read_bytes());assert [s['state'] for s in report['steps']]==['completed']*3
    run([python,'-I','-m','opensmell','run-experiment','comparison moved','--software-command-json',json.dumps(command),'--expected-device-id',identity,'--action','complete','--output',output/'python-complete.json'])
    py_report=json.loads((output/'python-complete.json').read_bytes());assert [s['state'] for s in py_report['sequence']['steps']]==['completed']*3
    for i,value in enumerate((.26,.8,.26),1):
        b=(kit/'comparison moved'/f'plan-{i:03d}.json').read_bytes()
        assert json.loads(b)['plan']['commands']==[{'channel':0,'intensity':value}]
        assert base64.b64decode(report['steps'][i-1]['input']['data'])==b
    retained=report['prepared_experiment']['retained_inputs']
    assert base64.b64decode(retained['source.osmell']['data'])==(kit/'comparison moved/source.osmell').read_bytes()
    (kit/'comparison-run.cjs').write_text(r'''
const fs=require('node:fs'),assert=require('node:assert/strict');
const {runPreparedExperiment}=require('@opensmell/graph-reader/experiment');
const {LifecycleClient,ProcessTransport}=require('@opensmell/lifecycle-client');
(async()=>{
 const [cmd,id,out]=process.argv.slice(2),command=JSON.parse(cmd);let client,renders;
 async function attempt(dir,mode){
   renders=0;return runPreparedExperiment(dir,async()=>{
     const transport=new ProcessTransport(command),exchange=transport.exchange.bind(transport);
     transport.exchange=req=>{if(req.type==='render'&&++renders===2&&mode==='refuse')return Promise.resolve({protocol_version:'0.1',type:'error',code:'busy',message:'Deliberate software wrapper refusal'});return exchange(req);};
     client=await LifecycleClient.connect(transport,{expectedDeviceId:id});return client;
   },{expectedDeviceId:id,stopRequested:r=>mode==='stop'&&r.steps[1].state==='accepted',onProgress:r=>{if(mode==='lose'&&r.steps[1].state==='accepted')client.close();}});
 }
 for(const [mode,states]of [['stop',['completed','stopped','not_attempted']],['lose',['completed','unknown','not_attempted']],['refuse',['completed','rejected','not_attempted']]]){
   const r=await attempt('comparison moved',mode);assert.deepEqual(r.steps.map(s=>s.state),states);assert.equal(renders,2);fs.writeFileSync(out+'/'+mode+'.json',JSON.stringify(r));
 }
 const live=await attempt('comparison-live','complete');assert.equal(live.status,'incompatible');assert.equal(renders,0);assert.deepEqual(live.steps.map(s=>s.state),['not_attempted','not_attempted','not_attempted']);fs.writeFileSync(out+'/live.json',JSON.stringify(live));
 for(const name of ['selection','plan','composition']){let calls=0;await assert.rejects(runPreparedExperiment('comparison-stale-'+name,()=>{calls++;throw Error('must not start')},{expectedDeviceId:id}));assert.equal(calls,0);}
})().catch(e=>{console.error(e);process.exitCode=1;});
''')
    run([node,'comparison-run.cjs',json.dumps(command),identity,output],environment=node_env)
    spy=output/'unexpected-child';spy_command=json.dumps([str(node),'-e',"require('node:fs').writeFileSync("+json.dumps(str(spy))+",'bad')"])
    original=(output/'complete.json').read_bytes()
    run([*cli,'comparison moved','--software-command-json',spy_command,'--expected-device-id',identity,'--output',output/'complete.json'],expected=2,environment=node_env)
    for name in ('selection','plan','composition'):
        run([*cli,'comparison-stale-'+name,'--software-command-json',spy_command,'--expected-device-id',identity,'--output',output/(name+'.json')],expected=1,environment=node_env)
        assert not (output/(name+'.json')).exists()
    assert not spy.exists() and (output/'complete.json').read_bytes()==original
    analysis=verify_analysis(kit,python,output,raw,observations,run,software_command=command,expected_device_id=identity)
    result={'analysis':analysis,'result':'passed','physical_validation':False,'plans_CH0':[.26,.8,.26],
            'installed_python_cli_and_sdk':True,'python_execution_same_dossier':True,'installed_node_no_python_on_path':True,
            'exact_two_observation_sources':True,'opaque_large_integer_retained':True,
            'completion_stop_unknown_refusal_halt_tail':True,'late_live_mismatch_no_render':True,
            'stale_and_collision_no_child':True,'source_paths_removed':True,'repeated_observation_recipe_no_output':True,
            'refusal_scope':'Deliberate software wrapper refusal on second render, not native intrinsic refusal'}
    (output/'result.json').write_text(json.dumps(result,indent=2)+'\n');return result


def verify_native_pins(kit,host,python,output,run):
    """Separate deterministic replay, never telemetry from the Node/Python runs."""
    run([python,'-I','-c',r'''
import json,sys
from pathlib import Path
from opensmell.experimental.native_replay import _NativePipe
pipe=_NativePipe(Path(sys.argv[1]));trace=[]
def exchange(request):
 line=request if isinstance(request,str) else json.dumps(request)
 raw,reply=pipe.exchange(line+'\n');trace.append({'request_line':line+'\n','response_line':raw});return reply
try:
 exchange('!enable 0');exchange('!enable 1')
 for index,pwm in [(1,66),(2,204)]:
  p=json.loads(Path('comparison moved',f'plan-{index:03d}.json').read_bytes())['plan']
  a=exchange({'protocol_version':'0.1','type':'render','duration':p['duration'],'commands':p['commands']});assert a['type']=='ok'
  assert exchange('!pins')['host_pwm']==[pwm,0,0]
  exchange('!advance 1000')
  assert exchange({'type':'execution_status','profile':'local-simulator-lifecycle-v1','execution_id':a['execution_id']})['state']=='completed'
  assert exchange('!pins')['host_pwm']==[0,0,0]
finally:pipe.close()
Path(sys.argv[2]).write_text(json.dumps({'scope':'Separate deterministic replay of two retained plans, fake PWM/clock only; not receipt telemetry','physical_validation':False,'PWM_CH0':[66,204],'transcript':trace},indent=2)+'\n')
''',host,output/'pins.json'])
