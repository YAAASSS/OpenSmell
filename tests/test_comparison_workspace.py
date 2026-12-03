"""Persistent passive comparison entry guards; actual software runs use kit CI."""
import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import pytest
from opensmell.experimental.experiment_run import load_prepared_experiment

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('comparison_entry',ROOT/'examples/developer_kit/comparison_trial.py')
entry=importlib.util.module_from_spec(spec);spec.loader.exec_module(entry)


@pytest.fixture
def kit(tmp_path):
    root=tmp_path/'kit'
    for name,source in {'data/synthetic_keller.csv':'examples/synthetic_keller.csv',
                        'data/synthetic_keller_source.json':'examples/synthetic_keller_source.json',
                        'profiles/comparison.json':'examples/offline_comparison_profile.json'}.items():
        target=root/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((ROOT/source).read_bytes())
    (root/'manifest.json').write_bytes(b'{"source":{"checkout_commit":"declared fixture"}}')
    return root


def test_passive_workspace_no_process_or_node_lookup_and_portable_dossier(kit,tmp_path,monkeypatch):
    def forbidden(*a,**k):pytest.fail('Passive workspace invoked process or Node lookup')
    monkeypatch.setattr(subprocess,'Popen',forbidden);monkeypatch.setattr(entry.shutil,'which',forbidden)
    output=tmp_path/'workspace';args=argparse.Namespace(output_directory=output,duration=.1,simulate=False)
    assert entry.execute(args,kit,{'source':{'checkout_commit':'fixture'}})==0
    record=json.loads((output/'workspace.json').read_bytes());assert record['status']=='prepared'
    assert not (output/'reports').exists()
    plans,context=load_prepared_experiment(output/'dossier')
    assert [json.loads(p)['plan']['commands'][0]['intensity'] for p in plans]==[.26,.8,.26]
    assert context['trial_order'][2]['record']['caller_note'].endswith('no new measurement')
    assert (output/'inputs/original.csv').read_bytes()==(kit/'data/synthetic_keller.csv').read_bytes()
    before=(output/'workspace.json').read_bytes()
    with pytest.raises(FileExistsError):entry.execute(args,kit,{'source':{}})
    assert (output/'workspace.json').read_bytes()==before


@pytest.mark.parametrize('duration',[0,-1,.099,5.1,float('nan')])
def test_invalid_duration_no_output(kit,tmp_path,duration):
    output=tmp_path/'invalid'
    with pytest.raises((ValueError,TypeError)):
        entry.execute(argparse.Namespace(output_directory=output,duration=duration,simulate=False),kit,{'source':{}})
    assert not output.exists()


def test_missing_node_for_explicit_simulation_refuses_before_output(kit,tmp_path,monkeypatch):
    monkeypatch.setattr(entry.shutil,'which',lambda *a,**k:None)
    output=tmp_path/'missing'
    with pytest.raises(ValueError,match='Simulation requires'):
        entry.execute(argparse.Namespace(output_directory=output,duration=.1,simulate=True),kit,{'source':{}})
    assert not output.exists()
