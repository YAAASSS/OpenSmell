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
def kit(tmp_path,monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT/"examples/developer_kit"))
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


@pytest.fixture
def caller(kit,tmp_path):
    from opensmell.experimental.perceptual_cohort import import_keller_cohort
    raw=import_keller_cohort((kit/'data/synthetic_keller.csv').read_bytes(),rows=[2,1],
                            source=json.loads((kit/'data/synthetic_keller_source.json').read_bytes()))
    graph=json.loads(raw)
    graph['org.caller.opaque']={'integer':900719925474099312345,'future':['keep',None]}
    selected=graph['org.opensmell.experimental.perceptual-csv-cohort']['results']
    path=tmp_path/'caller.osmell';path.write_text(json.dumps(graph,indent=1)+'\n')
    profile=tmp_path/'caller-profile.json';profile.write_bytes((kit/'profiles/comparison.json').read_bytes())
    return argparse.Namespace(output_directory=tmp_path/'caller-workspace',duration=.1,simulate=False,
        graph=path,profile=profile,observation=[(r['observation_id'],'1','urn:caller:outside:'+str(i)) for i,r in enumerate(selected)])


def test_caller_passive_retains_exact_graph_profile_choices_and_moved_dossier(kit,caller,tmp_path,monkeypatch):
    import shutil
    def forbidden(*a,**k):pytest.fail('Passive caller comparison invoked process/Node')
    monkeypatch.setattr(subprocess,'Popen',forbidden);monkeypatch.setattr(entry.shutil,'which',forbidden)
    raw=caller.graph.read_bytes();profile=caller.profile.read_bytes()
    entry.execute(caller,kit,{'source':{}})
    output=caller.output_directory
    assert (output/'inputs/observations.osmell').read_bytes()==raw
    assert (output/'inputs/profile.json').read_bytes()==profile
    assert not (output/'inputs/original.csv').exists()
    record=json.loads((output/'workspace.json').read_bytes())
    assert record['source_kind']=='caller-supplied historical observations'
    assert [s['result_index'] for s in record['selections']]==[1,1]
    assert 'counts4/2/0' not in (output/'README.md').read_text()
    assert not (output/'reports').exists()
    caller.graph.unlink();caller.profile.unlink()
    moved=tmp_path/'moved';shutil.move(output,moved)
    plans,context=load_prepared_experiment(moved/'dossier')
    assert [json.loads(p)['plan']['commands'][0]['intensity'] for p in plans]==[.8,.26,.8]
    # Recover exact original graph through the composed exported Core snapshot.
    import base64
    from opensmell.experimental.observation_core import extract_observation_source
    from opensmell.experimental.core_planning import SELECTIONS_KEY
    composed=json.loads((moved/'inputs/composed.osmell').read_bytes())
    core=base64.b64decode(composed[SELECTIONS_KEY]['selections'][0]['source']['data'])
    assert extract_observation_source(core)==raw



@pytest.mark.parametrize('bad',['duplicate','late-index','missing','opaque-result','bad-odor','wrong-scale','oversize','late-invalid-graph'])
def test_caller_invalid_late_selection_refuses_before_output(kit,caller,monkeypatch,bad):
    def forbidden(*a,**k):pytest.fail('Invalid caller data started software')
    monkeypatch.setattr(subprocess,'Popen',forbidden)
    if bad=='duplicate':caller.observation[1]=caller.observation[0]
    elif bad=='late-index':caller.observation[1]=(caller.observation[1][0],'99','urn:caller:b')
    elif bad=='missing':caller.observation[1]=('urn:missing','1','urn:caller:b')
    elif bad=='opaque-result':caller.observation[1]=(caller.observation[1][0],'0','urn:caller:b')
    elif bad=='bad-odor':caller.observation[1]=(caller.observation[1][0],'1',' ')
    elif bad=='wrong-scale':
        p=json.loads(caller.profile.read_bytes());p['org.opensmell.experimental.core-perceptual-policy']['measurements'][0]['scale']={'min':1,'max':100};caller.profile.write_text(json.dumps(p))
    elif bad=='oversize':caller.graph.write_bytes(b' '*(2*1048576+1))
    else:
        g=json.loads(caller.graph.read_bytes());g['resources'][-1]['type']=None;caller.graph.write_text(json.dumps(g))
    with pytest.raises((ValueError,TypeError)):
        entry.execute(caller,kit,{'source':{}})
    assert not caller.output_directory.exists()


@pytest.fixture
def caller_csv(kit,tmp_path):
    import csv,io
    records=list(csv.reader(io.StringIO((kit/'data/synthetic_keller.csv').read_text())))
    records[2][-1]='Caller note with comma, quote" and\nlogical newline'
    data=io.StringIO(newline='');csv.writer(data).writerows(records)
    path=tmp_path/'caller.csv';path.write_bytes(data.getvalue().encode())
    declaration=json.loads((kit/'data/synthetic_keller_source.json').read_bytes())
    declaration['org.caller.future']={'integer':900719925474099312345,'kept':[None,'opaque']}
    source=tmp_path/'caller-source.json';source.write_text(json.dumps(declaration,indent=3)+'\n')
    profile=tmp_path/'caller-profile.json';profile.write_bytes((kit/'profiles/comparison.json').read_bytes())
    return argparse.Namespace(output_directory=tmp_path/'csv-workspace',duration=.1,simulate=False,
        csv=path,source=source,profile=profile,graph=None,
        csv_selection=[('2','1','urn:caller:csv:B'),('1','1','urn:caller:csv:A')])


def test_caller_csv_passive_exact_sources_outcomes_order_and_portable_reimport(kit,caller_csv,tmp_path,monkeypatch):
    import shutil
    from opensmell.experimental.perceptual_cohort import extract_keller_source,COHORT_KEY
    def forbidden(*a,**k):pytest.fail('Passive CSV comparison invoked process/Node')
    monkeypatch.setattr(subprocess,'Popen',forbidden);monkeypatch.setattr(entry.shutil,'which',forbidden)
    raw=caller_csv.csv.read_bytes();declaration=caller_csv.source.read_bytes()
    entry.execute(caller_csv,kit,{'source':{}})
    out=caller_csv.output_directory
    assert (out/'inputs/original.csv').read_bytes()==raw
    assert (out/'inputs/source.json').read_bytes()==declaration
    graph=(out/'inputs/observations.osmell').read_bytes()
    assert extract_keller_source(graph)==raw  # includes the unselected invalid fourth record
    context=json.loads(graph)[COHORT_KEY]
    assert context['requested_records']==[2,1] and context['counts']=={'accepted':2,'refused':0}
    assert context['source']['org.caller.future']['integer']==900719925474099312345
    record=json.loads((out/'workspace.json').read_bytes())
    assert record['input_mode']=='prepared_csv'
    assert [s['data_record'] for s in record['csv_selections']]==[2,1]
    assert [s['observation_id'] for s in record['selections']]==[r['observation_id'] for r in context['results']]
    assert not (out/'reports').exists()
    assert '--csv-selection RECORD_A RESULT_INDEX_A ODOR_A' in (out/'README.md').read_text()
    assert 'counts4/2/0' not in (out/'README.md').read_text()
    caller_csv.csv.unlink();caller_csv.source.unlink();caller_csv.profile.unlink()
    moved=tmp_path/'moved csv';shutil.move(out,moved)
    plans,_=load_prepared_experiment(moved/'dossier')
    assert [json.loads(p)['plan']['commands'][0]['intensity'] for p in plans]==[.8,.26,.8]
    caller_csv.csv=moved/'inputs/original.csv';caller_csv.source=moved/'inputs/source.json'
    caller_csv.profile=moved/'inputs/profile.json';caller_csv.output_directory=tmp_path/'reimported'
    entry.execute(caller_csv,kit,{'source':{}})
    assert (caller_csv.output_directory/'inputs/observations.osmell').read_bytes()==graph
    with pytest.raises(FileExistsError):entry.execute(caller_csv,kit,{'source':{}})


@pytest.mark.parametrize('bad',['duplicate','nonpositive','missing-record','refused-record','unmeasured','opaque-result',
                                'late-index','missing-choice','wrong-unit','bad-source','source-bound','csv-bound'])
def test_invalid_caller_csv_preflight_no_output_or_process(kit,caller_csv,monkeypatch,bad):
    def forbidden(*a,**k):pytest.fail('Invalid CSV comparison started software')
    monkeypatch.setattr(subprocess,'Popen',forbidden)
    if bad=='duplicate':caller_csv.csv_selection[1]=caller_csv.csv_selection[0]
    elif bad=='nonpositive':caller_csv.csv_selection[1]=('0','1','urn:caller:B')
    elif bad=='missing-record':caller_csv.csv_selection[1]=('99','1','urn:caller:B')
    elif bad=='refused-record':caller_csv.csv_selection[1]=('4','1','urn:caller:B')
    elif bad=='unmeasured':caller_csv.csv_selection[1]=('3','1','urn:caller:B')
    elif bad=='opaque-result':caller_csv.csv_selection[1]=('1','0','urn:caller:B')
    elif bad=='late-index':caller_csv.csv_selection[1]=('1','99','urn:caller:B')
    elif bad=='missing-choice':caller_csv.csv_selection=caller_csv.csv_selection[:1]
    elif bad=='wrong-unit':
        source=json.loads(caller_csv.source.read_bytes());source['rating_scale']['unit']='ppm';caller_csv.source.write_text(json.dumps(source))
    elif bad=='bad-source':caller_csv.source.write_bytes(b'{not json}')
    elif bad=='source-bound':caller_csv.source.write_bytes(b' '*(1048576+1))
    else:caller_csv.csv.write_bytes(b' '*(512*1024+1))
    with pytest.raises((ValueError,TypeError)):
        entry.execute(caller_csv,kit,{'source':{}})
    assert not caller_csv.output_directory.exists()
