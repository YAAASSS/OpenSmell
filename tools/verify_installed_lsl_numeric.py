"""Actual separate pylsl numeric source/receiver from an extracted installed kit."""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import uuid
import venv
import zipfile
import xml.etree.ElementTree as ET

from .npm_command import npm_command


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--dependency-directory', type=Path, required=True)
    parser.add_argument('--output-directory', type=Path, required=True)
    args = parser.parse_args()
    archive = args.archive.resolve(strict=True); dependencies = args.dependency_directory.resolve(strict=True)
    output = args.output_directory.resolve(); output.mkdir(parents=True, exist_ok=False)
    result = {'result': 'incomplete', 'physical_validation': False, 'cases': [],
              'scope': 'Actual copied/extracted local software streams only; inherited SDK build dependencies, optional pinned local LSL wheels, no clean closure/third-party adoption/hardware claim'}
    def save(): (output / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
    save()
    with tempfile.TemporaryDirectory(prefix='opensmell-numeric-lsl-') as temporary:
        work = Path(temporary); kit = work / 'kit with spaces'; kit.mkdir()
        with zipfile.ZipFile(archive) as z:
            names = z.namelist()
            if len(set(names)) != len(names) or any(not (kit / n).resolve().is_relative_to(kit) for n in names): raise ValueError('Unsafe ZIP')
            z.extractall(kit)
        environment = work / 'venv'; venv.EnvBuilder(with_pip=True, system_site_packages=True).create(environment)
        python = environment / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
        env = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME', 'NODE_PATH', 'NODE_OPTIONS'}}
        def run(command, expected=0):
            r = subprocess.run([str(x) for x in command], cwd=kit, env=env, capture_output=True, text=True, timeout=90)
            if r.returncode != expected: raise RuntimeError(f'{command}: {r.returncode}\n{r.stdout}\n{r.stderr}')
            return r.stdout
        wheel, = (kit / 'packages').glob('*.whl')
        run([python, '-m', 'pip', 'install', '--no-index', '--no-deps', '--ignore-installed', wheel])
        run([python, '-m', 'pip', 'install', '--no-index', '--ignore-installed', '--find-links', dependencies, 'pylsl==1.18.7', 'numpy==2.2.6'])
        location = run([python, '-I', '-c', 'import opensmell;print(opensmell.__file__)']).strip()
        assert Path(location).is_relative_to(environment)
        result['installed_sdk'] = location
        original_contract = kit / 'data/lsl_numeric_contract.json'
        original = original_contract.read_bytes()
        for mode, expected, count in [('complete', 'complete', 4), ('short', 'incomplete', 2),
                                      ('wrong-unit', 'invalid', 0), ('duplicate', 'invalid', 0)]:
            source_id = 'opensmell-numeric-' + uuid.uuid4().hex
            captured = output / (mode + '.json'); sent = output / (mode + '-source.json')
            capture_command = [python, '-I', kit / 'lsl_numeric_capture.py', 'capture', '--source-id', source_id,
                               '--contract', original_contract, '--samples', '4', '--duration', '.5' if mode == 'short' else '3',
                               '--discovery-timeout', '2', '--output', captured]
            ready = work / ('ready-' + mode)
            sender = subprocess.Popen([str(x) for x in [python, '-I', kit / 'lsl_numeric_source.py', '--source-id', source_id,
                                                        '--mode', mode, '--output', sent, '--ready-file', ready]], cwd=kit, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            receiver = None
            try:
                deadline = time.monotonic() + 6
                while not ready.exists():
                    if sender.poll() is not None or time.monotonic() >= deadline: raise RuntimeError('Owned source did not become ready')
                    time.sleep(.02)
                receiver = subprocess.Popen([str(x) for x in capture_command], cwd=kit, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                stdout, stderr = receiver.communicate(timeout=12)
                if receiver.returncode != (0 if mode == 'complete' else 3): raise RuntimeError(f'Receiver:{stdout!r} {stderr!r}')
                out, err = sender.communicate(timeout=12)
                if sender.returncode != (0 if mode in ('complete', 'short') else 3): raise RuntimeError(f'Source:{out!r} {err!r}')
            finally:
                for process in [receiver, sender]:
                    if process is not None and process.poll() is None: process.kill(); process.communicate()
            envelope = json.loads(captured.read_bytes()); payload = envelope['payload']; emitted = json.loads(sent.read_bytes())
            assert payload['status'] == expected and len(payload['samples']) == count
            assert payload['policy'] == {'processing_flags': 0, 'recover': False, 'clock_correction': 'not_requested', 'sorting': 'none'}
            if count:
                assert [r['values'] for r in payload['samples']] == [r['values'] for r in emitted['samples']]
                assert [r['source_timestamp'] for r in payload['samples']] == [r['source_timestamp'] for r in emitted['samples']]
                assert math.copysign(1, payload['samples'][0]['values'][0]) == -1
                assert ET.fromstring(payload['metadata_snapshot']['xml']).findtext('desc/org_caller_future/opaque') == 'unknown α & retained'
                assert payload['metadata']['channels'] == [{'label': 'synthetic.a', 'unit': 'arbitrary'}, {'label': 'synthetic.b'}]
            if mode == 'complete':
                stamps = [r['source_timestamp'] for r in payload['samples']]
                assert stamps[1] == stamps[2] and stamps[3] < stamps[2]
                result['runtime'] = payload['runtime']
                result['complete_record_sha256'] = hashlib.sha256(captured.read_bytes()).hexdigest()
            if mode == 'duplicate': assert payload['candidate_count'] >= 2
            # Collision refuses before network/optional import; record unchanged.
            before = captured.read_bytes()
            run(capture_command, expected=1); assert captured.read_bytes() == before
            # Passive inspect/export truly runs without site packages/pylsl/SDK.
            moved = output / ('moved ' + mode + '.json'); shutil.move(captured, moved)
            summary = json.loads(run([python, '-I', '-S', kit / 'lsl_numeric_capture.py', 'inspect', moved], 0 if expected == 'complete' else 3))
            assert summary['status'] == expected
            csv_path = output / (mode + '.csv')
            run([python, '-I', '-S', kit / 'lsl_numeric_capture.py', 'inspect', moved, '--csv', csv_path], 0 if expected == 'complete' else 1)
            if expected == 'complete':
                rows = list(csv.DictReader(csv_path.open()))
                assert len(rows) == 8 and rows[0]['value'] == '-0.0' and rows[1]['unit_presence'] == 'absent'
            else: assert not csv_path.exists()
            result['cases'].append({'mode': mode, 'state': expected, 'retained_samples': count}); save()
        original_contract.unlink()
        # Offline complete record remains usable after original contract path removal.
        run([python, '-I', '-S', kit / 'lsl_numeric_capture.py', 'inspect', output / 'moved complete.json'])
        # Copied passive application bridge uses the actually installed SDK.
        record = output / 'moved complete.json'
        original_record = record.read_bytes()
        selected_policy = {'version': '0.1', 'record_sha256': hashlib.sha256(original_record).hexdigest(),
            'sample_index': 0, 'declared_origin': 'software_fixture',
            'unknown_policy': {'token': 900719925474099312345},
            'channels': [{'index': 1, 'expected_channel': {'label': 'synthetic.b'}, 'property': 'fixture.b'},
                         {'index': 0, 'expected_channel': {'label': 'synthetic.a', 'unit': 'arbitrary'}, 'property': 'fixture.a'}]}
        policy_path = work / 'caller-policy.json'; policy_path.write_text(json.dumps(selected_policy))
        bridge = kit / 'lsl_numeric_observations.py'
        graph = output / 'numeric-graph.json'
        run([python, '-I', bridge, 'project', record, '--policy', policy_path, '--output', graph])
        graph_value = json.loads(graph.read_bytes())
        assert graph_value['resources'][2]['results'][0]['scheme']['id'] == 'org.opensmell.example.lsl-numeric-values'
        # Ordinary SDK analysis deliberately keeps numeric application results opaque.
        ordinary = json.loads(run([python, '-I', '-m', 'opensmell', 'observation-table', graph], 3))
        assert ordinary['status'] == 'partial' and ordinary['coverage']['measurement_count'] == 0
        assert ordinary['coverage']['issues'][0]['code'] == 'uninterpreted_result'
        # Stale and incomplete inputs refuse before any new output exists.
        stale_policy = work / 'stale-policy.json'
        stale_policy.write_text(json.dumps(dict(selected_policy, record_sha256='0'*64)))
        refused = output / 'no-stale-graph.json'
        run([python, '-I', bridge, 'project', record, '--policy', stale_policy, '--output', refused], 1)
        assert not refused.exists()
        short = output / 'moved short.json'
        short_policy = work / 'short-policy.json'
        short_policy.write_text(json.dumps(dict(selected_policy, record_sha256=hashlib.sha256(short.read_bytes()).hexdigest())))
        run([python, '-I', bridge, 'project', short, '--policy', short_policy, '--output', refused], 1)
        assert not refused.exists()
        # Remove paths; the moved graph alone carries exact record/policy/unknowns.
        moved_graph = output / 'moved numeric graph.json'; graph.rename(moved_graph)
        record.unlink(); policy_path.unlink()
        reader_package, = (kit / 'packages').glob('opensmell-graph-reader-*.tgz')
        run([*npm_command(), 'install', '--offline', '--ignore-scripts', '--no-audit', '--no-fund', '--package-lock=false', reader_package])
        node_copy = output / 'node-transferred graph.json'
        node_report = json.loads(run(['node', kit / 'node_modules/@opensmell/graph-reader/cli.cjs', moved_graph, '--copy', node_copy], 3))
        assert node_report['status'] == 'partial' and node_copy.read_bytes() == moved_graph.read_bytes()
        numeric_csv = output / 'selected-numeric.csv'
        run([python, '-I', bridge, 'table', moved_graph, '--output', numeric_csv])
        selected_rows = list(csv.DictReader(numeric_csv.open()))
        assert [r['property'] for r in selected_rows] == ['fixture.b', 'fixture.a']
        assert [r['value'] for r in selected_rows] == ['0.0', '-0.0']
        assert [r['unit_presence'] for r in selected_rows] == ['absent', 'present']
        recovered = output / 'recovered numeric.json'
        run([python, '-I', bridge, 'recover-capture', moved_graph, '--output', recovered])
        assert recovered.read_bytes() == original_record
        run([python, '-I', '-S', kit / 'lsl_numeric_capture.py', 'inspect', recovered])
        before = numeric_csv.read_bytes()
        run([python, '-I', bridge, 'table', moved_graph, '--output', numeric_csv], 1)
        assert numeric_csv.read_bytes() == before
        changed_graph = json.loads(moved_graph.read_bytes())
        changed_graph['resources'][2]['results'][0]['data']['measurements'][1]['value'] = 0.0
        stale_graph = output / 'stale graph.json'; stale_graph.write_text(json.dumps(changed_graph))
        refused_csv = output / 'no-stale-selection.csv'
        run([python, '-I', bridge, 'table', stale_graph, '--output', refused_csv], 1)
        assert not refused_csv.exists()
        result['numeric_observations'] = {'installed_sdk': True, 'moved_graph_only': True,
            'installed_node_opaque_intact_transfer': True,
            'exact_capture_recovery': True, 'selected_properties': [r['property'] for r in selected_rows],
            'unit_presence': [r['unit_presence'] for r in selected_rows], 'signed_zero_preserved': True,
            'ordinary_analysis_opaque': True, 'stale_incomplete_collision_refused': True}
        absent = output / 'absent.json'
        contract_file = work / 'caller-contract.json'; contract_file.write_bytes(original)
        run([python, '-I', kit / 'lsl_numeric_capture.py', 'capture', '--source-id', 'absent-' + uuid.uuid4().hex,
             '--contract', contract_file, '--samples', '4', '--duration', '.2', '--discovery-timeout', '.1', '--output', absent], expected=3)
        assert json.loads(absent.read_bytes())['payload']['candidate_count'] == 0
        changed = json.loads(recovered.read_bytes())
        changed['payload']['samples'][0]['values'][0] = 123
        stale = output / 'stale.json'; stale.write_text(json.dumps(changed))
        run([python, '-I', '-S', kit / 'lsl_numeric_capture.py', 'inspect', stale, '--csv', output / 'no-stale.csv'], expected=1)
        assert not (output / 'no-stale.csv').exists()
        result.update(result='passed', original_timestamps_and_values=True, units_presence_preserved=True,
                      unknown_xml_retained=True, moved_passive_without_pylsl_sdk=True,
                      contract_removed_record_usable=True, stale_missing_ambiguity_partial_collision_guards=True)
        save(); print(json.dumps(result))


if __name__ == '__main__': main()
