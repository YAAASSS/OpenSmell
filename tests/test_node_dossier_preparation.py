"""Independent passive compiler boundary: installed-compatible0.2 and no output on error."""
import json,shutil,subprocess
from pathlib import Path
import pytest
from tools.prepare_authored_scent_dossier import prepare
from opensmell.experimental.experiment_run import load_prepared_experiment
R=Path(__file__).resolve().parents[1]

def seed(tmp):
 d=tmp/'python';prepare(R,d);return d

def compile(tmp,d,expected=0):
 out=tmp/'node'
 p=subprocess.run(['node',str(R/'packages/javascript/prepare-experiment-cli.cjs'),str(d/'trials.csv'),'--graph',str(d/'source.osmell'),'--profiles',str(d/'profiles.json'),'--output-directory',str(out)],capture_output=True,timeout=20)
 assert p.returncode==expected,p.stderr.decode();return out

def test_aba_python_reconstruction_and_moved_originals(tmp_path):
 d=seed(tmp_path);out=compile(tmp_path,d)
 plans,context=load_prepared_experiment(out)
 assert [json.loads(p)['plan']['commands'][0]['intensity'] for p in plans]==[.25,.75,.25]
 for name in ['trials.csv','source.osmell','profiles.json']:assert (out/name).read_bytes()==(d/name).read_bytes()
 shutil.rmtree(d);moved=tmp_path/'moved';out.rename(moved);load_prepared_experiment(moved)
 p=subprocess.run(['node','-e',"require(process.argv[1]).loadPreparedExperiment(process.argv[2]).catch(e=>{console.error(e);process.exitCode=1})",str(R/'packages/javascript/experiment.cjs'),str(moved)],capture_output=True,timeout=15);assert p.returncode==0,p.stderr

@pytest.mark.parametrize('bad',['last-duration','duplicate','ragged','empty','quote','extra-profile','missing-profile','late-policy','stale-source','unsafe-number','too-many','too-large'])
def test_before_output(tmp_path,bad):
 d=seed(tmp_path);table=d/'trials.csv';bundle=d/'profiles.json'
 s=table.read_text();p=json.loads(bundle.read_bytes())
 if bad=='last-duration':s=s.rsplit('0.1',1)[0]+'31'+s.rsplit('0.1',1)[1]
 if bad=='duplicate':s=s.replace('a2,','a1,')
 if bad=='ragged':s+='x,y\n'
 if bad=='empty':s=''
 if bad=='quote':s+='"unclosed'
 if bad=='extra-profile':p['profiles']['extra']=p['profiles']['a1']
 if bad=='missing-profile':del p['profiles']['a2']
 if bad=='late-policy':p['profiles']['a2']['prepared']['sha256']='stale'
 if bad=='stale-source':(d/'source.osmell').write_bytes(b'{}')
 if bad=='unsafe-number':p['profiles']['a2']['capabilities']['max_duration']=1e100
 if bad=='too-many':s+=''.join('x'+str(i)+',x,0.1,n\n' for i in range(17))
 if bad=='too-large':s+='x'*65536
 table.write_text(s);bundle.write_text(json.dumps(p));compile(tmp_path,d,1);assert not (tmp_path/'node').exists()

def test_exclusive_passive_api_and_opaque_csv(tmp_path):
 d=seed(tmp_path);table=d/'trials.csv';table.write_bytes(table.read_bytes().replace(b'authored-A',b'"opaque,\r\nquote"" and text"'))
 script=r'''
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),{pathToFileURL}=require('node:url');
const api=require(process.argv[1]),d=process.argv[2],out=process.argv[3];
require('node:child_process').spawn=()=>{throw Error('passive')};global.fetch=()=>{throw Error('offline')};
(async()=>{const esm=await import(pathToFileURL(process.argv[1].replace(/cjs$/,'mjs')).href);assert.equal(typeof esm.prepareExperimentProfiles,'function');const b=n=>fs.readFileSync(path.join(d,n));await api.prepareExperimentProfiles(b('trials.csv'),b('source.osmell'),b('profiles.json'),out);const saved=fs.readFileSync(path.join(out,'experiment.json'));await assert.rejects(esm.prepareExperimentProfiles(b('trials.csv'),b('source.osmell'),b('profiles.json'),out));assert.deepEqual(saved,fs.readFileSync(path.join(out,'experiment.json')));})();
'''
 p=subprocess.run(['node','-e',script,str(R/'packages/javascript/experiment.cjs'),str(d),str(tmp_path/'node')],capture_output=True,timeout=20);assert p.returncode==0,p.stderr
 load_prepared_experiment(tmp_path/'node')

def test_core_profiles_remain_interoperable(tmp_path):
 from opensmell.experimental.core_planning import project_core_selection
 g,rid=project_core_selection((R/'examples/core_perceptual_only.osmell').read_bytes(),0)
 d=tmp_path/'inputs';d.mkdir();(d/'source.osmell').write_text(json.dumps(g))
 p=json.loads((R/'examples/offline_core_perceptual_profile.json').read_bytes());p['opaque']={'integer':2**80+1,'float':1e-7}
 (d/'profiles.json').write_text(json.dumps({'format':'org.opensmell.experimental.trial-profiles','version':'0.1','profiles':{'core':p}}))
 (d/'trials.csv').write_text(f'trial_id,resource_id,duration\ncore,{rid},0.1\n')
 load_prepared_experiment(compile(tmp_path,d))
