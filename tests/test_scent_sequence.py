import base64,json
from pathlib import Path
import pytest
from opensmell.experimental.scent_plan import prepare_scent_plan,export_scent_plan
from opensmell.experimental.mpegv import import_mpegv_scent
from opensmell.experimental.frame_export import encode_plan_frame
from opensmell.experimental.transport_sequence import prepare_steps,run_transport_sequence
from opensmell.experimental.lifecycle_simulator import SimulatedEndpoint,SIMULATOR_ID
from opensmell.experimental.experiment import prepare_experiment_profiles
from opensmell.experimental.experiment_run import load_prepared_experiment,run_prepared_experiment
from opensmell.cli import main
R=Path(__file__).resolve().parents[1]
G=import_mpegv_scent((R/'examples/mpegv/authored.xml').read_bytes(),(R/'examples/mpegv/source.json').read_bytes(),effect_ids=['authored_a','authored_b'])
P=(R/'examples/mpegv/plan-policy.json').read_bytes()
def artifact(p=P):return export_scent_plan(prepare_scent_plan(G,p))
def test_normal_frame_sequence_and_exact_sources():
 raw=artifact();a=json.loads(raw);frame=encode_plan_frame(raw,json.dumps(a['profile']['document']['capabilities']).encode())
 assert frame['transport']=='not_opened' and base64.b64decode(frame['input']['data'])==raw
 prepared=json.loads(base64.b64decode(a['profile']['document']['prepared']['data']))
 assert base64.b64decode(prepared['source']['data'])==G and base64.b64decode(prepared['policy']['data'])==P
 report=run_transport_sequence([raw,raw],lambda:SimulatedEndpoint(),expected_device_id=SIMULATOR_ID)
 assert report['status']=='completed';assert [s['state'] for s in report['sequence']['steps']]==['completed']*2
 assert len({s['execution']['execution_id'] for s in report['sequence']['steps']})==2
@pytest.mark.parametrize('bad',['plan','request','graph','capabilities','snapshot','mapper'])
def test_stale_all_preflight_no_transport(bad):
 a=json.loads(artifact())
 if bad=='plan':a['plan']['commands'][0]['intensity']=.8
 if bad=='request':a['request']['duration']=.2
 if bad=='graph':a['source']['document']['resources'][0]['attributes']['activate']='false'
 if bad=='capabilities':a['profile']['document']['capabilities']['channels'][0]['max_intensity']=.1
 if bad=='snapshot':a['profile']['document']['prepared']['sha256']='0'*64
 if bad=='mapper':a['profile']['document']['mapper']='semantic'
 called=[]
 report=run_transport_sequence([artifact(),json.dumps(a).encode()],lambda:called.append(1),expected_device_id=SIMULATOR_ID)
 assert report['status']=='invalid' and called==[] and not report['transcript']
def test_duration_total_target_bounds():
 a=json.loads(artifact());caps=a['profile']['document']['capabilities'];caps['channels'][0]['max_intensity']=.1
 with pytest.raises(ValueError):encode_plan_frame(artifact(),json.dumps(caps).encode())
 p=json.loads(P);p['duration']=30
 with pytest.raises(ValueError):prepare_steps([artifact(json.dumps(p).encode())]*5)
def test_cli_export_collision(tmp_path):
 source=tmp_path/'prepared';source.write_bytes(prepare_scent_plan(G,P));out=tmp_path/'offline'
 args=['export-scent-plan',str(source),'--output',str(out)]
 assert main(args)==0;original=out.read_bytes();assert main(args)==2;assert out.read_bytes()==original
 assert prepare_steps([original])[0].plan.commands[0].intensity==.25

def test_moved_dossier_recomputes_all_bindings(tmp_path):
 a=json.loads(artifact());b=json.loads(artifact((R/'examples/mpegv/plan-policy-b.json').read_bytes()));rid=a['request']['resource_id']
 table=f'trial_id,resource_id,duration\na,{rid},0.1\nb,{rid},0.1\n'.encode()
 profiles=json.dumps({'format':'org.opensmell.experimental.trial-profiles','version':'0.1','profiles':{'a':a['profile']['document'],'b':b['profile']['document']}}).encode()
 original=tmp_path/'dossier';prepare_experiment_profiles(table,G,profiles,original);original.rename(tmp_path/'moved');moved=tmp_path/'moved'
 plans,context=load_prepared_experiment(moved);assert len(plans)==2
 assert base64.b64decode(context['retained_inputs']['source.osmell']['data'])==G
 report=run_prepared_experiment(moved,lambda:SimulatedEndpoint(),expected_device_id=SIMULATOR_ID)
 assert report['status']=='completed'
 changed=json.loads((moved/'plan-002.json').read_bytes());changed['plan']['commands'][0]['intensity']=.2;(moved/'plan-002.json').write_text(json.dumps(changed))
 with pytest.raises(ValueError):load_prepared_experiment(moved)

@pytest.mark.parametrize('mode',['stop','lost'])
def test_stop_and_loss_preserve_unattempted_tail(mode):
    p=json.loads(P);p['duration']=5;raw=artifact(json.dumps(p).encode());stop=[False]
    class Lost:
        def __init__(self):self.inner=SimulatedEndpoint()
        def exchange(self,text):
            if json.loads(text)['type']=='execution_status':raise OSError('deliberate software reply loss')
            return self.inner.exchange(text)
        def close(self):self.inner.close()
    def progress(r):
        if r['sequence'] and any(s['state']=='accepted' for s in r['sequence']['steps']):stop[0]=True
    report=run_transport_sequence([raw,raw],lambda:Lost() if mode=='lost' else SimulatedEndpoint(),expected_device_id=SIMULATOR_ID,on_progress=progress,stop_requested=(lambda:stop[0]) if mode=='stop' else None)
    assert report['status']==('stopped' if mode=='stop' else 'unknown')
    assert report['sequence']['steps'][1]['state']=='not_attempted'
