import base64,importlib.util,json,socket,subprocess
from pathlib import Path
import pytest
from opensmell.experimental.mpegv import import_mpegv_scent
from opensmell.experimental.experiment_run import run_prepared_experiment
from opensmell.experimental.lifecycle_simulator import SimulatedEndpoint,SIMULATOR_ID
R=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('scent_workspace',R/'examples/mpegv/scent_workspace.py');w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
SOURCE=import_mpegv_scent((R/'examples/mpegv/authored.xml').read_bytes(),(R/'examples/mpegv/source.json').read_bytes(),effect_ids=['authored_a','authored_b'])
A=(R/'examples/mpegv/plan-policy.json').read_bytes();B=(R/'examples/mpegv/plan-policy-b.json').read_bytes();OBS=(R/'examples/mpegv/authored-observations.osmell').read_bytes();BIND=(R/'examples/mpegv/authored-bindings.csv').read_bytes()

def prepared(tmp_path):
 root=tmp_path/'workspace';w.prepare_workspace(SOURCE,A,B,OBS,BIND,root)
 report=run_prepared_experiment(root/'dossier',lambda:SimulatedEndpoint(),expected_device_id=SIMULATOR_ID)
 return root,json.dumps(report).encode()

def test_normal_installed_analysis_composes_and_passive(tmp_path,monkeypatch):
 root,receipt=prepared(tmp_path)
 def no(*a,**k):raise AssertionError('No transport in preparation/reanalysis')
 monkeypatch.setattr(subprocess,'Popen',no);monkeypatch.setattr(socket,'socket',no)
 again=tmp_path/'passive';assert w.prepare_workspace(SOURCE,A,B,OBS,BIND,again)['execution']=='not_attempted'
 result=w.analyze_workspace(root,receipt,tmp_path/'analysis')
 assert result['status']=='joined' and len(result['tables']['measurements'])==9
 assert [t['receipt_state'] for t in result['tables']['trials']]==['completed']*3
 assert [(m['value'],m['unit_presence']) for m in result['tables']['measurements'][:3]]==[(0,'value'),(3,'missing'),(4,'null')]
 assert base64.b64decode(result['inputs']['observations']['data'])==OBS
 assert base64.b64decode(result['inputs']['bindings']['data'])==BIND
 assert json.loads(OBS)['provenance']==result['observation_projection']['context']['provenance']
 original=(tmp_path/'analysis/measurements.csv').read_bytes();root.rename(tmp_path/'moved')
 w.analyze_workspace(tmp_path/'moved',receipt,tmp_path/'reanalysis')
 assert (tmp_path/'reanalysis/measurements.csv').read_bytes()==original
 for name,data in zip(w.INPUTS,(SOURCE,A,B,OBS,BIND)):assert (tmp_path/'moved/inputs'/name).read_bytes()==data

def test_stop_and_ambiguous_values_remain_separate(tmp_path):
 p=json.loads(A);q=json.loads(B);p['duration']=q['duration']=5
 root=tmp_path/'work';w.prepare_workspace(SOURCE,json.dumps(p).encode(),json.dumps(q).encode(),OBS,BIND,root)
 stop=[False]
 def progress(r):
  if r['sequence'] and any(s['state']=='accepted' for s in r['sequence']['steps']):stop[0]=True
 report=run_prepared_experiment(root/'dossier',lambda:SimulatedEndpoint(),expected_device_id=SIMULATOR_ID,on_progress=progress,stop_requested=lambda:stop[0])
 result=w.analyze_workspace(root,json.dumps(report).encode(),tmp_path/'stopped')
 assert result['status']=='partial' and [r['receipt_state'] for r in result['tables']['trials']]==['stopped','not_attempted','not_attempted']
 assert len(result['tables']['measurements'])==9
 (root/'inputs/bindings.csv').write_bytes(BIND.replace(b'authored-observation-b',b'authored-observation-a1'))
 partial=w.analyze_workspace(root,json.dumps(report).encode(),tmp_path/'ambiguous')
 assert 'ambiguous_observation_binding' in {i['code'] for i in partial['coverage']['issues']}
 assert len(partial['tables']['measurements'])==3

@pytest.mark.parametrize('name',['source.osmell','policy-a.json','policy-b.json'])
def test_stale_original_policy_or_source_refused(tmp_path,name):
 root,receipt=prepared(tmp_path);p=root/'inputs'/name;p.write_bytes(p.read_bytes()+b'\n')
 with pytest.raises(ValueError):w.analyze_workspace(root,receipt,tmp_path/'refused')
 assert not (tmp_path/'refused').exists()

def test_caller_provenance_preserved_and_exclusive_output(tmp_path):
 obs=json.loads(OBS);obs['provenance']='Caller supplied source, not relabeled by recipe';obs['unknown']=2**75
 raw=json.dumps(obs,indent=3).encode();root=tmp_path/'caller';w.prepare_workspace(SOURCE,A,B,raw,BIND,root)
 assert (root/'inputs/observations.osmell').read_bytes()==raw
 report=run_prepared_experiment(root/'dossier',lambda:SimulatedEndpoint(),expected_device_id=SIMULATOR_ID)
 result=w.analyze_workspace(root,json.dumps(report).encode(),tmp_path/'analysis')
 assert result['observation_projection']['context']['provenance']==obs['provenance']
 with pytest.raises(FileExistsError):w.analyze_workspace(root,json.dumps(report).encode(),tmp_path/'analysis')
 with pytest.raises(FileExistsError):w.prepare_workspace(SOURCE,A,B,OBS,BIND,root)

@pytest.mark.parametrize('bad',[b'{}',b'not-json',b' '*(8*1048576+1)])
def test_bad_observations_no_output(tmp_path,bad):
 with pytest.raises((ValueError,TypeError)):w.prepare_workspace(SOURCE,A,B,bad,BIND,tmp_path/'out')
 assert not (tmp_path/'out').exists()

def test_lost_reply_keeps_supplied_values_without_inventing_completion(tmp_path):
 root,_=prepared(tmp_path)
 class Lost:
  def __init__(self):self.inner=SimulatedEndpoint();self.count=0
  def exchange(self,text):
   if json.loads(text)['type']=='render':
    self.count+=1
    if self.count==2:raise OSError('Deliberate software reply loss')
   return self.inner.exchange(text)
  def close(self):self.inner.close()
 report=run_prepared_experiment(root/'dossier',lambda:Lost(),expected_device_id=SIMULATOR_ID)
 result=w.analyze_workspace(root,json.dumps(report).encode(),tmp_path/'unknown')
 assert result['status']=='partial'
 assert [r['receipt_state'] for r in result['tables']['trials']]==['completed','unknown','not_attempted']
 assert len(result['tables']['measurements'])==9
 assert not result['physical_validation']
