"""Installed Python dossier -> installed independent Node preflight/software consumer."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import venv
from .npm_command import npm_command
from .comparison_proof import verify as verify_comparison


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('wheel',type=Path);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();root=Path(__file__).resolve().parents[1];wheel=a.wheel.resolve(strict=True)
    output=a.output.resolve();output.mkdir(parents=True,exist_ok=False)
    result={'result':'incomplete','physical_validation':False,'python_dependency_scope':'Inherited build dependencies; not clean closure'}
    def save():(output/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    save()
    with tempfile.TemporaryDirectory(prefix='opensmell-node-dossier-') as tmp:
        work=Path(tmp).resolve();venv.EnvBuilder(with_pip=True,system_site_packages=True).create(work/'venv')
        py=work/'venv'/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
        env={k:v for k,v in os.environ.items() if k not in {'PYTHONPATH','PYTHONHOME','NODE_PATH','NODE_OPTIONS'}}
        def run(args,code=0,environment=env,expected=None):
            if expected is not None:code=expected
            r=subprocess.run(list(map(str,args)),cwd=work,env=environment,capture_output=True,timeout=90)
            assert r.returncode==code,(args,r.returncode,r.stdout[-1800:],r.stderr[-1800:]);return r.stdout
        run([py,'-m','pip','install','--no-index','--no-deps','--ignore-installed',wheel])
        location=run([py,'-I','-c','import opensmell;print(opensmell.__file__)']).decode().strip()
        assert Path(location).is_relative_to(work/'venv')
        npm=npm_command();node=Path(shutil.which('node')).resolve();assert npm
        (work/'package.json').write_text('{"private":true}')
        packs=[]
        for package in ('javascript','lifecycle-client'):
            packed=json.loads(run([*npm,'pack',root/'packages'/package,'--ignore-scripts','--json','--pack-destination',work]))[0]
            packs.append(work/packed['filename'])
        run([*npm,'install','--offline','--ignore-scripts','--no-audit','--no-fund','--package-lock=false',*packs])
        core=(root/'examples/core_perceptual_only.osmell').read_bytes().replace(b'36893488147419103232',b'36893488147419103233')
        (work/'caller.osmell').write_bytes(core);(work/'caller-profile.json').write_bytes((root/'examples/offline_core_perceptual_profile.json').read_bytes())
        setup=r'''
import csv,hashlib,io,json,shutil
from copy import deepcopy
from pathlib import Path
from opensmell.experimental.core_planning import project_core_selection
from opensmell.experimental.experiment import prepare_experiment,prepare_experiment_profiles
from opensmell.experimental.experiment_run import load_prepared_experiment
core=Path('caller.osmell').read_bytes();graph,subject=project_core_selection(core,0)
graph_raw=(json.dumps(graph,indent=3)+'\r\n').encode()
profile=json.loads(Path('caller-profile.json').read_bytes())
profile['org.example.future']={'odd':2**65+1,'floats':[1.0,-0.0,1e-7,1e20],'unicode':{'😀':1,'\ue000':2},'control':'\x7f'}
csv_file=io.StringIO(newline='');w=csv.writer(csv_file);w.writerow(['trial_id','resource_id','duration','caller_note'])
for name,duration,note in [('first',.1,'caller\nmultiline, "quoted"'),('second',1.0,'zero is measured'),('third',.1,'opaque')]:w.writerow([name,subject,duration,note])
table=csv_file.getvalue().encode()
profiles={'format':'org.opensmell.experimental.trial-profiles','version':'0.1','profiles':{name:deepcopy(profile) for name in ('first','second','third')}}
profiles['profiles']['second']['bindings'][0]['channel']=2;profiles['profiles']['second']['bindings'][2]['channel']=0
bundle=json.dumps(profiles,indent=3,ensure_ascii=True).encode()
prepare_experiment_profiles(table,graph_raw,bundle,'original')
shutil.move('original','moved dossier');load_prepared_experiment('moved dossier')
prepare_experiment(table,graph_raw,json.dumps(profile).encode(),'shared')
ordinary={'format':graph['format'],'version':'0.1','resources':[{'id':'ordinary','type':'observation','stimulus':{'resource_id':'unresolved'},'results':[{'scheme':graph['resources'][0]['scheme'],'data':graph['resources'][0]['data']}]}]}
prepare_experiment(table.replace(subject.encode(),b'ordinary'),json.dumps(ordinary).encode(),json.dumps(profile).encode(),'graph-only')
load_prepared_experiment('graph-only')
import os
if os.name!='nt':
 shutil.copytree('moved dossier','symlink');Path('symlink/plan-003.json').unlink();Path('symlink/plan-003.json').symlink_to('../moved dossier/plan-003.json')
# Extra passive root metadata, including a large odd integer, remains retained.
m=Path('moved dossier/experiment.json');d=json.loads(m.read_bytes());d['org.example.future']={'odd':2**65+1};m.write_text(json.dumps(d,indent=2))
for name,modify in [
 ('stale',lambda d:d['plan']['commands'][0].update(intensity=.1)),
 ('float-channel',lambda d:d['plan']['commands'][0].update(channel=0.0)),
 ('profile',lambda d:d['profile']['document']['bindings'][0].update(channel=99)),
 ('source',lambda d:d['source']['document']['resources'][0]['data']['measurements'][0].update(value=3)),
 ('trial',lambda d:d['org.opensmell.experimental.trial']['record'].update(caller_note='changed')),
 ('request',lambda d:d['request'].update(resource_id='wrong')),
]:
 shutil.copytree('moved dossier',name);file=Path(name)/'plan-003.json';data=json.loads(file.read_bytes());modify(data);raw=(json.dumps(data)+'\n').encode();file.write_bytes(raw)
 manifest=Path(name)/'experiment.json';data=json.loads(manifest.read_bytes());data['files']['plan-003.json'].update(sha256=hashlib.sha256(raw).hexdigest(),byte_count=len(raw));manifest.write_text(json.dumps(data))
shutil.copytree('moved dossier','path');m=Path('path/experiment.json');d=json.loads(m.read_bytes());d['trials'][2]['plan_file']='../../outside';m.write_text(json.dumps(d))
shutil.copytree('moved dossier','hash');f=Path('hash/trials.csv');f.write_bytes(f.read_bytes()+b'\n')
# Late live mismatch: preparation valid under supplied profile, endpoint lacksCH9.
live=deepcopy(profiles);live['profiles']['third']['bindings'][0]['channel']=9
live['profiles']['third']['capabilities']['channels'].append({'channel':9,'min_intensity':0,'max_intensity':1})
prepare_experiment_profiles(table,graph_raw,json.dumps(live).encode(),'live')
Path('caller.osmell').unlink();Path('caller-profile.json').unlink()
'''
        run([py,'-I','-c',setup])
        # Copy a genuinely independent endpoint and add explicitly chosen software faults.
        device=(root/'examples/lifecycle_adapter/device.cjs').read_text()
        device=device.replace("let execution = null;","let execution = null;\nlet renders=0;const fs=require('node:fs');")
        device=device.replace("if (m.type === 'render') {","""if (m.type === 'render') {
    renders++;fs.appendFileSync(process.argv[3],String(renders)+'\\n');
    if(renders===2 && process.argv[2]==='reject') reject('busy','Deliberate software refusal');
    if(renders===2 && process.argv[2]==='unknown') process.exit(0);""")
        (work/'device.cjs').write_text(device)
        (work/'preflight.cjs').write_text(r'''
const fs=require('node:fs'),assert=require('node:assert/strict');
const cp=require('node:child_process');for(const k of ['spawn','spawnSync','exec','execSync','execFile','execFileSync','fork'])cp[k]=()=>{throw Error('No process during preflight')};
const {loadPreparedExperiment,runPreparedExperiment}=require('@opensmell/graph-reader/experiment');
(async()=>{
 const x=await loadPreparedExperiment('moved dossier');assert.deepEqual(x.trials.map(t=>t.trial_id),['first','second','third']);
 assert.equal(x.trials[0].record.caller_note,'caller\nmultiline, "quoted"');
 assert.deepEqual(Buffer.from(x.plans[0]),fs.readFileSync('moved dossier/plan-001.json'));
 const before=x.plans[0][0];x.plans[0][0]=0;assert.equal((await loadPreparedExperiment('moved dossier')).plans[0][0],before);
 await loadPreparedExperiment('shared');
 const invalid=['stale','float-channel','profile','source','trial','request','path','hash','graph-only'];if(fs.existsSync('symlink'))invalid.push('symlink');
 for(const name of invalid){
   let calls=0;await assert.rejects(runPreparedExperiment(name,async()=>{calls++;throw Error('must not connect')},{expectedDeviceId:'opensmell-node-simulator-001'}));assert.equal(calls,0);
 }
 console.log(JSON.stringify({preflight:'passed',invalid_before_factory:invalid.length,shared_and_per_trial:true}));
})().catch(e=>{console.error(e);process.exitCode=1;});
''')
        node_env={**env,'PATH':str(work/'no-python-on-path')}
        run([node,work/'preflight.cjs'],environment=node_env)
        (work/'esm.mjs').write_text("import {loadPreparedExperiment} from '@opensmell/graph-reader/experiment';if((await loadPreparedExperiment('moved dossier')).plans.length!==3)throw Error('ESM');")
        run([node,work/'esm.mjs'],environment=node_env)
        cli=work/'node_modules/@opensmell/graph-reader/experiment-cli.cjs';cli_command=[node,cli];cli_env=node_env
        if os.name!='nt':
            bin_dir=work/'node-only-bin';bin_dir.mkdir();(bin_dir/'node').symlink_to(node)
            cli_command=[work/'node_modules/.bin/opensmell-run-experiment-js'];cli_env={**env,'PATH':str(bin_dir)}
        identity='opensmell-node-simulator-001'
        for mode,states,code in [('complete',['completed']*3,0),('reject',['completed','rejected','not_attempted'],1),('unknown',['completed','unknown','not_attempted'],1)]:
            log=output/(mode+'-renders.log');receipt=output/(mode+'.json')
            command=json.dumps([str(node),str(work/'device.cjs'),mode,str(log)])
            run([*cli_command,work/'moved dossier','--software-command-json',command,'--expected-device-id',identity,'--output',receipt],code,cli_env)
            report=json.loads(receipt.read_bytes());assert [s['state'] for s in report['steps']]==states
            assert [s['trial_id'] for s in report['steps']]==['first','second','third']
            assert base64.b64decode(report['prepared_experiment']['manifest']['data'])==(work/'moved dossier/experiment.json').read_bytes()
            assert base64.b64decode(report['prepared_experiment']['retained_inputs']['source.osmell']['data'])==(work/'moved dossier/source.osmell').read_bytes()
            assert base64.b64decode(report['prepared_experiment']['retained_inputs']['profiles.json']['data'])==(work/'moved dossier/profiles.json').read_bytes()
            assert base64.b64decode(report['steps'][0]['input']['data'])==(work/'moved dossier/plan-001.json').read_bytes()
            assert len(log.read_text().splitlines())==(3 if mode=='complete' else 2)
        spy=output/'must-not-launch';spy_command=json.dumps([str(node),'-e',"require('node:fs').writeFileSync("+json.dumps(str(spy))+",'bad')"])
        collision=output/'complete.json';before=collision.read_bytes()
        run([*cli_command,work/'moved dossier','--software-command-json',spy_command,'--expected-device-id',identity,'--output',collision],2,cli_env)
        assert not spy.exists() and collision.read_bytes()==before
        run([*cli_command,work/'stale','--software-command-json',spy_command,'--expected-device-id',identity,'--output',output/'invalid.json'],1,cli_env)
        assert not spy.exists() and not (output/'invalid.json').exists()
        (work/'stop.cjs').write_text(r'''
const fs=require('node:fs'),{LifecycleClient,ProcessTransport}=require('@opensmell/lifecycle-client');
const {runPreparedExperiment}=require('@opensmell/graph-reader/experiment');
(async()=>{
 const [node,device,log,out]=process.argv.slice(2);
 const r=await runPreparedExperiment('moved dossier',()=>LifecycleClient.connect(new ProcessTransport([node,device,'complete',log]),{expectedDeviceId:'opensmell-node-simulator-001'}),{
 expectedDeviceId:'opensmell-node-simulator-001',stopRequested:r=>r.steps[1].state==='accepted'});
 if(r.status!=='stopped'||r.steps[2].state!=='not_attempted')throw Error('Stop');
 fs.writeFileSync(out,JSON.stringify(r));
 const live=await runPreparedExperiment('live',()=>LifecycleClient.connect(new ProcessTransport([node,device,'complete',log+'.live']),{expectedDeviceId:'opensmell-node-simulator-001'}),{expectedDeviceId:'opensmell-node-simulator-001'});
 if(live.status!=='incompatible'||fs.existsSync(log+'.live'))throw Error('Late live mismatch sent a render');
 const connect=suffix=>()=>LifecycleClient.connect(new ProcessTransport([node,device,'complete',log+suffix]),{expectedDeviceId:'opensmell-node-simulator-001'});
 const pending=await runPreparedExperiment('moved dossier',connect('.pending'),{expectedDeviceId:'opensmell-node-simulator-001',onProgress:r=>{if(r.steps[1].state==='pending')throw Error('deliberate persistence failure before second send');}});
 if(pending.status!=='incomplete'||pending.steps[1].state!=='not_attempted'||pending.steps[1].execution||fs.readFileSync(log+'.pending','utf8').trim()!=='1')throw Error('Pending callback misattributed prior execution');
 const accepted=await runPreparedExperiment('moved dossier',connect('.accepted'),{expectedDeviceId:'opensmell-node-simulator-001',onProgress:r=>{if(r.steps[0].state==='accepted')throw Error('deliberate persistence failure after acceptance');}});
 if(accepted.status!=='unknown'||accepted.steps[0].state!=='unknown'||accepted.steps[1].state!=='not_attempted')throw Error('Accepted callback falsely completed');
 const raced=await runPreparedExperiment('moved dossier',async()=>{const c=await connect('.race')();const stop=c.stop.bind(c);c.stop=async id=>{await new Promise(r=>setTimeout(r,1100));return stop(id);};return c;},{expectedDeviceId:'opensmell-node-simulator-001',stopRequested:r=>r.steps[1].state==='accepted'});
 if(raced.status!=='stopped'||raced.steps[1].state!=='completed'||raced.steps[2].state!=='not_attempted')throw Error('Stop race sent tail or rewrote observed completion');
})().catch(e=>{console.error(e);process.exitCode=1;});
''')
        run([node,work/'stop.cjs',node,work/'device.cjs',output/'stop-renders.log',output/'stop.json'],environment=node_env)
        for name,source in {'data/synthetic_keller.csv':'examples/synthetic_keller.csv','data/synthetic_keller_source.json':'examples/synthetic_keller_source.json','profiles/comparison.json':'examples/offline_comparison_profile.json','prepare_comparison.py':'examples/developer_kit/prepare_comparison.py'}.items():
            target=work/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((root/source).read_bytes())
        result['comparison']=verify_comparison(work,[str(node),str(work/'device.cjs'),'complete',str(output/'comparison-traffic.log')],identity,py,node,output/'comparison',env,run,node_env)
        result.update(result='passed',installed_python_preparation=True,installed_packed_node_no_python=True,shared_per_trial=True,cjs_esm_cli=True,invalid_before_factory=10 if os.name!='nt' else 9,
            completion=['completed']*3,stop=[s['state'] for s in json.loads((output/'stop.json').read_bytes())['steps']],refusal=['completed','rejected','not_attempted'],unknown=['completed','unknown','not_attempted'],
            exact_snapshots=True,original_paths_removed=True,collision_no_child=True,late_live_mismatch_no_render=True,callback_failure_scope=True,stop_completion_race_halts_tail=True)
        save();print(json.dumps(result,indent=2))


if __name__=='__main__':main()
