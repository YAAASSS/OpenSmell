import base64,json,shutil,socket,subprocess
from html.parser import HTMLParser
import pytest
from opensmell.cli import main
from opensmell.experimental.analysis_html import render_analysis_html
from opensmell.experimental.trial_analysis import analyze_experiment
from opensmell.experimental.experiment_run import run_prepared_experiment
from test_trial_analysis import inputs,encode
from test_transport_sequence import Transport,ID

class View(HTMLParser):
 def __init__(self):super().__init__();self.tags=[];self.download=None;self.content=[]
 def handle_starttag(self,tag,attrs):
  self.tags.append(tag)
  for k,v in attrs:
   assert not k.startswith('on')
   if k=='href':
    assert v.startswith('data:application/json;base64,');self.download=base64.b64decode(v.split(',',1)[1])
 def handle_data(self,data):self.content.append(data)

def raw_analysis(inputs):
 d,r,g,b=inputs;return encode(analyze_experiment(d,encode(r),encode(g),b))

def test_exact_download_escaped_context_missing_zero_null_passive(inputs,tmp_path,monkeypatch):
 d,r,g,b=inputs;g['hostile']='</pre><script>alert(1)</script><img src=https://invalid/ onerror=alert(1)>'
 raw=raw_analysis((d,r,g,b));doc=json.loads(raw);doc['future']={'exact':2**85};raw=encode(doc)
 shutil.rmtree(d)
 def no(*a,**k):raise AssertionError('Passive view opened process/network')
 monkeypatch.setattr(subprocess,'Popen',no);monkeypatch.setattr(socket,'socket',no)
 output=render_analysis_html(raw);p=View();p.feed(output.decode());assert p.download==raw
 assert 'script' not in p.tags and 'img' not in p.tags and p.tags.count('table')==4
 text=' '.join(p.content);assert 'missing' in text and 'null' in text and 'completed' in text
 assert '&lt;script&gt;' in output.decode() and 'not authentication' in text
 src=tmp_path/'analysis.json';src.write_bytes(raw);out=tmp_path/'view.html'
 assert main(['render-analysis',str(src),'--output',str(out)])==0
 before=out.read_bytes();assert main(['render-analysis',str(src),'--output',str(out)])==2;assert out.read_bytes()==before

@pytest.mark.parametrize('bad',['tables','snapshot','missing-plan','format'])
def test_tamper_no_output(inputs,tmp_path,bad):
 doc=json.loads(raw_analysis(inputs))
 if bad=='tables':doc['tables']['measurements'][0]['value']=99
 if bad=='snapshot':doc['inputs']['observations']['sha256']='0'*64
 if bad=='missing-plan':
  r=json.loads(base64.b64decode(doc['inputs']['execution_report']['data']));r['sequence']['steps'][0]['context'].pop('input')
  from opensmell.experimental.frame_export import _snapshot
  doc['inputs']['execution_report']=_snapshot(encode(r))
 if bad=='format':doc['format']='future'
 src=tmp_path/'bad.json';src.write_bytes(encode(doc));out=tmp_path/'absent'
 assert main(['render-analysis',str(src),'--output',str(out)])==1 and not out.exists()

@pytest.mark.parametrize('mode,state',[('lost','unknown'),('refused','rejected')])
def test_partial_states_not_promoted(inputs,mode,state):
 d,_,g,b=inputs;r=run_prepared_experiment(d,lambda:Transport(mode),expected_device_id=ID)
 p=View();p.feed(render_analysis_html(raw_analysis((d,r,g,b))).decode())
 assert state in ' '.join(p.content) and 'partial' in ' '.join(p.content)
 assert len(json.loads(p.download)['tables']['measurements'])==6

def test_bounds():
 with pytest.raises(ValueError):render_analysis_html(b' '*(8*1048576+1))
