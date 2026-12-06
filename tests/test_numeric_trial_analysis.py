"""Passive copied numeric/receipt association; real installed path in LSL gate."""
import base64
from copy import deepcopy
import csv
import importlib.util
import io
import json
from pathlib import Path
import shutil
import subprocess
import pytest
from opensmell.experimental.experiment import prepare_experiment
from opensmell.experimental.experiment_run import run_prepared_experiment
from opensmell.experimental.frame_export import _snapshot
from test_experiment import TABLE, GRAPH, PROFILE
from test_transport_sequence import Transport, ID
from test_lsl_observations import inputs as numeric_inputs

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('numeric_trial_analysis', ROOT/'examples/lsl_numeric/trial_analysis.py')
app = importlib.util.module_from_spec(spec); spec.loader.exec_module(app)


def encode(value): return (json.dumps(value, ensure_ascii=True) + '\n').encode()


@pytest.fixture
def inputs(tmp_path):
    dossier = tmp_path/'dossier'; prepare_experiment(TABLE, GRAPH, PROFILE, dossier)
    report = run_prepared_experiment(dossier, lambda: Transport(), expected_device_id=ID)
    capture, policy = numeric_inputs(tmp_path)
    graph = app._bridge.encode(app._bridge.project(capture, encode(policy)))
    obs = json.loads(graph)['resources'][2]['id']
    bindings = f'trial_id,observation_id,caller_note\r\nsecond,{obs},"chosen by caller, not by clock"\r\n'.encode()
    return dossier, report, graph, bindings


def analyze(inputs):
    dossier, report, graph, bindings = inputs
    return app.analyze(dossier, encode(report), graph, bindings)


def test_normal_join_keeps_separate_values_clocks_states_and_full_sources(inputs, monkeypatch):
    monkeypatch.setattr(subprocess, 'Popen', lambda *a, **k: pytest.fail('Passive association started a process'))
    result = analyze(inputs)
    assert result['status'] == 'partial'  # first trial has no supplied observation
    assert result['execution'] == 'not_attempted' and result['physical_validation'] is False
    assert [t['numeric_value_count'] for t in result['tables']['trials']] == [0, 2]
    rows = result['tables']['numeric']
    assert [r['property'] for r in rows] == ['fixture.b', 'fixture.a']
    assert [r['unit_presence'] for r in rows] == ['absent', 'present']
    assert all(r['trial_id'] == 'second' and r['receipt_state'] == 'completed' for r in rows)
    assert rows[0]['source_timestamp'] == 2.0 and rows[0]['arrival_lsl_clock'] == 10.06
    assert rows[0]['association_scope'] == 'caller_declared_not_time_or_causal'
    assert rows[0]['binding_record']['caller_note'] == 'chosen by caller, not by clock'
    numeric = list(csv.DictReader(io.StringIO(app.table(result, 'numeric').decode())))
    assert [r['value'] for r in numeric] == ['0.0', '-0.0']
    sdk = result['sdk_analysis']
    assert sdk['status'] == 'partial' and sdk['tables']['measurements'] == []
    assert any(i['code'] == 'uninterpreted_result' for i in sdk['coverage']['issues'])
    assert base64.b64decode(sdk['inputs']['observations']['data']) == inputs[2]
    assert base64.b64decode(sdk['inputs']['execution_report']['data']) == encode(inputs[1])
    assert base64.b64decode(sdk['inputs']['bindings']['data']) == inputs[3]
    for name, snapshot in result['dossier'].items():
        assert base64.b64decode(snapshot['data']) == (inputs[0]/name).read_bytes()


@pytest.mark.parametrize('mode,state', [('lost','unknown'),('refused','rejected')])
def test_execution_failure_does_not_create_or_remove_caller_numeric_values(inputs, mode, state):
    dossier, _, graph, bindings = inputs
    report = run_prepared_experiment(dossier, lambda: Transport(mode), expected_device_id=ID)
    result = app.analyze(dossier, encode(report), graph, bindings)
    assert result['status'] == 'partial'
    assert len(result['tables']['numeric']) == 2
    assert all(r['receipt_state'] == state for r in result['tables']['numeric'])
    assert [t['receipt_state'] for t in result['tables']['trials']] == ['completed', state]


def test_stop_and_unattempted_tail_do_not_become_measurements(inputs):
    dossier, _, graph, bindings = inputs; stop = [False]
    def progress(report):
        if report['sequence'] and any(s['state'] == 'accepted' for s in report['sequence']['steps']): stop[0] = True
    report = run_prepared_experiment(dossier, lambda: Transport(), expected_device_id=ID,
                                    on_progress=progress, stop_requested=lambda: stop[0])
    result = app.analyze(dossier, encode(report), graph, bindings)
    assert [t['receipt_state'] for t in result['tables']['trials']] == ['stopped', 'not_attempted']
    assert all(r['receipt_state'] == 'not_attempted' for r in result['tables']['numeric'])
    # The association is a supplied historical declaration, not evidence that the
    # unattempted trial actually acquired these values.
    assert len(result['tables']['numeric']) == 2


@pytest.mark.parametrize('selection', ['duplicate', 'two_trials', 'unknown_trial', 'unknown_observation', 'empty'])
def test_ambiguous_unmatched_and_absent_bindings_never_guess(inputs, selection):
    dossier, report, graph, _ = inputs; obs = json.loads(graph)['resources'][2]['id']
    lines = {'duplicate': f'second,{obs}\nsecond,{obs}\n', 'two_trials':f'first,{obs}\nsecond,{obs}\n',
             'unknown_trial':f'future,{obs}\n','unknown_observation':'second,absent\n','empty':''}
    bindings = ('trial_id,observation_id\n' + lines[selection]).encode()
    result = app.analyze(dossier, encode(report), graph, bindings)
    assert result['status'] == 'partial' and result['tables']['numeric'] == []
    assert result['coverage']['issues']
    assert base64.b64decode(result['sdk_analysis']['inputs']['bindings']['data']) == bindings


def test_complete_one_trial_scope_can_join_without_hiding_sdk_opaque_status(inputs, tmp_path):
    _, _, graph, bindings = inputs
    lines = TABLE.decode().splitlines(); one = ('\n'.join([lines[0], lines[2]])+'\n').encode()
    dossier = tmp_path/'one'; prepare_experiment(one, GRAPH, PROFILE, dossier)
    report = run_prepared_experiment(dossier, lambda: Transport(), expected_device_id=ID)
    result = app.analyze(dossier, encode(report), graph, bindings)
    assert result['status'] == 'joined' and not result['coverage']['issues']
    assert result['sdk_analysis']['status'] == 'partial'


def node_report(dossier, report):
    result = {'format':'org.opensmell.experimental.node-experiment','version':'0.1',
              'experimental':True,'physical_validation':False,'status':'completed',
              'prepared_experiment':deepcopy(report['prepared_experiment']), 'steps':[],
              'unknown_node': {'odd':2**70+1}}
    for i, trial in enumerate(result['prepared_experiment']['trial_order']):
        rid, eid = f'request-{i}', f'execution-{i}'
        result['steps'].append({**deepcopy(trial),'input':_snapshot((dossier/trial['plan_file']).read_bytes()),
            'state':'completed','request_id':rid,'execution':{'request_id':rid,'execution_id':eid,'state':'completed',
            'observation':{'profile':'local-simulator-lifecycle-v1','state':'completed','execution_id':eid}}})
    return result


def test_node_declared_fixture_and_python_receipts_yield_equal_numeric_rows(inputs):
    dossier, report, graph, bindings = inputs
    node = app.analyze(dossier, encode(node_report(dossier, report)), graph, bindings)
    python = analyze(inputs)
    assert node['tables']['numeric'] == python['tables']['numeric']
    assert node['sdk_analysis']['inputs']['execution_report'] != python['sdk_analysis']['inputs']['execution_report']


@pytest.mark.parametrize('change', ['report_dossier','report_state','graph_value','binding_syntax','dossier_hash'])
def test_stale_invalid_inputs_refuse_before_output(inputs, tmp_path, change):
    dossier, report, graph, bindings = inputs
    if change == 'report_dossier': report['prepared_experiment']['manifest']['sha256'] = '0'*64
    if change == 'report_state': report['sequence']['steps'][1]['state'] = 'unknown'
    if change == 'graph_value':
        value = json.loads(graph); value['resources'][2]['results'][0]['data']['measurements'][1]['value'] = 0.0; graph = encode(value)
    if change == 'binding_syntax': bindings = b'trial_id,observation_id\nsecond\n'
    if change == 'dossier_hash': (dossier/'trials.csv').write_bytes(TABLE+b'changed')
    for name, raw in [('report.json',encode(report)),('graph.json',graph),('bindings.csv',bindings)]: (tmp_path/name).write_bytes(raw)
    out = tmp_path/'not-created'
    assert app.main(['analyze',str(dossier),'--report',str(tmp_path/'report.json'),'--observations',str(tmp_path/'graph.json'),
                     '--bindings',str(tmp_path/'bindings.csv'),'--output-directory',str(out)]) == 1
    assert not out.exists()


def test_normal_entry_moved_self_contained_bundle_and_collision(inputs, tmp_path, monkeypatch):
    result = analyze(inputs); original = tmp_path/'analysis'; app.write_bundle(result, original)
    moved = tmp_path/'moved'; original.rename(moved)
    shutil.rmtree(inputs[0]); (tmp_path/'record.json').unlink()
    monkeypatch.setattr(subprocess,'Popen',lambda *a,**k:pytest.fail('Reanalysis launched a process'))
    assert app.reanalyze(moved) == result
    out = tmp_path/'reanalysis'
    assert app.main(['reanalyze',str(moved),'--output-directory',str(out)]) == 3
    assert (out/'numeric.csv').read_bytes() == (moved/'numeric.csv').read_bytes()
    assert (out/'analysis.json').read_bytes() == (moved/'analysis.json').read_bytes()
    before = (out/'analysis.json').read_bytes()
    assert app.main(['reanalyze',str(moved),'--output-directory',str(out)]) == 1
    assert (out/'analysis.json').read_bytes() == before


@pytest.mark.parametrize('changed', ['numeric.csv','trials.csv','analysis.json','report.json','observations.json','bindings.csv','dossier/plan-001.json'])
def test_changed_bundle_or_derived_output_refuses_before_new_output(inputs, tmp_path, changed):
    bundle = tmp_path/'bundle'; app.write_bundle(analyze(inputs),bundle)
    path = bundle/changed
    if changed.endswith('.csv'): path.write_bytes(path.read_bytes()+b'changed\n')
    else:
        value = json.loads(path.read_bytes()); value['unknown_change'] = 'changed after derivation'; path.write_bytes(encode(value))
    target = tmp_path/'no-output'
    assert app.main(['reanalyze',str(bundle),'--output-directory',str(target)]) == 1
    assert not target.exists()
