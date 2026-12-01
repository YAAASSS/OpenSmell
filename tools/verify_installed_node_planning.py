"""Packed Node-only quantitative planning -> installed Python consistency/lifecycle proof."""
import argparse
import base64
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import venv
from .npm_command import npm_command


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('wheel',type=Path);p.add_argument('--output',required=True,type=Path)
    p.add_argument('--workbook',type=Path,help='Optional caller-supplied exact pinned publisher XLSX; no download or synthetic fallback');a=p.parse_args();root=Path(__file__).resolve().parents[1];wheel=a.wheel.resolve(strict=True)
    output=a.output.resolve();output.mkdir(parents=True,exist_ok=False)
    result={'result':'incomplete','physical_validation':False,'python_dependency_scope':'Build dependencies inherited; not a new clean Python closure proof'}
    def save():(output/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    save()
    with tempfile.TemporaryDirectory(prefix='opensmell-node-planning-') as tmp:
        work=Path(tmp).resolve();venv.EnvBuilder(with_pip=True,system_site_packages=True).create(work/'venv')
        py=work/'venv'/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
        env={k:v for k,v in os.environ.items() if k not in {'PYTHONPATH','PYTHONHOME','NODE_PATH','NODE_OPTIONS'}}
        def run(command,expected=0,environment=env):
            r=subprocess.run(list(map(str,command)),cwd=work,env=environment,capture_output=True,timeout=90)
            assert r.returncode==expected,(command,r.returncode,r.stdout[-2000:],r.stderr[-2000:]);return r.stdout
        run([py,'-m','pip','install','--no-index','--no-deps','--ignore-installed',wheel])
        location=run([py,'-I','-c','import opensmell;print(opensmell.__file__)']).decode().strip();assert Path(location).is_relative_to(work/'venv')
        node=Path(shutil.which('node')).resolve();npm=npm_command();assert npm
        packed=json.loads(run([*npm,'pack',root/'packages/javascript','--ignore-scripts','--json','--pack-destination',work]))[0]
        (work/'package.json').write_text('{"private":true}')
        run([*npm,'install','--offline','--ignore-scripts','--no-audit','--no-fund','--package-lock=false',work/packed['filename']])
        lifecycle=json.loads(run([*npm,'pack',root/'packages/lifecycle-client','--ignore-scripts','--json','--pack-destination',work]))[0]
        run([*npm,'install','--offline','--ignore-scripts','--no-audit','--no-fund','--package-lock=false',work/lifecycle['filename']])
        shutil.copyfile(root/'examples/lifecycle_client/try_core.cjs',work/'try_core.cjs')
        shutil.copyfile(root/'examples/lifecycle_adapter/device.cjs',work/'device.cjs')
        # Deliberately odd unsafe integers must survive, not merely exact powers of two.
        core=(root/'examples/core_perceptual_only.osmell').read_bytes().replace(b'36893488147419103232',b'36893488147419103233').replace(b'1180591620717411303424',b'1180591620717411303425')
        profile=(root/'examples/offline_core_perceptual_profile.json').read_bytes()
        (work/'core.osmell').write_bytes(core);(work/'profile.json').write_bytes(profile)
        guard=work/'no-child.cjs';guard.write_text("const cp=require('node:child_process');for(const k of ['spawn','spawnSync','exec','execSync','execFile','execFileSync','fork'])cp[k]=()=>{throw Error('No child allowed during Node planning')};")
        cjs=work/'caller.cjs';cjs.write_text("const fs=require('node:fs');const {planCoreBytes}=require('@opensmell/graph-reader/planning');(async()=>{const b=await planCoreBytes(fs.readFileSync('core.osmell'),fs.readFileSync('profile.json'),{representationIndex:0,duration:.1});fs.writeFileSync('node-0.json',b,{flag:'wx'});})().catch(e=>{console.error(e);process.exitCode=1});")
        esm=work/'caller.mjs';esm.write_text("import fs from 'node:fs';import {planCoreBytes} from '@opensmell/graph-reader/planning';const b=await planCoreBytes(fs.readFileSync('core.osmell'),fs.readFileSync('profile.json'),{representationIndex:1,duration:.1});fs.writeFileSync('node-1.json',b,{flag:'wx'});")
        node_env={**env,'PATH':str(work/'no-executables-on-path')}
        run([node,'--require',guard,cjs],environment=node_env);run([node,'--require',guard,esm],environment=node_env)
        cli=work/'node_modules/@opensmell/graph-reader/plan-cli.cjs'
        cli_command=[node,'--require',guard,cli];cli_env=node_env
        if os.name!='nt':
            node_bin=work/'node-only-bin';node_bin.mkdir();(node_bin/'node').symlink_to(node)
            cli_command=[work/'node_modules/.bin/opensmell-plan-core-js']
            cli_env={**env,'PATH':str(node_bin),'NODE_OPTIONS':'--require='+json.dumps(str(guard))}
        args=[*cli_command,work/'core.osmell','--representation-index','0','--profile',work/'profile.json','--duration','5','--output',work/'node-trial.json']
        run(args,environment=cli_env)
        before=(work/'node-trial.json').read_bytes();run(args,2,environment=cli_env);assert (work/'node-trial.json').read_bytes()==before
        invalid=list(args);invalid[invalid.index('--representation-index')+1]='2';invalid[-1]=work/'must-not-exist'
        run(invalid,1,environment=cli_env);assert not (work/'must-not-exist').exists()
        # Normal standalone consumer: both packed SDKs, explicit independent Node
        # simulator; no Python executable on PATH or repository module imports.
        software_output=output/'node-software'
        software_args=[node,work/'try_core.cjs',work/'core.osmell',work/'profile.json','0',json.dumps([str(node),str(work/'device.cjs')]),'opensmell-node-simulator-001',software_output]
        software=json.loads(run(software_args,environment=node_env))
        assert software['status']=='passed' and [r['state'] for r in software['results']]==['completed','stopped','unknown']
        assert (software_output/'plan-0.json').read_bytes()==(work/'node-0.json').read_bytes()
        spyflag=work/'standalone-must-not-launch'
        spycommand=json.dumps([str(node),'-e',"require('node:fs').writeFileSync("+json.dumps(str(spyflag))+",'bad')"])
        collision=list(software_args);collision[5]=spycommand
        run(collision,1,environment=node_env);assert not spyflag.exists()
        invalid_software=list(collision);invalid_software[4]='2';invalid_software[-1]=output/'invalid-software'
        run(invalid_software,1,environment=node_env);assert not spyflag.exists() and not (output/'invalid-software').exists()
        wrong_device=list(software_args);wrong_device[-2]='incorrect-device';wrong_device[-1]=output/'wrong-device'
        run(wrong_device,1,environment=node_env)
        incomplete=json.loads((output/'wrong-device/receipt.json').read_bytes())
        assert incomplete['status']=='incomplete' and not incomplete['results']
        python_cli=[py,'-I','-m','opensmell'];caps=json.loads(profile)['capabilities'];(work/'caps.json').write_text(json.dumps(caps))
        for index in (0,1):
            run([*python_cli,'plan-core',work/'core.osmell','--representation-index',str(index),'--profile',work/'profile.json','--duration','.1','--output',work/f'python-{index}.json'])
            raw=(work/f'node-{index}.json').read_bytes();artifact=json.loads(raw);reference=json.loads((work/f'python-{index}.json').read_bytes())
            assert artifact['plan']==reference['plan'] and artifact['source']['document']==reference['source']['document']
            snapshot=artifact['source']['document']['org.opensmell.experimental.core-perceptual-selection']['source']
            assert base64.b64decode(snapshot['data'])==core
            assert artifact['source']['document']['resources'][0]['data']['measurements'][0]['future']['opaque'][1]==2**65+1
            assert artifact['profile']['sha256']==reference['profile']['sha256']
            assert artifact['source']['sha256']!=reference['source']['sha256']  # Explicitly different serialization hashes, not an auth claim.
        (work/'core.osmell').unlink();(work/'profile.json').unlink()
        for index in (0,1):
            run([*python_cli,'encode-frame',work/f'node-{index}.json','--capabilities',work/'caps.json','--output',output/f'frame-{index}.json'])
        command=[str(py),'-I','-m','opensmell','simulate-device']
        receipt=json.loads(run([*python_cli,'run-sequence',work/'node-0.json',work/'node-1.json','--software-command-json',json.dumps(command),'--expected-device-id','opensmell-local-simulator-001','--output',output/'sequence.json']))
        assert [s['state'] for s in receipt['sequence']['steps']]==['completed','completed']
        trial=json.loads(run([*python_cli,'lifecycle-trial',work/'node-trial.json','--software-command-json',json.dumps(command),'--expected-device-id','opensmell-local-simulator-001','--output',output/'lifecycle.json']))
        assert trial['status']=='passed' and [trial['results'][k]['state'] for k in ('completion','stop','disconnect')]==['completed','stopped','unknown']
        stale=json.loads((work/'node-trial.json').read_bytes());stale['source']['document']['resources'][0]['data']['measurements'][0]['value']=3.5
        bad=work/'stale.json';bad.write_text(json.dumps(stale));flag=work/'must-not-launch'
        spy=[str(py),'-I','-c',f'from pathlib import Path;Path({str(flag)!r}).touch()']
        run([*python_cli,'lifecycle-trial',bad,'--software-command-json',json.dumps(spy),'--expected-device-id','opensmell-local-simulator-001','--output',output/'stale.json'],1)
        assert not flag.exists()
        for name in ('node-0.json','node-1.json','node-trial.json'):shutil.copyfile(work/name,output/name)

        # Installed Python cohort -> exported Core -> no-Python Node planning.
        import hashlib
        from copy import deepcopy
        (work/'caller.csv').write_bytes((root/'examples/synthetic_keller.csv').read_bytes())
        (work/'caller-source.json').write_bytes((root/'examples/synthetic_keller_source.json').read_bytes())
        if a.workbook:
            prepared=work/'public-prepared'
            run([*python_cli,'prepare-keller-reference',a.workbook.resolve(strict=True),'--observations','2500','0','2501','--output-directory',prepared])
            shutil.copyfile(prepared/'observations.csv',work/'caller.csv');shutil.copyfile(prepared/'source.json',work/'caller-source.json')
            shutil.rmtree(prepared)
        result['observation_export_source']='actual pinned publisher, explicit2500/0/2501' if a.workbook else 'declared synthetic fixture; public trial not run'
        cohort=work/'cohort.osmell'
        run([*python_cli,'import-keller-cohort',work/'caller.csv','--source',work/'caller-source.json','--rows','1','2','3','--output',cohort])
        graph=json.loads(cohort.read_bytes())
        observations=[r for r in graph['resources'] if r['type']=='observation']
        for obs in observations:
            for item in obs['results']:item['future']={'opaque':2**65+1,'float':1.0}
        graph_raw=(json.dumps(graph,indent=3)+'\r\n').encode();cohort.write_bytes(graph_raw)
        exports=[]
        for i,obs in enumerate(observations[:2]):
            selected=next(j for j,r in enumerate(obs['results']) if r['scheme']['id']=='org.opensmell.perceptual.measurements')
            core_file=work/f'export-{i}.osmell'
            run([*python_cli,'export-observation-core',cohort,'--observation-id',obs['id'],'--result-index',str(selected),'--odor-id',f'urn:caller:{i}','--output',core_file])
            exported=json.loads(core_file.read_bytes());measurements=exported['odor']['representations'][0]['data']['measurements']
            explicit=json.loads((root/'examples/offline_perceptual_profile.json').read_bytes())
            if i==1:explicit['bindings']=([{'property':'intensity','channel':0},{'property':'pleasantness','channel':1}] if a.workbook else explicit['bindings'][:2])
            bound={b['property'] for b in explicit['bindings']}
            explicit['org.opensmell.experimental.core-perceptual-policy']={'version':'0.1','normalization':'value-minus-min-over-range',
                'measurements':[{k:deepcopy(v) for k,v in m.items() if k in {'property','unit','scale'}} for m in measurements if m['property'] in bound]}
            profile_file=work/f'export-profile-{i}.json';profile_file.write_text(json.dumps(explicit))
            plan_file=work/f'export-plan-{i}.json'
            export_args=[*cli_command,core_file,'--representation-index','0','--profile',profile_file,'--duration','5','--output',plan_file]
            run(export_args,environment=cli_env)
            py_plan=work/f'export-python-{i}.json';run([*python_cli,'plan-core',core_file,'--representation-index','0','--profile',profile_file,'--duration','5','--output',py_plan])
            artifact=json.loads(plan_file.read_bytes());reference=json.loads(py_plan.read_bytes())
            assert artifact['plan']==reference['plan'] and artifact['source']['document']==reference['source']['document']
            if a.workbook and i==0:assert [c['intensity'] for c in artifact['plan']['commands']]==[.26,.38,.89]
            retained=base64.b64decode(artifact['source']['document']['org.opensmell.experimental.core-perceptual-selection']['source']['data'])
            assert retained==core_file.read_bytes()
            snapshot=json.loads(retained)['org.opensmell.experimental.observation-core-export']['source']
            assert base64.b64decode(snapshot['data'])==graph_raw
            assert artifact['source']['document']['resources'][0]['core_representation_context']['org.opensmell.experimental.observation-result-context']['future']['opaque']==2**65+1
            if i==0:
                software=list(software_args);software[2]=core_file;software[3]=profile_file;software[-1]=output/'export-node-software'
                assert json.loads(run(software,environment=node_env))['status']=='passed'
                # Hash-consistent source mutations in unprojected known fields:
                # only full graph validation catches these, projection remains equal.
                for name,change in [('context',lambda g:g['resources'].__setitem__(next(j for j,r in enumerate(g['resources']) if r['type']=='observation'),{**obs,'context':[]})),
                                    ('molecule',lambda g:next(r for r in g['resources'] if r['type']=='org.opensmell.molecule').update(identifiers=[],smiles=None)),
                                    ('duplicate',lambda g:g['resources'].append(deepcopy(g['resources'][0])))]:
                    bad=deepcopy(exported);g=deepcopy(graph);change(g);raw=json.dumps(g).encode();digest=hashlib.sha256(raw).hexdigest()
                    bad['org.opensmell.experimental.observation-core-export']['source'].update(data=base64.b64encode(raw).decode(),sha256=digest,byte_count=len(raw))
                    bad['odor']['representations'][0]['provenance']['source_graph_sha256']=digest
                    bad_file=work/f'bad-export-{name}.osmell';bad_file.write_text(json.dumps(bad))
                    args=list(export_args);args[1]=bad_file;args[-1]=output/f'bad-{name}'
                    run(args,1,environment=cli_env);assert not Path(args[-1]).exists()
                    spyargs=list(software);spyargs[2]=bad_file;spyargs[5]=spycommand;spyargs[-1]=output/f'bad-software-{name}'
                    run(spyargs,1,environment=node_env);assert not spyflag.exists() and not Path(spyargs[-1]).exists()
                stale=deepcopy(exported);stale['odor']['representations'][0]['data']['measurements'][0]['value']=99
                bad_file=work/'stale-export.osmell';bad_file.write_text(json.dumps(stale))
                args=list(export_args);args[1]=bad_file;args[-1]=output/'stale-export-plan'
                run(args,1,environment=cli_env);assert not Path(args[-1]).exists()
            shutil.copyfile(core_file,output/core_file.name);shutil.copyfile(plan_file,output/plan_file.name)
            exports.append((plan_file,profile_file,core_file))
        cohort.unlink();(work/'caller.csv').unlink();(work/'caller-source.json').unlink()
        for plan_file,profile_file,core_file in exports:
            caps_file=work/'export-caps.json';caps_file.write_text(json.dumps(json.loads(profile_file.read_bytes())['capabilities']))
            profile_file.unlink();core_file.unlink()
            run([*python_cli,'encode-frame',plan_file,'--capabilities',caps_file,'--output',output/(plan_file.stem+'-frame.json')])
            completed=json.loads(run([*python_cli,'lifecycle-trial',plan_file,'--software-command-json',json.dumps(command),'--expected-device-id','opensmell-local-simulator-001','--output',output/(plan_file.stem+'-lifecycle.json')]))
            assert completed['status']=='passed'

        result.update(result='passed',installed_packed_node=True,node_planning_no_python_or_child=True,cjs_esm_cli=True,installed_bin_executed=os.name!='nt',
            observation_export_node_planning=True,hash_consistent_invalid_graph_no_child=True,exact_core_bytes=True,odd_unsafe_opaque_integer_retained=True,python_projection_plan_equal=True,
            projection_digest_scope='Different declared JSON serialization digests; original Core/profile byte hashes equal',
            standalone_node_software=['completed','stopped','unknown'],standalone_collision_invalid_no_child=True,originals_removed=True,sequence=['completed','completed'],lifecycle=['completed','stopped','unknown'],
            output_collision_preserved=True,unsupported_selection_no_output=True,stale_projection_no_process=True)
        save();print(json.dumps(result,indent=2))

if __name__=='__main__':main()
