"""Clean installed pinned-source preparation proof; no download or bundled public data."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import venv
from .offline_dependencies import require_target, load_wheelhouse


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('wheel',type=Path)
    parser.add_argument('--dependency-directory',type=Path,required=True)
    parser.add_argument('--workbook',type=Path,help='Explicit local exact publisher XLSX; absent means negative installed proof only')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();require_target()
    wheel=args.wheel.resolve(strict=True);dependencies=args.dependency_directory.resolve(strict=True);load_wheelhouse(dependencies)
    output=args.output.resolve();output.mkdir(parents=True,exist_ok=False)
    result={'result':'incomplete','public_trial':'not_run','physical_validation':False,'commands':[]}
    def save():(output/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    save()
    with tempfile.TemporaryDirectory(prefix='opensmell-installed-reference-') as temporary:
        work=Path(temporary).resolve();venv.EnvBuilder(with_pip=True,system_site_packages=False).create(work/'venv')
        python=work/'venv/bin/python';console=python.parent/'opensmell'
        env={k:v for k,v in os.environ.items() if k not in {'PYTHONPATH','PYTHONHOME'}};env['PATH']=str(python.parent)
        def run(command,expected=0):
            command=list(map(str,command));r=subprocess.run(command,cwd=work,env=env,capture_output=True,timeout=120)
            result['commands'].append({'command':command,'exit_code':r.returncode});save()
            if r.returncode!=expected:raise RuntimeError((command,r.returncode,r.stdout[-1500:],r.stderr[-1500:]))
            return r.stdout
        run([python,'-I','-m','pip','install','--no-index','--no-deps',wheel,*sorted(dependencies.glob('*.whl'))])
        runtime=json.loads(run([python,'-I','-c','import opensmell,sys,site,json,shutil,importlib.util as u;print(json.dumps({"sdk":opensmell.__file__,"user_site":site.ENABLE_USER_SITE,"node":shutil.which("node"),"optional":{x:u.find_spec(x) is not None for x in ("pandas","numpy","rdkit","networkx","serial")}}))']))
        assert Path(runtime['sdk']).is_relative_to(work/'venv') and not runtime['user_site'] and runtime['node'] is None and not any(runtime['optional'].values())
        result['runtime']=runtime
        wrong=work/'wrong.xlsx';wrong.write_bytes(b'not the pinned workbook')
        run([console,'prepare-keller-reference',wrong,'--output-directory',work/'invalid'],1);assert not (work/'invalid').exists()
        run([console,'prepare-keller-reference',work/'missing.xlsx','--output-directory',work/'missing-output'],2);assert not (work/'missing-output').exists()
        result['wrong_hash_no_output']=True;result['missing_input_no_output']=True
        if args.workbook:
            source=work/'provided.xlsx';shutil.copyfile(args.workbook.resolve(strict=True),source)
            prepared=work/'prepared'
            created=json.loads(run([console,'prepare-keller-reference',source,'--output-directory',prepared]))
            assert created['execution']=='not_attempted' and created['original']['sha256']=='efcb1b07558431c869c5578abcd3fa1e4405a38cc68a8b1c1621594c673d9f62'
            raw=(prepared/'observations.csv').read_bytes();declaration=json.loads((prepared/'source.json').read_bytes())
            assert len(raw)==618 and hashlib.sha256(raw).hexdigest()=='57e9cd4b41bc69d8813726ae80442b177ae52b4e6100ac56872c546db94f991c'
            for name,entry in created['files'].items():
                data=(prepared/name).read_bytes();assert entry=={'sha256':hashlib.sha256(data).hexdigest(),'byte_count':len(data)}
            run([python,'-I','-c','from pathlib import Path;from opensmell.experimental.keller_reference import prepare_keller_reference;import json,sys;p=Path(sys.argv[1]);csv,source=prepare_keller_reference(p.read_bytes());assert csv==Path(sys.argv[2]).read_bytes();assert source==json.loads(Path(sys.argv[3]).read_bytes())',source,prepared/'observations.csv',prepared/'source.json'])
            before={p.name:p.read_bytes() for p in prepared.iterdir()}
            run([console,'prepare-keller-reference',source,'--output-directory',prepared],2)
            assert {p.name:p.read_bytes() for p in prepared.iterdir()}==before
            source.unlink()
            graph=work/'cohort.osmell'
            run([console,'import-keller-cohort',prepared/'observations.csv','--source',prepared/'source.json','--rows','1','2','3','--output',graph])
            doc=json.loads(graph.read_bytes());cohort=doc['org.opensmell.experimental.perceptual-csv-cohort']
            assert cohort['counts']=={'accepted':3,'refused':0} and cohort['source']==declaration
            table=json.loads(run([console,'observation-table',graph]));assert [r['measurement_count'] for r in table['tables']['observations']]==[8,0,3]
            shutil.rmtree(prepared)
            run([console,'extract-keller-source',graph,'--output',work/'recovered.csv']);assert (work/'recovered.csv').read_bytes()==raw
            profile={'format':'org.opensmell.experimental.mapping-profile','version':'0.1','mapper':'perceptual',
                'capabilities':{'protocol_version':'0.1','type':'capabilities','device_id':'opensmell-local-simulator-001',
                    'channels':[{'channel':i,'min_intensity':0,'max_intensity':1} for i in range(3)],'min_duration':.1,'max_duration':30},
                'bindings':[{'property':p,'channel':i} for i,p in enumerate(['flower','grass','wood'])]}
            policy=work/'caller-policy.json';policy.write_text(json.dumps(profile))
            plan=work/'plan.json'
            plan.write_bytes(run([console,'plan',graph,'--resource-id',cohort['results'][0]['observation_id'],'--profile',policy,'--duration','5']))
            artifact=json.loads(plan.read_bytes());assert {c['channel']:c['intensity'] for c in artifact['plan']['commands']}=={0:.26,1:.38,2:.89}
            run([console,'plan',graph,'--resource-id',cohort['results'][1]['observation_id'],'--profile',policy,'--duration','5'],1);assert not (work/'unmeasured.json').exists()
            receipt=json.loads(run([console,'lifecycle-trial',plan,'--software-command-json',json.dumps([str(python),'-I','-m','opensmell','simulate-device']),
                '--expected-device-id','opensmell-local-simulator-001','--output',work/'receipt.json']))
            assert receipt['status']=='passed' and [receipt['results'][key]['state'] for key in ('completion','stop','disconnect')]==['completed','stopped','unknown']
            # A caller chooses a real observation outside the historical three.
            custom=work/'custom'
            shutil.copyfile(args.workbook.resolve(strict=True),source)
            choice=[1,2500,2501]
            selected=json.loads(run([console,'prepare-keller-reference',source,'--observations',*map(str,choice),'--output-directory',custom]))
            assert [r['source_zero_based_index'] for r in selected['selected']]==choice
            assert (custom/'observations.csv').read_bytes()!=raw
            run([console,'import-keller-cohort',custom/'observations.csv','--source',custom/'source.json','--rows','1','2','3','--output',work/'custom.osmell'])
            custom_graph=json.loads((work/'custom.osmell').read_bytes())['org.opensmell.experimental.perceptual-csv-cohort']
            assert custom_graph['counts']=={'accepted':3,'refused':0}
            policy_plan=json.loads(run([console,'plan',work/'custom.osmell','--resource-id',custom_graph['results'][1]['observation_id'],'--profile',policy,'--duration','5']))
            assert {c['channel']:c['intensity'] for c in policy_plan['plan']['commands']}=={0:.26,1:.38,2:.89}
            run([console,'prepare-keller-reference',source,'--observations','999999','--output-directory',work/'missing-row'],1)
            assert not (work/'missing-row').exists()
            source.unlink()
            result['custom_source_indices']=choice;result['custom_cohort_accepted']=3;result['missing_observation_no_output']=True
            result.update(public_trial='passed',csv_sha256=hashlib.sha256(raw).hexdigest(),csv_bytes=len(raw),
                observations=3,measurement_counts=[8,0,3],commands_by_channel={0:.26,1:.38,2:.89},
                lifecycle=['completed','stopped','unknown'],original_paths_removed=True,exact_csv_recovery=True,
                api_cli_parity=True,collision_preserved=True,unmeasured_plan_refused=True,
                source_sha256=created['original']['sha256'],source_selection=created['selected'])
        result['result']='passed' if args.workbook else 'passed-negative-only'
        result['scope']='Clean Linux CPython3.12 normal-dependency wheel; no optional imports/Node; no publisher download, corpus redistribution or physical evidence'
        save();print(json.dumps(result,indent=2))


if __name__=='__main__':main()
