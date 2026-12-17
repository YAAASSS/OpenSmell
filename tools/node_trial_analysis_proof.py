"""Installed Node/Python receipts -> existing passive historical observation tables."""
import base64
import json
from pathlib import Path


def verify(kit, python, output, observations_raw, observation_ids, run, *, software_command, expected_device_id):
    graph=kit/'analysis-observations.osmell';graph.write_bytes(observations_raw)
    bindings=kit/'analysis-bindings.csv'
    binding_raw=('trial_id,observation_id,caller_note\r\nfirst,'+observation_ids[0]+',historical-source-A\r\nsecond,'+observation_ids[1]+',historical-source-B\r\n').encode()
    bindings.write_bytes(binding_raw)
    def command(dossier='comparison moved'):
        return [python,'-I','-m','opensmell','analyze-experiment',dossier,'--observations',graph,'--bindings',bindings]
    base=command()
    def analyze(name, receipt):
        target=output/('analysis-'+name)
        run([*command('comparison-live' if name=='live' else 'comparison moved'),'--report',receipt,'--output-directory',target],expected=3)
        result=json.loads((target/'analysis.json').read_bytes())
        assert result['status']=='partial' and not result['physical_validation']
        assert [t['measurement_count'] for t in result['tables']['trials']]==[4,2,0]
        assert base64.b64decode(result['inputs']['execution_report']['data'])==receipt.read_bytes()
        assert base64.b64decode(result['inputs']['observations']['data'])==observations_raw
        assert base64.b64decode(result['inputs']['bindings']['data'])==bindings.read_bytes()
        return result
    py=analyze('python',output/'python-complete.json')
    node=analyze('node',output/'complete.json')
    assert node['tables']['measurements']==py['tables']['measurements']
    assert (output/'analysis-python/measurements.csv').read_bytes()==(output/'analysis-node/measurements.csv').read_bytes()
    states={'stop':['completed','stopped','not_attempted'],
            'lose':['completed','unknown','not_attempted'],
            'refuse':['completed','rejected','not_attempted'],
            'live':['not_attempted']*3}
    for name,expected in states.items():
        result=analyze(name,output/(name+'.json'))
        assert [t['receipt_state'] for t in result['tables']['trials']]==expected
    run([*base,'--report',output/'live.json','--output-directory',output/'analysis-wrong-dossier'],expected=1)
    assert not (output/'analysis-wrong-dossier').exists()
    # No transport/process may be constructed by the installed analysis API.
    run([python,'-I','-c',r'''
import json,subprocess,sys
from pathlib import Path
from opensmell.experimental.trial_analysis import analyze_experiment
raw=[Path(p).read_bytes() for p in sys.argv[2:]]
def forbidden(*a,**k):raise AssertionError('Passive analysis started a process')
subprocess.Popen=forbidden
r=analyze_experiment(sys.argv[1],*raw)
assert r['status']=='partial'
''',kit/'comparison moved',output/'complete.json',graph,bindings])
    # Both the installed CLI and its exclusive writer preserve prior outputs.
    original=(output/'analysis-node/analysis.json').read_bytes()
    run([*base,'--report',output/'complete.json','--output-directory',output/'analysis-node'],expected=2)
    assert (output/'analysis-node/analysis.json').read_bytes()==original
    stale=json.loads((output/'complete.json').read_bytes());stale['steps'][2]['input']['data']=''
    (output/'stale-analysis-receipt.json').write_text(json.dumps(stale))
    run([*base,'--report',output/'stale-analysis-receipt.json','--output-directory',output/'analysis-stale'],expected=1)
    assert not (output/'analysis-stale').exists()
    # Repeating the command cannot reuse the same historical Observation as a
    # newly measured trial. Both competing associations are excluded.
    bindings.write_bytes(binding_raw+('third,'+observation_ids[0]+',ambiguous repeat\r\n').encode())
    target=output/'analysis-ambiguous'
    run([*base,'--report',output/'complete.json','--output-directory',target],expected=3)
    ambiguous=json.loads((target/'analysis.json').read_bytes())
    assert [t['measurement_count'] for t in ambiguous['tables']['trials']]==[0,2,0]
    assert any(i['code']=='ambiguous_observation_binding' for i in ambiguous['coverage']['issues'])
    bindings.write_bytes(binding_raw)
    result={'result':'passed','physical_validation':False,'measurement_counts':[4,2,0],
            'same_python_node_measurements_csv':True,'exact_original_snapshots':True,
            'stop_unknown_refusal_live_states_retained':True,'ambiguous_repeat_counts':[0,2,0],
            'passive_no_process':True,'stale_no_output':True,'collision_preserves_output':True,
            'scope':'Separately supplied synthetic historical observations; receipts generate no measurements'}
    (output/'analysis-result.json').write_text(json.dumps(result,indent=2)+'\n')
    from .analysis_restore_proof import capture,verify as verify_restore
    # Actual independent installed Node receipts, including stopped/unknown/tail.
    # The original comparison dossier is kept for the separate later native proof.
    cases={name:capture(output/('analysis-'+name),kit/('comparison-live' if name=='live' else 'comparison moved'))
           for name in ('python','node','stop','lose','refuse','live')}
    result['analysis_only_recovery']=verify_restore(python,output/'analysis-only-recovery',cases,run)
    (output/'analysis-result.json').write_text(json.dumps(result,indent=2)+'\n')
    # Explicit NEW software run, separate from passive restoration and original
    # historical observations. Transport comes from the caller, never the file.
    recovered=output/'analysis-only-recovery/node-restored'
    original=(recovered/'analysis-source.json').read_bytes()
    fresh=output/'restored-new-run.json'
    run(['node',kit/'node_modules/@opensmell/graph-reader/experiment-cli.cjs',
         recovered/'dossier','--software-command-json',json.dumps(software_command),
         '--expected-device-id',expected_device_id,'--output',fresh])
    report=json.loads(fresh.read_bytes())
    assert report['status']=='completed' and all(s['state']=='completed' for s in report['steps'])
    prior=json.loads((recovered/'execution-report.json').read_bytes())
    assert {s['request_id'] for s in report['steps']}.isdisjoint({s['request_id'] for s in prior['steps']})
    assert report['prepared_experiment']==prior['prepared_experiment']
    assert [s['input'] for s in report['steps']]==[s['input'] for s in prior['steps']]
    assert (recovered/'analysis-source.json').read_bytes()==original
    result['restored_dossier_independent_node_new_run']={'status':'completed',
        'fresh_request_ids':True,'exact_original_plans':True,'prior_analysis_unchanged':True,
        'scope':'Separate explicitly selected software run; no new observation data or physical outcome'}
    (output/'analysis-result.json').write_text(json.dumps(result,indent=2)+'\n')
    graph.unlink();bindings.unlink()
    return result
