"""Clean wheel-only quantitative walkthrough; no checkout fixtures, Node or optional runtime."""
import argparse
import base64
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import tempfile
import venv
import zipfile

from .offline_dependencies import load_wheelhouse, require_target, TARGET, TARGETS, WINDOWS_TARGET, PINS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('wheel', type=Path, nargs='?')
    parser.add_argument('--kit', type=Path, help='Extract and install the actual offline kit instead of a bare wheel')
    parser.add_argument('--target', choices=TARGETS, default='linux-cp312')
    parser.add_argument('--dependency-directory', type=Path)
    parser.add_argument('--evidence-directory', required=True, type=Path)
    args = parser.parse_args(); target = TARGETS[args.target]; require_target(target)
    if bool(args.kit) == bool(args.wheel) or (args.wheel and not args.dependency_directory):
        parser.error('Choose either --kit or a wheel with --dependency-directory')
    wheel = args.wheel.resolve(strict=True) if args.wheel else None
    dependencies = args.dependency_directory.resolve(strict=True) if args.dependency_directory else None
    if dependencies: load_wheelhouse(dependencies,target)
    evidence = args.evidence_directory.resolve(); evidence.mkdir(parents=True, exist_ok=False)
    result = {'result':'incomplete', 'physical_validation':False, 'target':target, 'dependency_pins':PINS,
              'scope':'Clean venv, SDK and verified normal dependencies only; no checkout fixture copied; PATH excludes Node',
              'commands':[]}
    def save():
        (evidence/'result.json').write_text(json.dumps(result, indent=2)+'\n')
    save()
    with tempfile.TemporaryDirectory(prefix='opensmell-clean-quantitative-') as temporary:
        work = Path(temporary).resolve()
        if not args.kit:
            venv.EnvBuilder(with_pip=True, system_site_packages=False).create(work/'venv')
        python = work/'venv'/('Scripts/python.exe' if target == WINDOWS_TARGET else 'bin/python')
        console = python.parent/('opensmell.exe' if target == WINDOWS_TARGET else 'opensmell')
        env = {k:v for k,v in os.environ.items() if k not in {'PYTHONPATH','PYTHONHOME'}}
        env['PATH'] = str(python.parent)
        def run(command, expected=0, *, cwd=work):
            command = list(map(str, command))
            completed = subprocess.run(command, cwd=cwd, env=env, capture_output=True, timeout=60)
            result['commands'].append({'command':command, 'exit_code':completed.returncode})
            save()
            if completed.returncode != expected:
                raise RuntimeError(f'{command}: {completed.returncode} {completed.stdout[-2000:]!r} {completed.stderr[-2000:]!r}')
            return completed.stdout
        if args.kit:
            import sys
            kit = work/'kit'; kit.mkdir()
            with zipfile.ZipFile(args.kit.resolve(strict=True)) as archive:
                names = archive.namelist()
                if len(names) != len(set(names)) or any(not (kit/name).resolve().is_relative_to(kit) for name in names):
                    raise ValueError('Unsafe/duplicate kit paths')
                archive.extractall(kit)
            # The trusted kit installer checks manifest/target/inventory before creating the clean venv.
            installer = [sys.executable, kit/'install_offline.py', '--venv', work/'venv']
            run(installer)
            run(installer,1)  # Existing environment is never replaced.
            result['installation'] = 'Actual extracted kit installer; local hashed wheels; pip check; collision refused'
        else:
            run([python, '-I', '-m', 'pip', 'install', '--no-index', '--no-deps', wheel, *sorted(dependencies.glob('*.whl'))])
        runtime = json.loads(run([python, '-I', '-c',
            'import importlib.util as u,importlib.metadata as m,json,opensmell,sys,site,shutil;print(json.dumps({"sdk":opensmell.__file__,"prefix":sys.prefix,"user_site":site.ENABLE_USER_SITE,"optional":{x:u.find_spec(x) is not None for x in ("pandas","numpy","networkx","rdkit","serial","pylsl")},"node":shutil.which("node"),"versions":{d.metadata["Name"]:d.version for d in m.distributions()}}))']))
        assert Path(runtime['sdk']).is_relative_to(work/'venv') and not runtime['user_site']
        assert not any(runtime['optional'].values()) and runtime['node'] is None
        result['runtime'] = runtime; save()
        if target == WINDOWS_TARGET:
            run([python, '-I', '-c', """from pathlib import Path
import sys
from opensmell.experimental.csv_selection import _windows_handle_identity, _matches_open_path
p=Path(sys.argv[1]);q=p.with_name('other.csv')
p.write_bytes(b'A');q.write_bytes(b'A');initial=p.stat()
with p.open('rb') as first,q.open('rb') as second:
 assert _matches_open_path(first,p,initial)
 assert _windows_handle_identity(first)!=_windows_handle_identity(second)
 before=_windows_handle_identity(first)
 p.write_bytes(b'BB')
 assert not _matches_open_path(first,p,initial)
 assert _windows_handle_identity(first)!=before
""", work/'identity.csv'])
            result['native_file_identity'] = 'Distinct files distinguished; unchanged opened path matches; edit invalidates snapshot'

        workspace = work/'quantitative'
        created = json.loads(run([console, 'init-quantitative-workspace', workspace]))
        assert created['status'] == 'created' and created['execution'] == 'not_attempted'
        assert set(p.name for p in workspace.iterdir()) == {'README.md','observations.csv','source.json','profiles.json','trials.csv','associations.csv','workspace.json'}
        for name, entry in created['files'].items():
            raw = (workspace/name).read_bytes()
            assert entry == {'sha256':hashlib.sha256(raw).hexdigest(), 'byte_count':len(raw)}
        initial = {p.name:p.read_bytes() for p in workspace.iterdir()}
        run([console, 'init-quantitative-workspace', workspace], 2)
        assert {p.name:p.read_bytes() for p in workspace.iterdir()} == initial
        (evidence/'creation.json').write_text(json.dumps(created, indent=2)+'\n')
        # Execute the actual packaged English walkthrough, not a second copy of its commands.
        blocks = re.findall(r'```sh\n(.*?)```', (workspace/'README.md').read_text(), re.S)
        assert len(blocks) == 4
        simulator = [str(python), '-I', '-m', 'opensmell', 'simulate-device']
        for block in blocks:
            for line in block.strip().splitlines():
                command = shlex.split(line); assert command.pop(0) == 'opensmell'
                if '--software-command-json' in command:
                    index = command.index('--software-command-json')+1
                    assert json.loads(command[index]) == ['python','-I','-m','opensmell','simulate-device']
                    command[index] = json.dumps(simulator)
                run([console, *command], cwd=workspace)
        cohort_key = 'org.opensmell.experimental.perceptual-csv-cohort'
        selection_key = 'org.opensmell.experimental.csv-selection'
        graph = json.loads((workspace/'cohort.osmell').read_bytes()); cohort = graph[cohort_key]
        assert cohort['counts'] == {'accepted':3,'refused':1}
        assert [r['status'] for r in cohort['results']] == ['accepted']*3+['refused']
        assert cohort['source'][selection_key]['requested_records'] == [2,1,3,4]
        assert cohort['source']['context']['future_field'] == ['retained',None]
        table = json.loads((workspace/'table.json').read_bytes())
        assert base64.b64decode(table['source']['data']) == (workspace/'cohort.osmell').read_bytes()
        assert [r['measurement_count'] for r in table['tables']['observations']] == [2,4,0]
        assert len(table['tables']['measurements']) == 6
        assert any(r['property'] == 'grass' and r['value'] == 0 for r in table['tables']['measurements'])
        assert not any(r['property'] == 'pleasantness' for r in table['tables']['measurements'])
        assert (workspace/'recovered-selection.csv').read_bytes() == (workspace/'selected/observations.csv').read_bytes()
        expected_commands = [{0:.26,1:0,2:.89},{0:.2,1:.8},{0:.26,1:0,2:.89}]
        for index, expected in enumerate(expected_commands, 1):
            plan = json.loads((workspace/f'experiment/plan-{index:03d}.json').read_bytes())
            assert {c['channel']:c['intensity'] for c in plan['plan']['commands']} == expected
            assert plan['execution'] == 'not_attempted'
        def states(report):
            return [s['state'] for s in report['sequence']['steps']]
        completed = json.loads((workspace/'completed.json').read_bytes())
        assert states(completed) == ['completed']*3
        assert [s['trial_id'] for s in completed['sequence']['steps']] == ['first','second','third']
        stopped = json.loads((workspace/'stopped.json').read_bytes())
        assert states(stopped) == ['stopped','not_attempted','not_attempted']
        trial = json.loads((workspace/'lifecycle.json').read_bytes())
        assert trial['status'] == 'passed' and trial['duplicate_request_refused_before_io']
        assert [trial['results'][key]['state'] for key in ('completion','stop','disconnect')] == ['completed','stopped','unknown']
        analysis = json.loads((workspace/'analysis/analysis.json').read_bytes())
        assert analysis['status'] == 'joined' and analysis['execution'] == 'not_attempted'
        assert [t['receipt_state'] for t in analysis['tables']['trials']] == ['completed']*3
        assert [t['measurement_count'] for t in analysis['tables']['trials']] == [4,2,0]
        assert analysis['tables']['trials'][2]['categorical_count'] == 1
        assert base64.b64decode(analysis['inputs']['bindings']['data']) == initial['associations.csv']
        with (workspace/'analysis/measurements.csv').open(newline='') as stream:
            measurements = list(csv.DictReader(stream))
        assert len(measurements) == 6 and {r['trial_id'] for r in measurements} == {'first','second'}
        assert any(r['property'] == 'grass' and r['value'] == '0' for r in measurements)
        # Existing output is refused before opening a newly selected child.
        flag = work/'must-not-launch'
        spy = [str(python),'-I','-c',f'from pathlib import Path;Path({str(flag)!r}).touch()']
        common = [console, 'run-experiment', workspace/'experiment', '--software-command-json', json.dumps(spy),
                  '--expected-device-id','opensmell-local-simulator-001','--action','complete']
        receipt_before = (workspace/'completed.json').read_bytes()
        run([*common,'--output',workspace/'completed.json'],2)
        assert not flag.exists() and (workspace/'completed.json').read_bytes() == receipt_before
        # A separately chosen trusted verifier wrapper loses the second simulator reply.
        # It is generated here, never packaged/copied from a checkout endpoint or auto-launched by init.
        wrapper = work/'lose_reply.py'; log = work/'requests.jsonl'
        wrapper.write_text('''import json,sys
from opensmell.experimental.process_transport import ProcessTransport
transport=ProcessTransport([sys.executable,'-I','-m','opensmell','simulate-device']);count=0
try:
 for line in sys.stdin:
  request=json.loads(line)
  with open(sys.argv[1],'a') as output:output.write(json.dumps(request)+'\\n')
  if request['type']=='render':count+=1
  reply=transport.exchange(line.rstrip('\\n'))
  if request['type']=='render' and count==2:break
  print(reply.rstrip('\\r\\n'),flush=True)
finally:transport.close()
''')
        moved = work/'moved-dossier'; shutil.move(workspace/'experiment', moved)
        policy_raw = initial['profiles.json']
        # Retain user-readable evidence, then remove every original input/selection path.
        shutil.copytree(workspace, evidence/'workspace')
        shutil.rmtree(workspace)
        unknown = json.loads(run([console, 'run-experiment', moved, '--software-command-json',
            json.dumps([str(python),'-I',str(wrapper),str(log)]), '--expected-device-id','opensmell-local-simulator-001',
            '--action','complete','--output',evidence/'unknown.json'],1))
        assert states(unknown) == ['completed','unknown','not_attempted']
        assert base64.b64decode(unknown['prepared_experiment']['retained_inputs']['profiles.json']['data']) == policy_raw
        renders = [r for r in map(json.loads, log.read_text().splitlines()) if r['type'] == 'render']
        assert len(renders) == 2
        assert [{c['channel']:c['intensity'] for c in r['commands']} for r in renders] == expected_commands[:2]
        shutil.copyfile(log,evidence/'unknown-requests.jsonl')
        # A hash-consistent policy edit must still refuse before a child starts.
        policy = json.loads(policy_raw); policy['profiles']['second']['bindings'][0]['channel'] = 2
        raw = json.dumps(policy).encode(); (moved/'profiles.json').write_bytes(raw)
        manifest = json.loads((moved/'experiment.json').read_bytes())
        original_manifest = (moved/'experiment.json').read_bytes()
        manifest['files']['profiles.json'] = {'sha256':hashlib.sha256(raw).hexdigest(), 'byte_count':len(raw)}
        (moved/'experiment.json').write_text(json.dumps(manifest))
        run([console, 'run-experiment', moved, '--software-command-json', json.dumps(spy),
             '--expected-device-id','opensmell-local-simulator-001','--action','complete','--output',evidence/'stale.json'],1)
        assert not flag.exists() and (evidence/'stale.json').read_bytes() == b''
        (moved/'profiles.json').write_bytes(policy_raw); (moved/'experiment.json').write_bytes(original_manifest)
        shutil.copytree(moved, evidence/'experiment')
        result.update(result='passed', clean_environment=True, no_node_on_path=True, no_optional_dependencies=True,
                      actual_packaged_walkthrough=True, passive_workspace=True, exact_template_inventory=True,
                      accepted=3,refused=1,observations=3,measurements=6,missing_not_zero=True,
                      distinct_explicit_profiles=True,lifecycle=['completed','stopped','unknown'],
                      explicit_historical_analysis='three completed receipts; numeric counts4/2/0; categorical context separate; no new measurement inferred',
                      uncertain_tail_not_attempted=True,duplicate_request_refused=True,originals_removed=True,
                      collision_no_process=True,hash_consistent_stale_policy_no_process=True)
        save()
    print(json.dumps({k:v for k,v in result.items() if k != 'commands'},indent=2))


if __name__ == '__main__':
    main()
