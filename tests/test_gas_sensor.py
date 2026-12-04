"""Installed sensor boundary: exact selected source, explicit limits, no transport."""
import base64
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import pytest
from opensmell.cli import inspect_bytes,main
from opensmell.experimental.gas_sensor import (
    import_gas_sensor_batch,extract_gas_sensor_record,IMPORT_KEY,SCHEME_ID,
)

ROOT=Path(__file__).resolve().parents[1]
RAW=(ROOT/'examples/synthetic_gas_sensor.dat').read_bytes()
SOURCE=(ROOT/'examples/synthetic_gas_sensor_source.json').read_bytes()


def imported(raw=RAW,rows=(2,1),batch=1,source=SOURCE):
    return import_gas_sensor_batch(raw,rows=rows,batch=batch,source_raw=source)


def test_exact_selection_order_negative_zero_tokens_and_no_process(monkeypatch):
    def forbidden(*a,**k):pytest.fail('Passive sensor import started a process')
    monkeypatch.setattr(subprocess,'Popen',forbidden)
    raw=imported();document=json.loads(raw);context=document[IMPORT_KEY]
    assert [r['row'] for r in context['records']]==[2,1]
    assert context['input']=={'sha256':hashlib.sha256(RAW).hexdigest(),'byte_count':len(RAW),'line_count':2}
    assert base64.b64decode(context['source_snapshot']['data'])==SOURCE
    lines=RAW.splitlines(keepends=True)
    assert extract_gas_sensor_record(raw,row=1)==lines[0]
    assert extract_gas_sensor_record(raw,row=2)==lines[1]
    observations=[r for r in document['resources'] if r['type']=='observation']
    assert len(observations)==2
    for observation in observations:
        result=observation['results'][0]
        assert result['scheme']=={'id':SCHEME_ID,'version':'0.1'}
        assert len(result['data']['sensors'])==16
        assert sum(len(s['features']) for s in result['data']['sensors'])==128
        assert observation['context']['source']['org.caller.future']['token']==900719925474099312345
    values=[v for o in observations for s in o['results'][0]['data']['sensors'] for v in s['features'].values()]
    assert min(values)<0<max(values) and 0 in values
    summary=inspect_bytes(raw)
    assert summary['resource_count']==5 and summary['unresolved_references']
    assert imported()==raw


@pytest.mark.parametrize('rows',[[],[0],[True],[1,1],[3],list(range(1,18))])
def test_invalid_explicit_rows(rows):
    with pytest.raises((ValueError,TypeError)):imported(rows=rows)


@pytest.mark.parametrize('batch',[0,11,True,1.0,None])
def test_invalid_explicit_batch(batch):
    with pytest.raises((ValueError,TypeError)):imported(batch=batch)


@pytest.mark.parametrize('old,new',[(b'1;10.000000',b'7;10'),(b'1;10.000000',b'1;-1'),
    (b'1;10.000000',b'1;NaN'),(b'1:-0.000000',b'1:Infinity'),(b'1:-0.000000',b'1:1e-9999'),
    (b'1:-0.000000',b'1:9007199254740993'),(b'1:-0.000000',b'2:-0.000000'),
    (b'128:0.5',b'129:0.5')])
def test_invalid_selected_tokens(old,new):
    assert old in RAW
    with pytest.raises(ValueError):imported(raw=RAW.replace(old,new),rows=[1])


def test_missing_or_extra_feature_and_ascii():
    line=RAW.splitlines(keepends=True)[0]
    for bad in [b' '.join(line.split()[:-1])+b'\n',line.rstrip()+b' 129:1\n',line.replace(b'1;10',b'\xff;10')]:
        with pytest.raises(ValueError):imported(raw=bad,rows=[1])


def test_unselected_input_is_fingerprinted_not_claimed_recoverable():
    first=RAW.splitlines(keepends=True)[0]
    original=first+b'not interpreted future unselected source\n'
    graph=imported(raw=original,rows=[1]);context=json.loads(graph)[IMPORT_KEY]
    assert context['input']['sha256']==hashlib.sha256(original).hexdigest()
    assert len(context['records'])==1
    assert extract_gas_sensor_record(graph,row=1)==first
    with pytest.raises(ValueError,match='not retained'):extract_gas_sensor_record(graph,row=2)
    with pytest.raises(ValueError):imported(raw=original,rows=[1,2])


@pytest.mark.parametrize('bad',[b'',b'{}',b'{"kind":true}',b'{' , b' '*65537])
def test_invalid_source_declaration(bad):
    with pytest.raises((ValueError,TypeError)):imported(source=bad)


def test_raw_and_line_bounds():
    for raw in [b'',b'x'*(8*1048576+1),b'x'*16385+b'\n']:
        with pytest.raises(ValueError):imported(raw=raw,rows=[1])


@pytest.mark.parametrize('change',['value','target','raw-hash','source','batch','record-type','row','offset','parent','operation','scheme'])
def test_recovery_recomputes_complete_projection(change):
    d=json.loads(imported());context=d[IMPORT_KEY]
    if change=='value':d['resources'][2]['results'][0]['data']['sensors'][0]['features']['delta_r']=.9
    elif change=='target':d['resources'][2]['target']['resource_id']='urn:wrong'
    elif change=='raw-hash':context['records'][0]['sha256']='0'*64
    elif change=='source':context['source_snapshot']['data']=base64.b64encode(SOURCE+b' ').decode()
    elif change=='batch':context['batch']=2
    elif change=='record-type':context['records'][0]=False
    elif change=='row':context['records'][1]['row']=context['records'][0]['row']
    elif change=='offset':context['records'][0]['byte_offset']=0
    elif change=='parent':context['input']['byte_count']=1
    elif change=='operation':context['operation']='future'
    else:d['resources'][2]['results'][0]['scheme']['version']='9'
    with pytest.raises((ValueError,TypeError)):extract_gas_sensor_record(json.dumps(d).encode(),row=1)


def test_cli_normal_entry_exact_extract_and_no_overwrite(tmp_path,capsys):
    data=tmp_path/'batch.dat';data.write_bytes(RAW)
    source=tmp_path/'source.json';source.write_bytes(SOURCE)
    graph=tmp_path/'sensors.osmell';line=tmp_path/'row.dat'
    args=['import-gas-sensor',str(data),'--source',str(source),'--batch','1','--rows','2','1','--output',str(graph)]
    assert main(args)==0
    data.unlink();source.unlink()
    assert main(['extract-gas-sensor-record',str(graph),'--row','2','--output',str(line)])==0
    assert line.read_bytes()==RAW.splitlines(keepends=True)[1]
    assert main(['extract-gas-sensor-record',str(graph),'--row','2','--output',str(line)])==2
    assert line.read_bytes()==RAW.splitlines(keepends=True)[1]
    d=json.loads(graph.read_bytes());d['resources'][2]['results'][0]['data']['sensors'][0]['features']['delta_r']=42
    graph.write_text(json.dumps(d))
    assert main(['extract-gas-sensor-record',str(graph),'--row','2','--output',str(tmp_path/'stale.dat')])==1
    assert not (tmp_path/'stale.dat').exists()
