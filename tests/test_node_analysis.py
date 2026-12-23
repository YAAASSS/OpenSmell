"""Installed independent passive analysis -> Python reconstruction, no transport."""
import base64,json,os,shutil,subprocess
from copy import deepcopy
from pathlib import Path
import pytest
from opensmell.experimental.experiment_run import load_prepared_experiment
from opensmell.experimental.frame_export import _snapshot
from opensmell.experimental.trial_analysis import analyze_experiment
from opensmell.experimental.analysis_restore import restore_analysis
from tools.prepare_authored_scent_dossier import prepare
R=Path(__file__).resolve().parents[1]
def encode(x):return (json.dumps(x,ensure_ascii=True)+'\r\n').encode()

@pytest.fixture(scope='module')
def installed(tmp_path_factory):
 p=tmp_path_factory.mktemp('installed-analysis');npm=shutil.which('npm');node=str(Path(shutil.which('node')).resolve())
 pack=subprocess.run([npm,'pack','--ignore-scripts','--json','--pack-destination',str(p)],cwd=R/'packages/javascript',capture_output=True,check=True)
 (p/'package.json').write_text('{"private":true}')
 subprocess.run([npm,'install','--offline','--ignore-scripts','--no-audit','--no-fund','--package-lock=false',str(p/json.loads(pack.stdout)[0]['filename'])],cwd=p,capture_output=True,check=True)
 return p,node

@pytest.fixture
def values(tmp_path):
 d=tmp_path/'dossier';prepare(R,d);plans,c=load_prepared_experiment(d)
 report={'format':'org.opensmell.experimental.node-experiment','version':'0.1','experimental':True,'physical_validation':False,'status':'completed','prepared_experiment':c,'steps':[],'future':2**85+1}
 for i,t in enumerate(c['trial_order']):
  eid=f'exec-{i}';rid=f'request-{i}'
  report['steps'].append({**deepcopy(t),'input':_snapshot(plans[i]),'state':'completed','request_id':rid,'execution':{'state':'completed','request_id':rid,'execution_id':eid,'observation':{'profile':'local-simulator-lifecycle-v1','state':'completed','execution_id':eid}}})
 return d,report,json.loads((R/'examples/mpegv/authored-observations.osmell').read_bytes()),(R/'examples/mpegv/authored-bindings.csv').read_bytes()

def cli(installed,tmp,v,expected=0):
 d,r,g,b=v
 for n,raw in [('report',encode(r)),('observations',encode(g)),('bindings',b)]: (tmp/n).write_bytes(raw)
 root,node=installed
 result=subprocess.run([node,str(root/'node_modules/@opensmell/graph-reader/analysis-cli.cjs'),str(d),'--report',str(tmp/'report'),'--observations',str(tmp/'observations'),'--bindings',str(tmp/'bindings'),'--output',str(tmp/'analysis.json')],env={**os.environ,'PATH':''},capture_output=True,timeout=20)
 assert result.returncode==expected,result.stderr.decode();return tmp/'analysis.json'

@pytest.mark.parametrize('variant',['complete','stopped','unknown','rejected','not_attempted','pending','accepted','running','future','duplicate-binding','unmatched','empty-bindings','unmeasured','unresolved','unicode'])
def test_full_known_parity_and_restore(installed,values,tmp_path,variant):
 d,r,g,b=values;s=r['steps'][1]
 if variant in ['stopped','unknown','rejected','not_attempted','pending','accepted','running','future']:
  s['state']=variant;r['status']=variant if variant in ['stopped','unknown','rejected'] else 'incomplete'
  if variant in ['not_attempted','pending','future']:s.pop('execution')
  else:
   s['execution']['state']=variant
   if variant=='rejected':s['execution']['execution_id']=None;s['execution'].pop('observation')
   elif variant in ['stopped','running']:s['execution']['observation']['state']=variant
 if variant=='duplicate-binding':b+=b'a1,authored-observation-b,duplicate\n'
 if variant=='unmatched':b+=b'missing,absent,opaque\n'
 if variant=='empty-bindings':b=b'trial_id,observation_id\n'
 if variant=='unmeasured':g['resources'][1]['results']=[]
 if variant=='unresolved':g['resources'][1]['stimulus']['resource_id']='absent'
 if variant=='unicode':g['future']={'keep':'\u0085🌿','integer':2**90+1}
 expected=analyze_experiment(d,encode(r),encode(g),b)
 out=cli(installed,tmp_path,(d,r,g,b),0 if expected['status']=='joined' else 3);raw=out.read_bytes();assert json.loads(raw)==expected
 assert base64.b64decode(json.loads(raw)['inputs']['observations']['data'])==encode(g)
 restore_analysis(raw,tmp_path/'restored')
 before=raw;cli(installed,tmp_path,(d,r,g,b),2);assert out.read_bytes()==before

@pytest.mark.parametrize('bad',['physical','experimental','context','ordinal-bool','request','duplicate-request','execution','duplicate-execution','observation','input','aggregate','scheme','resource','target','unit','value','scale','duplicate-id','csv','oversize','unsafe-number'])
def test_refuses_before_output(installed,values,tmp_path,bad):
 d,r,g,b=values;s=r['steps'][1];m=g['resources'][1]['results'][0]['data']['measurements'][0]
 if bad=='physical':r['physical_validation']=True
 if bad=='experimental':r['experimental']=False
 if bad=='context':r['prepared_experiment']['trial_order'].reverse()
 if bad=='ordinal-bool':s['ordinal']=True
 if bad=='request':s['execution']['request_id']='different'
 if bad=='duplicate-request':s['request_id']=s['execution']['request_id']=r['steps'][0]['request_id']
 if bad=='execution':s.pop('execution')
 if bad=='duplicate-execution':s['execution']['execution_id']=r['steps'][0]['execution']['execution_id'];s['execution']['observation']['execution_id']=s['execution']['execution_id']
 if bad=='observation':s['execution']['observation']['state']='stopped'
 if bad=='input':s['input']['sha256']='0'*64
 if bad=='aggregate':s['state']='unknown';s['execution']['state']='unknown'
 if bad=='scheme':g['resources'][1]['results'][0]['scheme']['version']='future'
 if bad=='resource':g['resources'].append({'id':'unknown','type':'org:future'})
 if bad=='target':g['resources'][1]['target']={'resource_id':'caller'}
 if bad=='unit':m['unit']='\u0085'
 if bad=='value':m['value']=False
 if bad=='scale':m['scale']['max']=0
 if bad=='duplicate-id':g['resources'][2]['id']=g['resources'][1]['id']
 if bad=='csv':b=b'trial_id,observation_id\na1\n'
 if bad=='oversize':g['too_large']='x'*1048576
 if bad=='unsafe-number':m['scale']['max']=2**60
 out=cli(installed,tmp_path,(d,r,g,b),1);assert not out.exists()

def test_installed_api_esm_passive(installed,values,tmp_path):
 d,r,g,b=values
 for n,raw in [('report',encode(r)),('observations',encode(g)),('bindings',b)]: (tmp_path/n).write_bytes(raw)
 root,node=installed
 script=r'''
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),{createRequire}=require('node:module'),{pathToFileURL}=require('node:url');
const rq=createRequire(path.join(process.argv[1],'package.json')),api=rq('@opensmell/graph-reader/analysis'),out=process.argv[3],read=n=>fs.readFileSync(path.join(out,n));
require('node:child_process').spawn=()=>{throw Error('passive')};require('node:child_process').spawnSync=()=>{throw Error('passive')};require('node:net').connect=()=>{throw Error('offline')};global.fetch=()=>{throw Error('offline')};
(async()=>{const esm=await import(pathToFileURL(rq.resolve('@opensmell/graph-reader/analysis').replace(/cjs$/,'mjs')).href),a=await api.analyzeExperiment(process.argv[2],read('report'),read('observations'),read('bindings'));assert.deepEqual(a,await esm.analyzeExperiment(process.argv[2],read('report'),read('observations'),read('bindings')));})();
'''
 x=subprocess.run([node,'-e',script,str(root),str(d),str(tmp_path)],env={**os.environ,'PATH':''},capture_output=True,timeout=20);assert x.returncode==0,x.stderr
