import base64,hashlib,json,shutil,socket,subprocess
from copy import deepcopy
from pathlib import Path
import pytest
from opensmell.cli import main
from opensmell.experimental.analysis_restore import restore_analysis
from opensmell.experimental.trial_analysis import analyze_experiment,write_analysis_directory
from opensmell.experimental.experiment_run import run_prepared_experiment
from opensmell.experimental.frame_export import _snapshot
from test_trial_analysis import inputs,encode
from test_node_trial_analysis import node_inputs
from test_transport_sequence import Transport,ID


def analysis(values):
 d,r,g,b=values
 return analyze_experiment(d,encode(r),encode(g),b)


def test_exact_unknown_originals_removed_passive_reanalysis(inputs,tmp_path,monkeypatch):
 d,r,g,b=inputs
 plan=json.loads((d/'plan-001.json').read_bytes());plan['future']={'keep':[None,2**70]}
 planraw=(json.dumps(plan,indent=3)+'\r\n').encode();(d/'plan-001.json').write_bytes(planraw)
 manifest=json.loads((d/'experiment.json').read_bytes());manifest['future']={'keep':2**75}
 manifest['files']['plan-001.json']={'sha256':hashlib.sha256(planraw).hexdigest(),'byte_count':len(planraw)}
 (d/'experiment.json').write_bytes((json.dumps(manifest,indent=3)+'\r\n').encode())
 r=run_prepared_experiment(d,lambda:Transport(),expected_device_id=ID)
 result=analyze_experiment(d,encode(r),encode(g),b);result['future']={'keep':2**80}
 raw=encode(result);original={p.name:p.read_bytes() for p in d.iterdir()}
 before=tmp_path/'before';write_analysis_directory(result,before)
 expected_csv=(before/'measurements.csv').read_bytes();shutil.rmtree(d);shutil.rmtree(before)
 def no(*a,**k):raise AssertionError('Restoration opened a transport')
 monkeypatch.setattr(subprocess,'Popen',no);monkeypatch.setattr(socket,'socket',no)
 out=tmp_path/'recipient';status=restore_analysis(raw,out)
 assert status['status']=='restored' and status['analysis_status']=='joined'
 assert status['execution']=='not_attempted' and not status['physical_validation']
 for name,value in original.items():assert (out/'dossier'/name).read_bytes()==value
 for name,value in [('analysis-source.json',raw),('execution-report.json',encode(r)),('observations.osmell',encode(g)),('bindings.csv',b)]:assert (out/name).read_bytes()==value
 assert (out/'analysis/measurements.csv').read_bytes()==expected_csv
 recomputed=analyze_experiment(out/'dossier',(out/'execution-report.json').read_bytes(),(out/'observations.osmell').read_bytes(),(out/'bindings.csv').read_bytes())
 assert recomputed['tables']==result['tables']
 assert json.loads((out/'analysis-source.json').read_bytes())['future']==result['future']
 with pytest.raises(FileExistsError):restore_analysis(raw,out)
 assert (out/'analysis-source.json').read_bytes()==raw


@pytest.mark.parametrize('mode',['lost','refused','stop'])
def test_partial_states_and_supplied_values_restored(inputs,tmp_path,mode):
 d,r,g,b=inputs;stop=[False]
 def progress(report):
  if report['sequence'] and any(s['state']=='accepted' for s in report['sequence']['steps']):stop[0]=True
 r=run_prepared_experiment(d,lambda:Transport(mode),expected_device_id=ID,on_progress=progress,stop_requested=(lambda:stop[0]) if mode=='stop' else None)
 result=analyze_experiment(d,encode(r),encode(g),b);raw=encode(result);states=[t['receipt_state'] for t in result['tables']['trials']]
 shutil.rmtree(d);out=tmp_path/'restored';assert restore_analysis(raw,out)['analysis_status']=='partial'
 actual=json.loads((out/'analysis/analysis.json').read_bytes())
 assert [t['receipt_state'] for t in actual['tables']['trials']]==states
 assert len(actual['tables']['measurements'])==6


def test_node_receipt_original_snapshots(node_inputs,tmp_path):
 result=analysis(node_inputs);raw=encode(result);d,r,g,b=node_inputs;shutil.rmtree(d)
 out=tmp_path/'node-restored';restore_analysis(raw,out)
 assert (out/'execution-report.json').read_bytes()==encode(r)
 assert json.loads((out/'analysis/analysis.json').read_bytes())['tables']==result['tables']


@pytest.mark.parametrize('bad',['format','physical','tables','projection','context','hash','count-bool','base64','missing-plan','no-sequence','traversal','inventory','version'])
def test_bad_or_missing_originals_refuse_before_output(inputs,tmp_path,bad):
 doc=analysis(inputs)
 if bad=='format':doc['format']='future'
 if bad=='physical':doc['physical_validation']=True
 if bad=='tables':doc['tables']['measurements'][0]['value']=99
 if bad=='projection':doc['observation_projection']['context']['analysis_fixture']='changed'
 if bad=='context':doc['inputs']['prepared_experiment']['trial_order'].reverse()
 if bad=='hash':doc['inputs']['observations']['sha256']='0'*64
 if bad=='count-bool':doc['inputs']['bindings']['byte_count']=True
 if bad=='base64':doc['inputs']['bindings']['data']+='='
 if bad in ('missing-plan','no-sequence'):
  r=deepcopy(inputs[1])
  if bad=='missing-plan':del r['sequence']['steps'][0]['context']['input']
  else:r['sequence']=None
  doc['inputs']['execution_report']=_snapshot(encode(r))
 if bad in ('traversal','inventory','version'):
  context=doc['inputs']['prepared_experiment'];m=json.loads(base64.b64decode(context['manifest']['data']))
  if bad=='traversal':m['trials'][0]['plan_file']='../../outside'
  if bad=='version':m['version']='9'
  if bad=='inventory':del m['files']['source.osmell']
  context['manifest']=_snapshot(encode(m))
 out=tmp_path/'must-not-exist'
 with pytest.raises((ValueError,TypeError)):restore_analysis(encode(doc),out)
 assert not out.exists() and not (tmp_path/'outside').exists()


def test_cli_normal_refusal_and_collision(inputs,tmp_path,capsys):
 source=tmp_path/'analysis.json';source.write_bytes(encode(analysis(inputs)));out=tmp_path/'out'
 args=['restore-analysis',str(source),'--output-directory',str(out)]
 assert main(args)==0;assert main(args)==2
 source.write_bytes(b'{}');assert main(['restore-analysis',str(source),'--output-directory',str(tmp_path/'invalid')])==1
 assert not (tmp_path/'invalid').exists()


def test_bound_before_parse(tmp_path,monkeypatch):
 import opensmell.experimental.analysis_restore as m
 monkeypatch.setattr(m,'MAX_BYTES',1)
 with pytest.raises(ValueError):m.restore_analysis(b'{}',tmp_path/'no')
 assert not (tmp_path/'no').exists()
