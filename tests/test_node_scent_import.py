"""Installed Node raw source entry, independently reconstructed by Python."""
import json,os,shutil,subprocess
from pathlib import Path
import pytest
from opensmell.experimental.mpegv import import_mpegv_scent,inspect_mpegv_scent,extract_mpegv_source
R=Path(__file__).resolve().parents[1]
XML=(R/'examples/mpegv/authored.xml').read_bytes()
DECL=(R/'examples/mpegv/source.json').read_bytes()
IDS=['authored_a','authored_b']

@pytest.fixture(scope='module')
def installed(tmp_path_factory):
 p=tmp_path_factory.mktemp('installed-scent-import');npm=shutil.which('npm');node=str(Path(shutil.which('node')).resolve())
 pack=subprocess.run([npm,'pack','--ignore-scripts','--json','--pack-destination',str(p)],cwd=R/'packages/javascript',capture_output=True,check=True)
 (p/'package.json').write_text('{"private":true}')
 subprocess.run([npm,'install','--offline','--ignore-scripts','--no-audit','--no-fund','--package-lock=false',str(p/json.loads(pack.stdout)[0]['filename'])],cwd=p,capture_output=True,check=True)
 return p,node

def run(tmp,installed,xml=XML,decl=DECL,ids=IDS):
 root,node=installed;(tmp/'xml').write_bytes(xml);(tmp/'decl').write_bytes(decl)
 return subprocess.run([node,str(root/'node_modules/@opensmell/graph-reader/scent-import-cli.cjs'),str(tmp/'xml'),'--source',str(tmp/'decl'),*[x for i in ids for x in ('--effect',i)],'--output',str(tmp/'out')],env={**os.environ,'PATH':''},capture_output=True,timeout=10)

@pytest.mark.parametrize('variant',['default','reverse','one','prefix','default-type','unknown','unicode','bom','comments','crlf'])
def test_exact_sources_python_reconstruction(tmp_path,installed,variant):
 xml=XML;decl=DECL;ids=IDS
 if variant=='reverse':ids=IDS[::-1]
 if variant=='one':ids=IDS[:1]
 if variant=='prefix':xml=xml.replace(b'xmlns:sev=',b'xmlns:renamed=').replace(b'sev:ScentType',b'renamed:ScentType')
 if variant=='default-type':xml=xml.replace(b'xsi:type="sev:ScentType"',b'xmlns="urn:mpeg:mpeg-v:2010:01-SEV-NS" xsi:type="ScentType"').replace(b'<Effect ',b'<s:Effect xmlns:s="urn:mpeg:mpeg-v:2010:01-SEDL-NS" ')
 if variant=='unknown':
  xml=xml.replace(b'</SEM>',b'<Effect xmlns:f="urn:caller:future" xsi:type="f:Unknown" id="future" opaque="keep"/></SEM>')
  decl=decl.rstrip()[:-1]+b',"unknown":900719925474099312345678901234567890}\r\n'
 if variant=='unicode':xml=xml.replace(b'urn:example:authored-scent-a','urn:example:é🌿'.encode());decl=json.dumps({**json.loads(decl),'source_name':'é🌿'} ,ensure_ascii=False).encode()
 if variant=='bom':xml=b'\xef\xbb\xbf'+xml
 if variant=='comments':xml=xml.replace(b'</SEM>',b'<!-- retained & not interpreted --></SEM>')
 if variant=='crlf':xml=xml.replace(b'\n',b'\r\n');decl=decl.replace(b'\n',b'\r\n')
 r=run(tmp_path,installed,xml,decl,ids);assert r.returncode==0,r.stderr
 graph=(tmp_path/'out').read_bytes();assert graph==import_mpegv_scent(xml,decl,effect_ids=ids)
 assert inspect_mpegv_scent(graph)['experimental'] and extract_mpegv_source(graph)==xml
 assert extract_mpegv_source(graph,'declaration')==decl
 (tmp_path/'xml').unlink();(tmp_path/'decl').unlink();(tmp_path/'out').rename(tmp_path/'moved')
 assert extract_mpegv_source((tmp_path/'moved').read_bytes())==xml

@pytest.mark.parametrize('bad',['doctype','entity','malformed','utf16','encoding','deep','oversize','timing-root','timing-effect','units','alias','nan','range','outside','child','type','namespace','duplicate-id','missing-id','duplicate-selection','invalid-declaration','duplicate-json','blank-declaration','declaration-limit'])
def test_refuses_before_output(tmp_path,installed,bad):
 xml=XML;decl=DECL;ids=IDS
 if bad=='doctype':xml=b'<!DOCTYPE SEM SYSTEM "file:///not-read">'+XML.split(b'?>',1)[1]
 if bad=='entity':xml=b'<!DOCTYPE SEM [<!ENTITY x "expand">]>'+XML.split(b'?>',1)[1]
 if bad=='malformed':xml=b'<SEM'
 if bad=='utf16':xml=xml.decode().encode('utf-16')
 if bad=='encoding':xml=xml.replace(b'UTF-8',b'ISO-8859-1')
 if bad=='deep':xml=b'<a>'*33+b'</a>'*33
 if bad=='oversize':xml=b' '*(262144+1)
 if bad=='timing-root':xml=xml.replace(b'<SEM ',b'<SEM timeScale="1000" ')
 if bad=='timing-effect':xml=xml.replace(b'id="authored_a"',b'id="authored_a" duration="5"')
 if bad=='units':xml=xml.replace(b'id="authored_a"',b'id="authored_a" unit="ml"')
 if bad=='alias':xml=xml.replace(b'urn:example:authored-scent-a',b':SCENT:rose')
 if bad=='nan':xml=xml.replace(b'0.50',b'NaN')
 if bad=='range':xml=xml.replace(b'intensity-range="0 1"',b'intensity-range="1 0"')
 if bad=='outside':xml=xml.replace(b'0.50',b'2.00')
 if bad=='child':xml=xml.replace(b'intensity-range="0 1"/>',b'intensity-range="0 1"><Unknown/></Effect>')
 if bad=='type':xml=xml.replace(b'sev:ScentType',b'sev:WindType')
 if bad=='namespace':xml=xml.replace(b'2010:01-SEV',b'2018:01-SEV')
 if bad=='duplicate-id':xml=xml.replace(b'id="authored_b"',b'id="authored_a"')
 if bad=='missing-id':ids=['missing']
 if bad=='duplicate-selection':ids=['authored_a','authored_a']
 if bad=='invalid-declaration':decl=b'null'
 if bad=='duplicate-json':decl=b'{"source_name":"one","source_name":"two","license":"x","reference":"x"}'
 if bad=='blank-declaration':decl=json.dumps({**json.loads(decl),'license':'\u0085'}).encode()
 if bad=='declaration-limit':decl=b' '*(65536+1)
 r=run(tmp_path,installed,xml,decl,ids);assert r.returncode==1 and not (tmp_path/'out').exists(),r.stderr

def test_passive_installed_api_esm_owned_copies_and_collision(tmp_path,installed):
 root,node=installed;r=run(tmp_path,installed);assert r.returncode==0,r.stderr
 prior=(tmp_path/'out').read_bytes();r=run(tmp_path,installed);assert r.returncode==2 and (tmp_path/'out').read_bytes()==prior
 script=r"""
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),{createRequire}=require('node:module'),{pathToFileURL}=require('node:url');
const rq=createRequire(path.join(process.argv[1],'package.json')),api=rq('@opensmell/graph-reader/scent-import');
const xml=fs.readFileSync(process.argv[2]),decl=fs.readFileSync(process.argv[3]),ids=['authored_a','authored_b'];
require('node:child_process').spawn=()=>{throw Error('passive only')};require('node:net').connect=()=>{throw Error('offline only')};global.fetch=()=>{throw Error('offline only')};
(async()=>{const esm=await import(pathToFileURL(rq.resolve('@opensmell/graph-reader/scent-import').replace(/cjs$/,'mjs')).href);const a=api.importScentBytes(xml,decl,ids);assert.deepEqual(a,esm.importScentBytes(xml,decl,ids));a.fill(0);assert.notDeepEqual(a,api.importScentBytes(xml,decl,ids));for(const bad of [[],['a'] .concat(Array(16).fill('b')),['bad id'],null])assert.throws(()=>api.importScentBytes(xml,decl,bad));assert.throws(()=>api.importScentBytes('xml',decl,ids));assert.throws(()=>api.importScentBytes(xml,'decl',ids));})();
"""
 r=subprocess.run([node,'-e',script,str(root),str(tmp_path/'xml'),str(tmp_path/'decl')],env={**os.environ,'PATH':''},capture_output=True,timeout=10);assert r.returncode==0,r.stderr
