import base64
import json
from pathlib import Path
import shutil
import socket
import subprocess

import pytest
from opensmell.cli import main
from opensmell.experimental.mpegv import import_mpegv_scent, inspect_mpegv_scent, extract_mpegv_source, KEY

ROOT=Path(__file__).resolve().parents[1]
XML=(ROOT/'examples/mpegv/authored.xml').read_bytes()
SOURCE=(ROOT/'examples/mpegv/source.json').read_bytes()


def imported(xml=XML,ids=('authored_b','authored_a')):
    return import_mpegv_scent(xml,SOURCE,effect_ids=list(ids))


def test_exact_sources_order_tokens_no_io(monkeypatch):
    def forbidden(*a,**k):raise AssertionError('No socket, child, schema or hardware resolution')
    monkeypatch.setattr(subprocess,'Popen',forbidden);monkeypatch.setattr(socket,'socket',forbidden)
    raw=imported();view=inspect_mpegv_scent(raw)
    assert [r['source_effect_id'] for r in view['effects']]==['authored_b','authored_a']
    assert view['effects'][0]['attributes']['intensity-value']=='-0.0'
    assert view['effects'][1]['attributes']['intensity-value']=='0.50'
    assert view['xsd_conformance']=='not_checked' and not view['physical_validation']
    assert extract_mpegv_source(raw)==XML
    assert extract_mpegv_source(raw,'declaration')==SOURCE


@pytest.mark.parametrize('bad',['doctype','entity','malformed','utf16','encoding','deep','oversize','timing-root','timing-effect','units','alias','nan','range','outside','child','type','namespace','duplicate-id'])
def test_unsupported_and_invalid_refuse(bad):
    raw=XML
    if bad=='doctype':raw=b'<!DOCTYPE SEM SYSTEM "file:///not-read">'+XML.split(b'?>',1)[1]
    if bad=='entity':raw=b'<!DOCTYPE SEM [<!ENTITY x "expand">]>'+XML.split(b'?>',1)[1]
    if bad=='malformed':raw=b'<SEM'
    if bad=='utf16':raw=XML.decode().encode('utf-16')
    if bad=='encoding':raw=raw.replace(b'UTF-8',b'ISO-8859-1')
    if bad=='deep':raw=b'<a>'*33+b'</a>'*33
    if bad=='oversize':raw=b' '*(256*1024+1)
    if bad=='timing-root':raw=raw.replace(b'<SEM ',b'<SEM timeScale="1000" ')
    if bad=='timing-effect':raw=raw.replace(b'id="authored_a"',b'id="authored_a" duration="5"')
    if bad=='units':raw=raw.replace(b'id="authored_a"',b'id="authored_a" unit="ml"')
    if bad=='alias':raw=raw.replace(b'urn:example:authored-scent-a',b':SCENT:rose')
    if bad=='nan':raw=raw.replace(b'0.50',b'NaN')
    if bad=='range':raw=raw.replace(b'intensity-range="0 1"',b'intensity-range="1 0"')
    if bad=='outside':raw=raw.replace(b'0.50',b'2.00')
    if bad=='child':raw=raw.replace(b'intensity-range="0 1"/>',b'intensity-range="0 1"><Unknown/></Effect>')
    if bad=='type':raw=raw.replace(b'sev:ScentType',b'sev:WindType')
    if bad=='namespace':raw=raw.replace(b'2010:01-SEV',b'2018:01-SEV')
    if bad=='duplicate-id':raw=raw.replace(b'id="authored_b"',b'id="authored_a"')
    with pytest.raises((ValueError,TypeError)):imported(raw)


@pytest.mark.parametrize('ids',[[],['absent'],['authored_a','authored_a'],['authored_a']*17,['bad id']])
def test_explicit_selection(ids):
    with pytest.raises(ValueError):imported(ids=ids)


def test_namespace_scope_and_unselected_preservation():
    # Prefix choice never determines meaning; QName scope does.
    raw=XML.replace(b'xmlns:sev=',b'xmlns:other=').replace(b'sev:ScentType',b'other:ScentType')
    assert extract_mpegv_source(imported(raw))==raw
    raw=XML.replace(b'</SEM>',b'<Effect xmlns:sev="urn:caller:future" xsi:type="sev:Unknown" id="future" opaque="keep"/></SEM>')
    assert extract_mpegv_source(imported(raw))==raw
    with pytest.raises(ValueError):imported(raw,['future'])
    raw=XML.replace(b'xmlns:sev="urn:mpeg:mpeg-v:2010:01-SEV-NS"',b'xmlns:sev="urn:caller:future"')
    with pytest.raises(ValueError):imported(raw)


@pytest.mark.parametrize('change',['source','bytes','selection','attribute','id','context-version','removed'])
def test_whole_reconstruction(change):
    doc=json.loads(imported())
    if change=='source':doc[KEY]['xml']['sha256']='0'*64
    if change=='bytes':doc[KEY]['xml']['byte_count']=True
    if change=='selection':doc[KEY]['effect_ids']=['absent']
    if change=='attribute':doc['resources'][0]['attributes']['activate']='true'
    if change=='id':doc['resources'][0]['id']='different'
    if change=='context-version':doc[KEY]['version']='9'
    if change=='removed':doc['resources'].pop()
    with pytest.raises(ValueError):extract_mpegv_source(json.dumps(doc).encode())


def test_cli_move_collision_and_independent_node(tmp_path):
    xml=tmp_path/'source.xml';decl=tmp_path/'source.json';out=tmp_path/'graph.osmell';xml.write_bytes(XML);decl.write_bytes(SOURCE)
    args=['import-mpegv-scent',str(xml),'--source',str(decl),'--effect','authored_b','--effect','authored_a','--output',str(out)]
    assert main(args)==0;original=out.read_bytes();assert main(args)==2;assert out.read_bytes()==original
    xml.unlink();decl.unlink();out.rename(tmp_path/'moved');out=tmp_path/'moved'
    assert main(['inspect-mpegv-scent',str(out)])==0
    assert main(['extract-mpegv-source',str(out),'--output',str(xml)])==0
    assert xml.read_bytes()==XML
    if not shutil.which('node'):pytest.skip('Node required by interoperability CI')
    returned=tmp_path/'returned'
    p=subprocess.run(['node',str(ROOT/'packages/javascript/cli.cjs'),str(out),'--copy',str(returned)],capture_output=True,text=True)
    assert p.returncode==3,p.stdout+p.stderr
    assert returned.read_bytes()==original
    assert extract_mpegv_source(returned.read_bytes(),'declaration')==SOURCE


def test_unbound_xml_prefix_clean_cli_refusal(tmp_path):
    p=tmp_path/'bad.xml';p.write_bytes(XML.replace(b'</SEM>',b'<unbound:Future/></SEM>'))
    source=tmp_path/'source.json';source.write_bytes(SOURCE);out=tmp_path/'out'
    assert main(['import-mpegv-scent',str(p),'--source',str(source),'--effect','authored_a','--output',str(out)])==1
    assert not out.exists()
