import hashlib
import json
from pathlib import Path
import socket
import shutil
import subprocess
import sys

import pytest

from opensmell.experimental.starter import init_quantitative_workspace, init_workspace
from opensmell.experimental.csv_selection import select_keller_csv
from opensmell.experimental.perceptual_cohort import import_keller_cohort, extract_keller_source, COHORT_KEY
from opensmell.experimental.observation_table import observation_table
from opensmell.experimental.experiment import prepare_experiment_profiles
from opensmell.experimental.experiment_run import load_prepared_experiment, run_prepared_experiment


def prepare_inputs(tmp_path, *, rows=(2, 1, 3, 4)):
    workspace = tmp_path/'quantitative'
    init_quantitative_workspace(workspace)
    selected = workspace/'selected'
    select_keller_csv(workspace/'observations.csv', rows=list(rows),
                     source_raw=(workspace/'source.json').read_bytes(), directory=selected)
    graph = import_keller_cohort((selected/'observations.csv').read_bytes(), rows=[1, 2, 3, 4],
                                source=json.loads((selected/'source.json').read_bytes()))
    return workspace, graph


def test_creation_passive_with_exact_inventory_and_legacy_workspace_unchanged(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError('Workspace creation must not plan, launch or connect')
    monkeypatch.setattr(subprocess, 'Popen', forbidden)
    monkeypatch.setattr(socket, 'socket', forbidden)
    monkeypatch.setattr('opensmell.experimental.experiment.prepare_experiment_profiles', forbidden)
    monkeypatch.setattr('opensmell.experimental.planning.plan_with_profile', forbidden)
    workspace = tmp_path/'nested'/'quantitative'
    report = init_quantitative_workspace(workspace)
    assert report['format'] == 'org.opensmell.experimental.quantitative-starter-workspace'
    assert report['execution'] == 'not_attempted' and not report['physical_validation']
    assert set(p.name for p in workspace.iterdir()) == {'README.md', 'observations.csv', 'source.json', 'profiles.json', 'trials.csv', 'associations.csv', 'workspace.json'}
    for name, metadata in report['files'].items():
        raw = (workspace/name).read_bytes()
        assert metadata == {'sha256':hashlib.sha256(raw).hexdigest(), 'byte_count':len(raw)}
    assert json.loads((workspace/'workspace.json').read_bytes()) == report
    legacy = tmp_path/'semantic'
    old = init_workspace(legacy)
    assert old['format'] == 'org.opensmell.experimental.starter-workspace'
    assert set(p.name for p in legacy.iterdir()) == {'README.md', 'sample.osmell', 'profile.json', 'workspace.json'}


@pytest.mark.parametrize('kind', ['empty', 'populated', 'file', 'symlink'])
def test_existing_output_refuses_without_resetting_contents(tmp_path, kind):
    destination = tmp_path/'quantitative'
    target = tmp_path/'real'
    target.mkdir(); (target/'keep').write_bytes(b'caller data')
    if kind == 'symlink':
        destination.symlink_to(target, target_is_directory=True)
    elif kind == 'file':
        destination.write_bytes(b'caller file')
    else:
        destination.mkdir()
        if kind == 'populated':
            (destination/'keep').write_bytes(b'caller data')
    with pytest.raises(FileExistsError):
        init_quantitative_workspace(destination)
    assert (target/'keep').read_bytes() == b'caller data'
    if kind == 'file':
        assert destination.read_bytes() == b'caller file'
    else:
        assert sorted(p.name for p in destination.iterdir()) == ([] if kind == 'empty' else ['keep'])


def test_fixed_trial_choices_match_documented_selection_and_missing_semantics(tmp_path):
    workspace, raw = prepare_inputs(tmp_path)
    doc = json.loads(raw); context = doc[COHORT_KEY]
    assert context['counts'] == {'accepted':3, 'refused':1}
    assert [r['status'] for r in context['results']] == ['accepted']*3+['refused']
    source = context['source']
    assert source['kind'] == 'synthetic' and source['context']['future_field'] == ['retained', None]
    assert source['org.opensmell.experimental.csv-selection']['requested_records'] == [2, 1, 3, 4]
    table = observation_table(raw)['tables']
    assert [r['measurement_count'] for r in table['observations']] == [2, 4, 0]
    values = [(r['property'], r['value']) for r in table['measurements']]
    assert len(values) == 6 and ('grass', 0) in values
    assert not any(prop == 'pleasantness' for prop, value in values)
    assert extract_keller_source(raw) == (workspace/'selected/observations.csv').read_bytes()
    prepared = workspace/'experiment'
    prepare_experiment_profiles((workspace/'trials.csv').read_bytes(), raw,
                                (workspace/'profiles.json').read_bytes(), prepared)
    load_prepared_experiment(prepared)
    plans = [json.loads((prepared/f'plan-{i:03d}.json').read_bytes()) for i in range(1, 4)]
    assert [{c['channel']:c['intensity'] for c in p['plan']['commands']} for p in plans] == [{0:.26, 1:0, 2:.89}, {0:.2, 1:.8}, {0:.26, 1:0, 2:.89}]
    assert [p['plan']['duration'] for p in plans] == [5, .1, .2]
    assert plans[0]['profile']['document']['future']['opaque'] == [2**70, None]
    assert all(p['execution'] == 'not_attempted' for p in plans)


def test_changed_selection_needs_new_explicit_trial_ids_before_output(tmp_path):
    workspace, raw = prepare_inputs(tmp_path, rows=(1, 2, 3, 4))
    output = workspace/'must-not-exist'
    with pytest.raises(ValueError):
        prepare_experiment_profiles((workspace/'trials.csv').read_bytes(), raw,
                                    (workspace/'profiles.json').read_bytes(), output)
    assert not output.exists()


def test_hash_consistent_stale_policy_never_opens_transport(tmp_path):
    workspace, raw = prepare_inputs(tmp_path)
    output = workspace/'experiment'
    prepare_experiment_profiles((workspace/'trials.csv').read_bytes(), raw,
                                (workspace/'profiles.json').read_bytes(), output)
    policy = json.loads((output/'profiles.json').read_bytes())
    policy['profiles']['second']['bindings'][0]['channel'] = 2
    altered = json.dumps(policy).encode(); (output/'profiles.json').write_bytes(altered)
    manifest = json.loads((output/'experiment.json').read_bytes())
    manifest['files']['profiles.json'] = {'sha256':hashlib.sha256(altered).hexdigest(), 'byte_count':len(altered)}
    (output/'experiment.json').write_text(json.dumps(manifest))
    def forbidden():
        raise AssertionError('Stale policy must refuse before transport')
    with pytest.raises(ValueError):
        run_prepared_experiment(output, forbidden, expected_device_id='opensmell-local-simulator-001')


def test_cli_initializer_and_collision(tmp_path):
    command = [sys.executable, '-m', 'opensmell', 'init-quantitative-workspace', str(tmp_path/'start')]
    first = subprocess.run(command, capture_output=True)
    assert first.returncode == 0 and json.loads(first.stdout)['execution'] == 'not_attempted'
    second = subprocess.run(command, capture_output=True)
    assert second.returncode == 2 and json.loads(second.stderr)['status'] == 'error'


def test_authored_source_bytes_survive_autocrlf_checkout(tmp_path):
    root = Path(__file__).resolve().parents[1]
    if shutil.which('git') is None or subprocess.run(['git', 'rev-parse', '--show-toplevel'], cwd=root, capture_output=True).returncode:
        pytest.skip('Byte-preserving checkout proof requires the Git source checkout')
    resources = root/'src/opensmell/quantitative_starter'
    paths = [p.relative_to(root).as_posix() for p in resources.iterdir() if p.is_file()]
    subprocess.run(['git', '-c', 'core.autocrlf=true', 'checkout-index', '--prefix='+tmp_path.as_posix()+'/', '--', *paths],
                   cwd=root, check=True, capture_output=True)
    assert all((root/path).read_bytes() == (tmp_path/path).read_bytes() for path in paths)
