"""Independent XML/policy/dossier reconstruction; no transport on invalid tails."""
import base64,hashlib,json,shutil,subprocess
from pathlib import Path
import pytest
from opensmell.experimental.mpegv import import_mpegv_scent
from opensmell.experimental.scent_plan import prepare_scent_plan,export_scent_plan
from opensmell.experimental.experiment import prepare_experiment,prepare_experiment_profiles
from opensmell.experimental.frame_export import _snapshot
R=Path(__file__).resolve().parents[1]
XML=(R/'examples/mpegv/authored.xml').read_bytes()


def make(root,xml=XML,shared=False,zero=False,unknown=False):
 g=import_mpegv_scent(xml,(R/'examples/mpegv/source.json').read_bytes(),effect_ids=['authored_a','authored_b'])
 if unknown:
  doc=json.loads(g);doc['future']={'odd':2**75+1};g=(json.dumps(doc,indent=3)+'\r\n').encode()
 profiles={};rows=['trial_id,resource_id,duration,note']
 for identity,src in [('a','plan-policy.json'),('b','plan-policy.json' if shared else 'plan-policy-b.json')]:
  p=json.loads((R/'examples/mpegv'/src).read_bytes());p['source_sha256']=hashlib.sha256(g).hexdigest()
  if zero:p['commands'][0]['intensity']=0
  p['future']={'odd':2**70+1}
  a=json.loads(export_scent_plan(prepare_scent_plan(g,json.dumps(p).encode())))
  profile=a['profile']['document'];profile['future']={'odd':2**80+1};profiles[identity]=profile
  rows.append(f'{identity},{a["request"]["resource_id"]},0.1,caller')
 table=('\r\n'.join(rows)+'\r\n').encode();target=root/'dossier'
 if shared:prepare_experiment(table,g,json.dumps(profiles['a']).encode(),target)
 else:prepare_experiment_profiles(table,g,json.dumps({'format':'org.opensmell.experimental.trial-profiles','version':'0.1','profiles':profiles}).encode(),target)
 return target


def node(d,invalid=False):
 script=r'''
const assert=require('node:assert/strict'),fs=require('node:fs');
const api=require(process.argv[1]);let calls=0;
require('node:child_process').spawn=()=>{throw Error('Loader started process')};
global.fetch=()=>{throw Error('Loader fetched data')};
(async()=>{
 if(process.argv[3]==='invalid'){
  await assert.rejects(api.runPreparedExperiment(process.argv[2],()=>{calls++;throw Error('Must not connect')},{expectedDeviceId:'explicit'}));
  assert.equal(calls,0);console.log('refused-before-connect');
 }else{const r=await api.loadPreparedExperiment(process.argv[2]);console.log(JSON.stringify({context:r.context,plans:r.plans.map(b=>Buffer.from(b).toString('base64'))}));}
})().catch(e=>{console.error(e);process.exitCode=1;});
'''
 p=subprocess.run(['node','-e',script,str(R/'packages/javascript/experiment.cjs'),str(d),'invalid' if invalid else 'valid'],capture_output=True,timeout=20)
 assert p.returncode==0,p.stderr.decode();return p.stdout


@pytest.mark.parametrize('variant',['default','shared','zero','unknown','prefix','entities','opaque','reordered'])
def test_original_bytes_and_independent_namespace_projection(tmp_path,variant):
 xml=XML
 if variant=='prefix':xml=xml.replace(b'xmlns:sev=',b'xmlns:other=').replace(b'sev:ScentType',b'other:ScentType')
 if variant=='entities':xml=xml.replace(b'urn:example:authored-scent-a',b'urn:example:authored-scent-&#97;')
 if variant=='opaque':xml=xml.replace(b'</SEM>',b'<other xmlns="urn:future" id="opaque"><nested odd="unchanged"/></other></SEM>')
 d=make(tmp_path,xml,shared=variant=='shared',zero=variant=='zero',unknown=variant=='unknown')
 if variant=='reordered':
  p=d/'plan-002.json';a=json.loads(p.read_bytes());a['plan']=dict(reversed(list(a['plan'].items())));p.write_text(json.dumps(a));refresh(d)
 original={p.name:p.read_bytes() for p in d.iterdir()};d.rename(tmp_path/'moved');d=tmp_path/'moved'
 actual=json.loads(node(d))
 for i,b in enumerate(actual['plans'],1):assert base64.b64decode(b)==original[f'plan-{i:03d}.json']
 assert base64.b64decode(actual['context']['retained_inputs']['source.osmell']['data'])==original['source.osmell']


def refresh(d):
 m=json.loads((d/'experiment.json').read_bytes())
 for name in m['files']:
  b=(d/name).read_bytes();m['files'][name]={'sha256':hashlib.sha256(b).hexdigest(),'byte_count':len(b)}
 (d/'experiment.json').write_text(json.dumps(m))


@pytest.mark.parametrize('bad',['plan','request','profile-cap','prepared-plan','source-hash','uri','inactive','duplicate-channel','bool-channel','duration','snapshot','mapper','policy-values','source-graph','canonical','mixed-core','doctype','malformed','qname','timing','xml-id','xml-depth'])
def test_late_stale_or_invalid_sources_preflight_all(tmp_path,bad):
 d=make(tmp_path);path=d/'profiles.json';bundle=json.loads(path.read_bytes());profile=bundle['profiles']['b']
 prepared=json.loads(base64.b64decode(profile['prepared']['data']));policy=json.loads(base64.b64decode(prepared['policy']['data']))
 if bad in ('plan','request'):
  p=d/'plan-002.json';a=json.loads(p.read_bytes())
  if bad=='plan':a['plan']['commands'][0]['intensity']=.2
  else:a['request']['duration']=.2
  p.write_text(json.dumps(a))
 elif bad in ('source-graph','mixed-core','doctype','malformed','qname','timing','xml-id','xml-depth'):
  p=d/'source.osmell';g=json.loads(p.read_bytes())
  if bad=='source-graph':g['resources'][0]['attributes']['activate']='false'
  elif bad=='mixed-core':g['org.opensmell.experimental.core-perceptual-selection']={}
  else:
   x=XML
   if bad=='doctype':x=x.replace(b'<!--',b'<!DOCTYPE SEM [<!ENTITY x "a">]><!--',1)
   if bad=='malformed':x+=b'<unclosed>'
   if bad=='qname':x=x.replace(b'xmlns:sev="urn:mpeg:mpeg-v:2010:01-SEV-NS"',b'xmlns:sev="urn:wrong"')
   if bad=='timing':x=x.replace(b'id="authored_a"',b'id="authored_a" duration="1"')
   if bad=='xml-id':x=x.replace(b'</SEM>',b'<other id="authored_a"/></SEM>')
   if bad=='xml-depth':x=x.replace(b'</SEM>',b'<x>'*33+b'</x>'*33+b'</SEM>')
   g['org.opensmell.experimental.mpegv-scent-import']['xml']=_snapshot(x)
  p.write_text(json.dumps(g))
 else:
  if bad=='profile-cap':profile['capabilities']['channels'][0]['max_intensity']=.1
  if bad=='prepared-plan':prepared['plan']['commands'][0]['intensity']=.1
  if bad=='source-hash':policy['source_sha256']='0'*64
  if bad=='uri':policy['scent_uri']='urn:other'
  if bad=='inactive':policy['effect_id']='authored_b';policy['scent_uri']='urn:example:authored-scent-b'
  if bad=='duplicate-channel':policy['commands']*=2
  if bad=='bool-channel':policy['commands'][0]['channel']=True
  if bad=='duration':policy['duration']=31
  if bad=='mapper':profile['mapper']='unknown'
  if bad=='policy-values':policy['value_policy']='normalize-source-intensity'
  if bad=='canonical':profile['prepared']['data']+='='
  elif bad=='snapshot':profile['prepared']['sha256']='0'*64
  else:
   prepared['policy']=_snapshot(json.dumps(policy).encode());profile['prepared']=_snapshot(json.dumps(prepared).encode())
  path.write_text(json.dumps(bundle))
 refresh(d);assert node(d,True).strip()==b'refused-before-connect'

@pytest.mark.parametrize('bad',['selected-text','blank-declaration'])
def test_source_reconstruction_does_not_hide_python_nonblank_boundaries(tmp_path,bad):
 from uuid import uuid5,NAMESPACE_URL
 g=json.loads(import_mpegv_scent(XML,(R/'examples/mpegv/source.json').read_bytes(),effect_ids=['authored_a','authored_b']))
 key='org.opensmell.experimental.mpegv-scent-import';xml=XML;decl=base64.b64decode(g[key]['declaration']['data'])
 if bad=='selected-text':xml=xml.replace(b'intensity-range="0 1"/>',b'intensity-range="0 1">\xef\xbb\xbf</Effect>')
 else:
  d=json.loads(decl);d['source_name']='\x85';decl=json.dumps(d).encode()
 g[key]['xml']=_snapshot(xml);g[key]['declaration']=_snapshot(decl)
 for resource in g['resources']:
  name='https://opensmell.org/experimental/mpegv2010/'+hashlib.sha256(xml).hexdigest()+'/'+hashlib.sha256(decl).hexdigest()+'/'+resource['source_effect_id']
  resource['id']='urn:uuid:'+str(uuid5(NAMESPACE_URL,name))
 p=tmp_path/'graph.json';p.write_text(json.dumps(g))
 script="const assert=require('node:assert/strict');const{ scentSelections}=require(process.argv[1]);assert.throws(()=>scentSelections(require('node:fs').readFileSync(process.argv[2])));"
 subprocess.run(['node','-e',script,str(R/'packages/javascript/scent.cjs'),str(p)],check=True,timeout=20)
