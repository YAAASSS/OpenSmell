"""Passive Node receipt consistency and existing one-use observation joins.

These declared receipt fixtures test the adapter. Installed interop/native proof
also uses receipts emitted by the actual locally packed Node consumer.
"""
import base64
from copy import deepcopy
import subprocess
import pytest
from opensmell.experimental.frame_export import _snapshot
from opensmell.experimental.trial_analysis import analyze_experiment
from test_trial_analysis import inputs, encode


@pytest.fixture
def node_inputs(inputs):
    dossier, py, graph, bindings = inputs
    report={'format':'org.opensmell.experimental.node-experiment','version':'0.1',
            'experimental':True,'physical_validation':False,'status':'completed',
            'prepared_experiment':deepcopy(py['prepared_experiment']), 'steps':[],
            'future':{'odd':2**70+1,'unknown':[None,True]}}
    for i,trial in enumerate(report['prepared_experiment']['trial_order']):
        rid,eid=f'request-{i}',f'execution-{i}'
        report['steps'].append({**deepcopy(trial),'input':_snapshot((dossier/trial['plan_file']).read_bytes()),
            'state':'completed','request_id':rid,'execution':{'request_id':rid,'execution_id':eid,'state':'completed',
            'observation':{'profile':'local-simulator-lifecycle-v1','state':'completed','execution_id':eid,'future':[None,2**70+1]}}})
    return dossier,report,graph,bindings


def analyze(values):
    d,r,g,b=values
    return analyze_experiment(d,encode(r),encode(g),b)


def test_passive_join_matches_python_and_retains_original_node_bytes(inputs,node_inputs,monkeypatch):
    monkeypatch.setattr(subprocess,'Popen',lambda *a,**k:pytest.fail('Analysis launched a process'))
    node=analyze(node_inputs);py=analyze(inputs)
    assert node['status']==py['status']=='joined'
    assert node['tables']['measurements']==py['tables']['measurements']
    assert [t['receipt_state'] for t in node['tables']['trials']]==['completed']*2
    assert base64.b64decode(node['inputs']['execution_report']['data'])==encode(node_inputs[1])
    assert node['tables']['measurements'][0]['value']==0
    assert [m['unit_presence'] for m in node['tables']['measurements'][:3]]==['value','missing','null']


@pytest.mark.parametrize('state',['stopped','unknown','rejected','not_attempted','pending','accepted','running','future'])
def test_noncomplete_and_progress_receipts_preserve_declared_measurements(node_inputs,state):
    d,r,g,b=node_inputs;s=r['steps'][1];s['state']=state;r['status']=state if state in {'stopped','unknown','rejected'} else 'incomplete'
    if state in {'not_attempted','pending','future'}:s.pop('execution')
    else:
        s['execution']['state']=state
        if state=='rejected':s['execution']['execution_id']=None;s['execution'].pop('observation')
        elif state in {'stopped','running'}:s['execution']['observation']['state']=state
    result=analyze(node_inputs)
    assert result['status']=='partial' and result['tables']['trials'][1]['receipt_state']==state
    assert len(result['tables']['measurements'])==6  # supplied historical data, never new execution measurements
    if state in {'pending','accepted','running','future'}:
        assert 'unfinished_or_uninterpreted_receipt' in {i['code'] for i in result['coverage']['issues']}


@pytest.mark.parametrize('change',['context','ordinal','trial','record','file','input','input_hash','length','version','physical','experimental','aggregate','request','duplicate_request','execution','execution_id','duplicate_execution','observation','observation_profile','not_attempted'])
def test_stale_and_contradictory_receipt_refused(node_inputs,change):
    d,r,g,b=node_inputs;s=r['steps'][1]
    if change=='context':r['prepared_experiment']['trial_order'].reverse()
    if change=='ordinal':r['steps'][0]['ordinal']=True
    if change=='trial':s['trial_id']='first'
    if change=='record':s['record']['opaque']='changed'
    if change=='file':s['plan_file']='plan-001.json'
    if change=='input':s['input']['data']=''
    if change=='input_hash':s['input']['sha256']='0'*64
    if change=='length':r['steps'].pop()
    if change=='version':r['version']='future'
    if change=='physical':r['physical_validation']=True
    if change=='experimental':r['experimental']=False
    if change=='aggregate':s['state']='unknown';s['execution']['state']='unknown'
    if change=='request':s['execution']['request_id']='different'
    if change=='duplicate_request':s['request_id']=s['execution']['request_id']=r['steps'][0]['request_id']
    if change=='execution':s.pop('execution')
    if change=='execution_id':s['execution']['execution_id']=None
    if change=='duplicate_execution':s['execution']['execution_id']=r['steps'][0]['execution']['execution_id'];s['execution']['observation']['execution_id']=s['execution']['execution_id']
    if change=='observation':s['execution']['observation']['state']='stopped'
    if change=='observation_profile':s['execution']['observation']['profile']='future'
    if change=='not_attempted':s['state']='not_attempted';s['execution']['state']='not_attempted';r['status']='incomplete'
    with pytest.raises(ValueError):analyze(node_inputs)


def test_ambiguous_binding_excludes_all_competing_rows(node_inputs):
    d,r,g,b=node_inputs
    result=analyze((d,r,g,b+b'first,observation-B,duplicate observation\n'))
    assert result['status']=='partial' and len(result['tables']['measurements'])==3
    assert all(m['observation_id']=='observation-A' for m in result['tables']['measurements'])
