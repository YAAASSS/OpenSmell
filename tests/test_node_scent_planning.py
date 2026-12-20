"""Passive Node authoring -> independent installed-contract Python verification."""
import base64,hashlib,json,subprocess
from pathlib import Path
import pytest
from opensmell.experimental.mpegv import import_mpegv_scent
from opensmell.experimental.scent_plan import prepare_scent_plan,export_scent_plan,inspect_scent_plan
from opensmell.experimental.frame_export import encode_plan_frame
R=Path(__file__).resolve().parents[1]

def inputs():
 g=import_mpegv_scent((R/'examples/mpegv/authored.xml').read_bytes(),(R/'examples/mpegv/source.json').read_bytes(),effect_ids=['authored_a','authored_b'])
 p=json.loads((R/'examples/mpegv/plan-policy.json').read_bytes());p['source_sha256']=hashlib.sha256(g).hexdigest()
 return g,p

def run(tmp,g,p):
 (tmp/'g').write_bytes(g);(tmp/'p').write_bytes(p)
 return subprocess.run(['node',str(R/'packages/javascript/scent-plan-cli.cjs'),str(tmp/'g'),'--policy',str(tmp/'p'),'--output',str(tmp/'out')],capture_output=True,timeout=10)

@pytest.mark.parametrize('variant',['default','zero','unknown','channel','duration'])
def test_python_revalidates_node_plan(tmp_path,variant):
 g,p=inputs()
 if variant=='unknown':
  d=json.loads(g);d['unknown']=2**80+1;g=(json.dumps(d)+'\r\n').encode();p['source_sha256']=hashlib.sha256(g).hexdigest();p['unknown']=2**90+1
 if variant=='zero':p['commands'][0]['intensity']=0
 if variant=='channel':p['commands'][0]['channel']=1
 if variant=='duration':p['duration']=1
 policy=(json.dumps(p)+'\r\n').encode();r=run(tmp_path,g,policy);assert r.returncode==0,r.stderr
 raw=(tmp_path/'out').read_bytes();doc=json.loads(raw);prepared=base64.b64decode(doc['profile']['document']['prepared']['data'])
 assert base64.b64decode(json.loads(prepared)['source']['data'])==g
 assert base64.b64decode(json.loads(prepared)['policy']['data'])==policy
 assert inspect_scent_plan(prepared)['plan']==json.loads(export_scent_plan(prepare_scent_plan(g,policy)))['plan']
 encode_plan_frame(raw,json.dumps(p['capabilities']).encode())
 previous=raw;r=run(tmp_path,g,policy);assert r.returncode==2 and (tmp_path/'out').read_bytes()==previous

@pytest.mark.parametrize('field,value',[('source_sha256','stale'),('effect_id','missing'),('scent_uri','urn:wrong'),('value_policy','infer'),('duration',31),('duration',True),('commands',[{'channel':0,'intensity':2}]),('commands',[]),('format','wrong')])
def test_refuses_before_output(tmp_path,field,value):
 g,p=inputs();p[field]=value;r=run(tmp_path,g,json.dumps(p).encode());assert r.returncode==1 and not (tmp_path/'out').exists()

def test_passive_api_cjs_esm_and_owned_copies(tmp_path):
 g,p=inputs();(tmp_path/'g').write_bytes(g);(tmp_path/'p').write_bytes(json.dumps(p).encode())
 script="""
const assert=require('node:assert/strict'),fs=require('node:fs'),{pathToFileURL}=require('node:url');
const api=require(process.argv[1]),g=fs.readFileSync(process.argv[2]),p=fs.readFileSync(process.argv[3]);
require('node:child_process').spawn=()=>{throw Error('process forbidden')};global.fetch=()=>{throw Error('network forbidden')};
(async()=>{const esm=await import(pathToFileURL(process.argv[1].replace(/cjs$/,'mjs')).href);const a=api.planScentBytes(g,p);assert.deepEqual(a,esm.planScentBytes(g,p));a.fill(0);assert.notDeepEqual(a,api.planScentBytes(g,p));})();
"""
 r=subprocess.run(['node','-e',script,str(R/'packages/javascript/scent-planning.cjs'),str(tmp_path/'g'),str(tmp_path/'p')],capture_output=True,timeout=10);assert r.returncode==0,r.stderr
