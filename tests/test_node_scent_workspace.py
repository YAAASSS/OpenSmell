"""Installed Node-only first source-to-dossier-to-software entry."""
import base64,json,os,shutil,subprocess
from pathlib import Path
import pytest
from opensmell.experimental.experiment_run import load_prepared_experiment
from opensmell.experimental.mpegv import extract_mpegv_source
R=Path(__file__).resolve().parents[1]

@pytest.fixture(scope='module')
def installed(tmp_path_factory):
 p=tmp_path_factory.mktemp('node-starter');npm=shutil.which('npm');node=str(Path(shutil.which('node')).resolve())
 archives=[]
 for name in ['javascript','lifecycle-client']:
  x=subprocess.run([npm,'pack','--ignore-scripts','--json','--pack-destination',str(p)],cwd=R/'packages'/name,capture_output=True,check=True)
  archives.append(str(p/json.loads(x.stdout)[0]['filename']))
 (p/'package.json').write_text('{"private":true}')
 subprocess.run([npm,'install','--offline','--ignore-scripts','--no-audit','--no-fund','--package-lock=false',*archives],cwd=p,capture_output=True,check=True)
 return p,node

def call(installed,script,args,expected=0):
 root,node=installed
 r=subprocess.run([node,str(root/'node_modules/@opensmell/graph-reader'/script),*map(str,args)],env={**os.environ,'PATH':''},capture_output=True,timeout=20)
 assert r.returncode==expected,r.stderr.decode();return r

def init(installed,p):call(installed,'scent-workspace-cli.cjs',[p]);return p

def prepare(installed,p,out,expected=0):return call(installed,'scent-prepare-cli.cjs',[p,'--effect','authored_a','--effect','authored_b','--output-directory',out],expected)

def test_normal_installed_full_path_moved_and_sources_exact(installed,tmp_path):
 p=init(installed,tmp_path/'starter');out=tmp_path/'prepared';prepare(installed,p,out)
 for name,src in [('source.xml','examples/mpegv/authored.xml'),('source.json','examples/mpegv/source.json'),('policy-a.json','examples/mpegv/plan-policy.json'),('policy-b.json','examples/mpegv/plan-policy-b.json'),('device.cjs','examples/lifecycle_adapter/device.cjs')]:assert (p/name).read_bytes()==(R/src).read_bytes()
 expected={n:(p/n).read_bytes() for n in ('source.xml','source.json','policy-a.json','policy-b.json','trials.csv')}
 device=tmp_path/'software.cjs';shutil.copyfile(p/'device.cjs',device);shutil.rmtree(p)
 moved=tmp_path/'moved';out.rename(moved);plans,context=load_prepared_experiment(moved)
 graph=(moved/'source.osmell').read_bytes();assert extract_mpegv_source(graph)==expected['source.xml'] and extract_mpegv_source(graph,'declaration')==expected['source.json']
 profiles=json.loads((moved/'profiles.json').read_bytes())['profiles']
 for trial,policy in [('a1','policy-a.json'),('b','policy-b.json'),('a2','policy-a.json')]:
  prepared=json.loads(base64.b64decode(profiles[trial]['prepared']['data']));assert base64.b64decode(prepared['policy']['data'])==expected[policy]
 assert (moved/'trials.csv').read_bytes()==expected['trials.csv']
 assert [json.loads(p)['plan']['commands'][0]['intensity'] for p in plans]==[.25,.75,.25]
 root,node=installed;report=tmp_path/'report.json'
 args=[moved,'--software-command-json',json.dumps([node,str(device)]),'--expected-device-id','opensmell-node-simulator-001','--output',report]
 call(installed,'experiment-cli.cjs',args);r=json.loads(report.read_bytes());assert [s['state'] for s in r['steps']]==['completed']*3
 assert len({s['execution']['execution_id'] for s in r['steps']})==3
 before=report.read_bytes();call(installed,'experiment-cli.cjs',args,2);assert report.read_bytes()==before

@pytest.mark.parametrize('bad',['xml','declaration','order','policy','table','oversize','symlink'])
def test_refuses_before_output(installed,tmp_path,bad):
 p=init(installed,tmp_path/'starter');out=tmp_path/'absent'
 if bad=='xml':(p/'source.xml').write_bytes((p/'source.xml').read_bytes().replace(b'0.50',b'0.51'))
 if bad=='declaration':(p/'source.json').write_bytes((p/'source.json').read_bytes()+b'\n')
 if bad=='policy':
  f=p/'policy-b.json';d=json.loads(f.read_bytes());d['commands'][0]['intensity']=2;f.write_text(json.dumps(d))
 if bad=='table':(p/'trials.csv').write_text((p/'trials.csv').read_text().replace('a2,','missing,'))
 if bad=='oversize':(p/'policy-a.json').write_bytes(b' '*(65536+1))
 if bad=='symlink':
  f=p/'source.xml';f.rename(p/'actual.xml')
  try:f.symlink_to(p/'actual.xml')
  except OSError:pytest.skip('Symlink unavailable')
 if bad=='order':call(installed,'scent-prepare-cli.cjs',[p,'--effect','authored_b','--effect','authored_a','--output-directory',out],1)
 else:prepare(installed,p,out,1)
 assert not out.exists()

def test_api_esm_passive_collision_and_manifest_not_trusted(installed,tmp_path):
 root,node=installed
 script=r'''
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),{createRequire}=require('node:module'),{pathToFileURL}=require('node:url');
const rq=createRequire(path.join(process.argv[1],'package.json')),api=rq('@opensmell/graph-reader/scent-workspace'),p=process.argv[2];
require('node:child_process').spawn=()=>{throw Error('passive')};require('node:child_process').spawnSync=()=>{throw Error('passive')};require('node:net').connect=()=>{throw Error('offline')};global.fetch=()=>{throw Error('offline')};
(async()=>{const esm=await import(pathToFileURL(rq.resolve('@opensmell/graph-reader/scent-workspace').replace(/cjs$/,'mjs')).href);assert.equal(typeof esm.prepareScentWorkspace,'function');const r=api.initScentWorkspace(p);assert.equal(r.execution,'not_attempted');const before=fs.readFileSync(path.join(p,'workspace.json'));assert.throws(()=>esm.initScentWorkspace(p));assert.deepEqual(before,fs.readFileSync(path.join(p,'workspace.json')));
fs.writeFileSync(path.join(p,'workspace.json'),'informational only');fs.writeFileSync(path.join(p,'device.cjs'),'throw Error("must not execute")');await esm.prepareScentWorkspace(p,['authored_a','authored_b'],p+'-dossier');await assert.rejects(api.prepareScentWorkspace(p,['authored_a','authored_b'],p+'-dossier'));})();
'''
 r=subprocess.run([node,'-e',script,str(root),str(tmp_path/'api')],env={**os.environ,'PATH':''},capture_output=True,timeout=20);assert r.returncode==0,r.stderr
 load_prepared_experiment(tmp_path/'api-dossier')
