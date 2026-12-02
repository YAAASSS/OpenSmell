"""Extracted native quantitative recipe proof, called by the existing kit gate."""
import base64
import json
import os
from pathlib import Path
import shutil


def verify(kit, host, compiler, python, node, output, env, run):
    output.mkdir()
    core = kit/'caller-core.osmell'
    profile = kit/'caller-profile.json'
    shutil.copyfile(kit/'data/core_perceptual_only.osmell', core)
    shutil.copyfile(kit/'native/hardware/esp32/dry_load_quantitative_profile.json', profile)
    prepare = [python, '-I', 'prepare_native_quantitative.py', '--core', core,
               '--representation-index', '0', '--profile', profile]
    run([*prepare, '--duration', '1', '--output', 'prepared-native'])
    shutil.move(kit/'prepared-native', kit/'moved-native')
    # Inclusive policy bounds; never execute boundary trials just to spend time.
    for value in ('.1', '5'):
        run([*prepare, '--duration', value, '--output', 'boundary-'+value])
    for value in ('.099', '5.001'):
        run([*prepare, '--duration', value, '--output', 'invalid-'+value], expected=1)
        assert not (kit/('invalid-'+value)).exists()
    run([python, '-I', '-c', r'''
import hashlib,json,shutil
from pathlib import Path
from opensmell.experimental.experiment import prepare_experiment
root=Path('moved-native')
# A self-consistent supplied policy allows the LAST trial beyond live firmware.
profile=json.loads((root/'profile.json').read_bytes());profile['capabilities']['max_duration']=6
csv=(root/'trials.csv').read_bytes()
lines=csv.decode().splitlines();cells=lines[-1].split(',');cells[2]='5.1';lines[-1]=','.join(cells)
prepare_experiment(('\r\n'.join(lines)+'\r\n').encode(),(root/'source.osmell').read_bytes(),json.dumps(profile).encode(),'live-duration')
shutil.copytree(root,'stale-native');f=Path('stale-native/plan-003.json');p=json.loads(f.read_bytes());p['plan']['commands'][0]['intensity']=.8
raw=(json.dumps(p)+'\n').encode();f.write_bytes(raw)
m=Path('stale-native/experiment.json');d=json.loads(m.read_bytes());d['files'][f.name].update(sha256=hashlib.sha256(raw).hexdigest(),byte_count=len(raw));m.write_text(json.dumps(d))
'''])
    core.unlink();profile.unlink()
    assert not (kit/'prepared-native').exists()
    shutil.copytree(kit/'moved-native', output/'dossier')
    # Windows MinGW executables require their declared runtime DLL directory.
    # Keep only that explicit directory, not the inherited Python-rich PATH.
    node_path = str(compiler.parent) if os.name == 'nt' else str(kit/'no-python-on-path')
    assert all(shutil.which(name, path=node_path) is None for name in ('python', 'python3', 'py'))
    node_env = {**env, 'PATH':node_path}
    cli = [node, kit/'node_modules/@opensmell/graph-reader/experiment-cli.cjs']
    identity = 'opensmell-esp32-dry-load-001'
    command = json.dumps([str(host), '--realtime', '--simulate-enable'])
    run([*cli, 'moved-native', '--software-command-json', command,
         '--expected-device-id', identity, '--output', output/'complete.json'], environment=node_env)
    for action, states in [
        ('stop-second',['completed','stopped','not_attempted']),
        ('lose-second',['completed','unknown','not_attempted']),
        ('refuse-unarmed',['rejected','not_attempted','not_attempted']),
    ]:
        run([node, 'try_native_experiment.cjs', 'moved-native', '--native-host', host,
             '--expected-device-id', identity, '--action', action, '--output', output/(action+'.json')], expected=1, environment=node_env)
        assert [s['state'] for s in json.loads((output/(action+'.json')).read_bytes())['steps']]==states
    complete=json.loads((output/'complete.json').read_bytes())
    assert [s['state'] for s in complete['steps']]==['completed']*3
    for name in ('experiment.json','source.osmell','profile.json','trials.csv'):
        snapshot=complete['prepared_experiment']['manifest'] if name=='experiment.json' else complete['prepared_experiment']['retained_inputs'][name]
        assert base64.b64decode(snapshot['data'])==(kit/'moved-native'/name).read_bytes()
    for index,step in enumerate(complete['steps'],1):
        raw=(kit/'moved-native'/f'plan-{index:03d}.json').read_bytes()
        assert base64.b64decode(step['input']['data'])==raw
        assert json.loads(raw)['plan']['commands']==[{'channel':0,'intensity':.25}]
    # Actual installed CLI preflight and output collision: an explicit spy must
    # never start, even with manifest-consistent corruption of a late plan.
    spy=output/'unexpected-child'
    spy_command=json.dumps([str(node),'-e',"require('node:fs').writeFileSync("+json.dumps(str(spy))+",'bad')"])
    before=(output/'complete.json').read_bytes()
    run([*cli,'moved-native','--software-command-json',spy_command,'--expected-device-id',identity,'--output',output/'complete.json'],expected=2,environment=node_env)
    run([*cli,'stale-native','--software-command-json',spy_command,'--expected-device-id',identity,'--output',output/'stale.json'],expected=1,environment=node_env)
    # Same collision guard on the included API client.
    run([node,'try_native_experiment.cjs','moved-native','--native-host',host,'--expected-device-id',identity,'--action','complete','--output',output/'complete.json'],expected=1,environment=node_env)
    assert not spy.exists() and not (output/'stale.json').exists() and (output/'complete.json').read_bytes()==before
    (kit/'live-native.cjs').write_text(r'''
const fs=require('node:fs'),assert=require('node:assert/strict');
const {runPreparedExperiment}=require('@opensmell/graph-reader/experiment');
const {LifecycleClient,ProcessTransport}=require('@opensmell/lifecycle-client');
(async()=>{
 let renders=0;const [host,out]=process.argv.slice(2),id='opensmell-esp32-dry-load-001';
 const r=await runPreparedExperiment('live-duration',()=>{
   const t=new ProcessTransport([host,'--realtime','--simulate-enable']);
   const exchange=t.exchange.bind(t);t.exchange=req=>{if(req.type==='render')renders++;return exchange(req);};
   return LifecycleClient.connect(t,{expectedDeviceId:id});
 },{expectedDeviceId:id});
 assert.equal(r.status,'incompatible');assert.equal(renders,0);
 assert.deepEqual(r.steps.map(s=>s.state),['not_attempted','not_attempted','not_attempted']);
 fs.writeFileSync(out,JSON.stringify({report:r,render_count:renders}));
})().catch(e=>{console.error(e);process.exitCode=1;});
''')
    run([node,'live-native.cjs',host,output/'live-duration.json'],environment=node_env)
    # Separate deterministic native harness replay of the retained first plan.
    # Never presented as telemetry from the real-time Node executions above.
    run([python,'-I','-c',r'''
import json,sys
from pathlib import Path
from opensmell.experimental.native_replay import _NativePipe
p=json.loads(Path('moved-native/plan-001.json').read_bytes())['plan'];pipe=_NativePipe(Path(sys.argv[1]));trace=[]
def exchange(request):
 line=request if isinstance(request,str) else json.dumps(request)
 raw,reply=pipe.exchange(line+'\n');trace.append({'request_line':line+'\n','response_line':raw});return reply
try:
 exchange('!enable 0')
 exchange('!enable 1')
 accepted=exchange({'protocol_version':'0.1','type':'render','duration':p['duration'],'commands':p['commands']});assert accepted['type']=='ok'
 assert exchange('!pins')['host_pwm']==[64,0,0]
 exchange('!advance 1000')
 assert exchange({'type':'execution_status','profile':'local-simulator-lifecycle-v1','execution_id':accepted['execution_id']})['state']=='completed'
 assert exchange('!pins')['host_pwm']==[0,0,0]
finally:pipe.close()
Path(sys.argv[2]).write_text(json.dumps({'physical_validation':False,'scope':'Separate deterministic replay of retained first CH0 plan; mock PWM/clock, not Node receipt telemetry','plan':p,'transcript':trace},indent=2)+'\n')
''',host,output/'pins.json'])
    result={'result':'passed','physical_validation':False,'installed_node_no_python_on_path':True,'native_runtime_path':node_path if os.name=='nt' else None,
            'moved_dossier_original_copies_removed':True,'exact_snapshots':True,
            'completion':['completed']*3,'stop':['completed','stopped','not_attempted'],
            'unknown':['completed','unknown','not_attempted'],'unarmed_refusal':['rejected','not_attempted','not_attempted'],
            'late_live_duration_mismatch_render_count':0,'stale_no_child':True,'collision_preserves_report':True,
            'duration_inclusive_bounds':[.1,5],'outside_duration_no_dossier':[.099,5.001],
            'pins_scope':'Separate deterministic replay: CH0=64 then all zero; mock GPIO only'}
    (output/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    return result
