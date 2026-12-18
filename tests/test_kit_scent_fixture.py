"""The Node-only first trial ships data, not a pre-executed receipt."""
import json,shutil,socket,subprocess
from pathlib import Path
import pytest
from tools.prepare_authored_scent_dossier import prepare
from opensmell.experimental.experiment_run import load_prepared_experiment
R=Path(__file__).resolve().parents[1]

def test_passive_authored_fixture_and_collision(tmp_path,monkeypatch):
 def no(*a,**k):raise AssertionError('Fixture compilation opened process/socket')
 monkeypatch.setattr(subprocess,'Popen',no);monkeypatch.setattr(socket,'socket',no)
 out=tmp_path/'dossier';r=prepare(R,out)
 assert r['execution']=='not_attempted' and not r['physical_validation']
 assert len(list(out.iterdir()))==7 and not list(out.glob('*receipt*'))
 plans,context=load_prepared_experiment(out)
 assert [json.loads((out/f'plan-{i:03d}.json').read_bytes())['plan']['commands'] for i in range(1,4)]==[[{'channel':0,'intensity':.25}],[{'channel':0,'intensity':.75}],[{'channel':0,'intensity':.25}]]
 before=(out/'experiment.json').read_bytes()
 with pytest.raises(FileExistsError):prepare(R,out)
 assert (out/'experiment.json').read_bytes()==before

def test_changed_authored_source_does_not_silently_rebind_policy(tmp_path):
 root=tmp_path/'checkout';target=root/'examples/mpegv';target.parent.mkdir(parents=True)
 shutil.copytree(R/'examples/mpegv',target)
 p=target/'authored.xml';p.write_bytes(p.read_bytes()+b'\n')
 with pytest.raises(ValueError):prepare(root,tmp_path/'must-not-exist')
 assert not (tmp_path/'must-not-exist').exists()
