import hashlib,json,socket,subprocess
from pathlib import Path
import pytest
from opensmell.cli import main
from opensmell.experimental.mpegv import import_mpegv_scent
from opensmell.experimental.scent_plan import prepare_scent_plan,inspect_scent_plan,extract_scent_plan_source
ROOT=Path(__file__).resolve().parents[1]
SOURCE=import_mpegv_scent((ROOT/'examples/mpegv/authored.xml').read_bytes(),(ROOT/'examples/mpegv/source.json').read_bytes(),effect_ids=['authored_a','authored_b'])
POLICY=json.loads((ROOT/'examples/mpegv/plan-policy.json').read_bytes())
def policy(**changes):return json.dumps(dict(POLICY,**changes)).encode()
def test_passive_exact(monkeypatch):
 def no(*a,**k):raise AssertionError('No transport')
 monkeypatch.setattr(socket,'socket',no);monkeypatch.setattr(subprocess,'Popen',no)
 p=policy(unknown={'large':2**70});raw=prepare_scent_plan(SOURCE,p)
 assert extract_scent_plan_source(raw)==SOURCE and extract_scent_plan_source(raw,'policy')==p
 v=inspect_scent_plan(raw);assert v['execution']=='not_attempted'
 assert v['plan']['commands']==[{'channel':0,'intensity':.25}]
 assert v['plan']['duration']==.1
@pytest.mark.parametrize('change',[{'source_sha256':'0'*64},{'effect_id':'missing'},{'effect_id':'authored_b','scent_uri':'urn:example:authored-scent-b'},{'scent_uri':'urn:other'},{'value_policy':'normalize'},{'duration':31},{'duration':True},{'commands':[]},{'commands':[{'channel':9,'intensity':.1}]},{'commands':[{'channel':0,'intensity':2}]},{'commands':[{'channel':0,'intensity':.1}]*2},{'version':'9'},{'capabilities':{}},{'commands':[{'channel':0,'intensity':.1,'unknown':1}]}])
def test_refusal(change):
 with pytest.raises((ValueError,TypeError)):prepare_scent_plan(SOURCE,policy(**change))
@pytest.mark.parametrize('field',['plan','selection','source','policy','interpretation','format'])
def test_stale(field):
 d=json.loads(prepare_scent_plan(SOURCE,policy()));d[field]={}
 with pytest.raises((ValueError,TypeError)):inspect_scent_plan(json.dumps(d).encode())
def test_cli_move_collision(tmp_path):
 a=tmp_path/'source';b=tmp_path/'policy';o=tmp_path/'out';a.write_bytes(SOURCE);b.write_bytes(policy())
 cmd=['prepare-scent-plan',str(a),'--policy',str(b),'--output',str(o)]
 assert main(cmd)==0;original=o.read_bytes();assert main(cmd)==2;assert o.read_bytes()==original
 a.unlink();b.unlink();o.rename(tmp_path/'moved');o=tmp_path/'moved'
 assert main(['inspect-scent-plan',str(o)])==0
 assert main(['extract-scent-plan-source',str(o),'--source','policy','--output',str(b)])==0
 assert b.read_bytes()==policy()
