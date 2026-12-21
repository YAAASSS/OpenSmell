"""Passive source-retaining target-specific recipe; installed native proof is separate."""
import base64,json,shutil,subprocess
from pathlib import Path
import pytest
from opensmell.experimental.mpegv import import_mpegv_scent
from opensmell.experimental.experiment_run import load_prepared_experiment
R=Path(__file__).resolve().parents[1]

@pytest.fixture(scope='module')
def installed(tmp_path_factory):
 d=tmp_path_factory.mktemp('native-scent-node')
 packed=subprocess.run(['npm','pack',str(R/'packages/javascript'),'--ignore-scripts','--json','--pack-destination',str(d)],capture_output=True,timeout=60)
 assert packed.returncode==0,packed.stderr
 archive=d/json.loads(packed.stdout)[0]['filename']
 p=subprocess.run(['npm','install','--prefix',str(d),'--offline','--ignore-scripts','--no-audit','--no-fund','--package-lock=false',str(archive)],capture_output=True,timeout=60)
 assert p.returncode==0,p.stderr
 shutil.copyfile(R/'examples/developer_kit/prepare_native_scent.cjs',d/'prepare.cjs');return d

def inputs(tmp):
 g=import_mpegv_scent((R/'examples/mpegv/authored.xml').read_bytes(),(R/'examples/mpegv/source.json').read_bytes(),effect_ids=['authored_a','authored_b'])
 (tmp/'graph').write_bytes(g)
 for k in ('a','b'):shutil.copyfile(R/f'examples/developer_kit/native-scent-policy-{k}.json',tmp/k)
 return g

def run(installed,tmp,expected=0):
 p=subprocess.run(['node',str(installed/'prepare.cjs'),'--graph',str(tmp/'graph'),'--policy-a',str(tmp/'a'),'--policy-b',str(tmp/'b'),'--output-directory',str(tmp/'dossier')],capture_output=True,timeout=20)
 assert p.returncode==expected,p.stderr;return tmp/'dossier'

def test_exact_aba_and_caller_extension(installed,tmp_path):
 g=inputs(tmp_path);p=json.loads((tmp_path/'b').read_bytes());p['opaque']={'odd':2**80+1};(tmp_path/'b').write_bytes((json.dumps(p)+'\r\n').encode())
 raw=(tmp_path/'b').read_bytes();d=run(installed,tmp_path);plans,_=load_prepared_experiment(d)
 assert [json.loads(p)['plan']['commands'][0]['intensity'] for p in plans]==[.25,.75,.25]
 profile=json.loads((d/'profiles.json').read_bytes())['profiles']['second']
 prepared=json.loads(base64.b64decode(profile['prepared']['data']));assert base64.b64decode(prepared['policy']['data'])==raw and base64.b64decode(prepared['source']['data'])==g
 saved={p.name:p.read_bytes() for p in d.iterdir()};run(installed,tmp_path,1);assert saved=={p.name:p.read_bytes() for p in d.iterdir()}

@pytest.mark.parametrize('bad',['identity','channel','wide-duration','duration-low','duration-high','stale-source','missing-effect','source-intensity','too-big'])
def test_whole_late_policy_refusal_before_output(installed,tmp_path,bad):
 inputs(tmp_path);p=json.loads((tmp_path/'b').read_bytes())
 if bad=='identity':p['capabilities']['device_id']='other'
 if bad=='channel':p['capabilities']['channels'].append({'channel':9,'min_intensity':0,'max_intensity':1});p['commands'][0]['channel']=9
 if bad=='wide-duration':p['capabilities']['max_duration']=30
 if bad=='duration-low':p['duration']=.099
 if bad=='duration-high':p['duration']=5.001
 if bad=='stale-source':p['source_sha256']='stale'
 if bad=='missing-effect':p['effect_id']='absent'
 if bad=='source-intensity':p['value_policy']='normalize'
 (tmp_path/'b').write_text(json.dumps(p))
 if bad=='too-big':(tmp_path/'b').write_bytes(b' '*65537)
 run(installed,tmp_path,1);assert not (tmp_path/'dossier').exists()

def test_passive_without_child_or_network(installed,tmp_path):
 inputs(tmp_path)
 code="const cp=require('node:child_process');cp.spawn=()=>{throw Error('passive')};global.fetch=()=>{throw Error('offline')};require(process.argv[1]).main(process.argv.slice(2)).catch(e=>{console.error(e);process.exitCode=1;});"
 args=['--graph',str(tmp_path/'graph'),'--policy-a',str(tmp_path/'a'),'--policy-b',str(tmp_path/'b'),'--output-directory',str(tmp_path/'dossier')]
 p=subprocess.run(['node','-e',code,str(installed/'prepare.cjs'),*args],capture_output=True,timeout=20);assert p.returncode==0,p.stderr
