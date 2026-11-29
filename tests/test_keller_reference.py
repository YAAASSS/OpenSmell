import hashlib
import importlib.util
import io
import json
import socket
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

import pytest
from opensmell.experimental import keller_reference as reference


def workbook(*, formula=False, incomplete=False, ambiguous=False):
    # Structural unit fixture only. The public API never accepts a caller hash.
    ns = reference.NS['s']; tag = lambda name:'{'+ns+'}'+name
    strings = ET.Element(tag('sst'))
    for index in range(len(reference.COLUMNS)):
        item=ET.SubElement(strings,tag('si'));ET.SubElement(item,tag('t')).text=' header '+str(0 if ambiguous else index)+' '
    sheet=ET.Element(tag('worksheet'));data=ET.SubElement(sheet,tag('sheetData'))
    for number in ([3,4,2504] if incomplete else [3,4,2504,2505]):
        row=ET.SubElement(data,tag('row'),r=str(number))
        for index,column in enumerate(reference.COLUMNS):
            if number != 3 and index > 1:continue
            cell=ET.SubElement(row,tag('c'),r=column+str(number))
            if number==3:cell.set('t','s')
            if formula and number==2504 and index==0:ET.SubElement(cell,tag('f')).text='1+1'
            ET.SubElement(cell,tag('v')).text=str(index if number==3 else number+index)
    result=io.BytesIO()
    with ZipFile(result,'w') as archive:
        archive.writestr('xl/sharedStrings.xml',ET.tostring(strings))
        archive.writestr('xl/worksheets/sheet1.xml',ET.tostring(sheet))
    return result.getvalue()


def pin_fixture(monkeypatch,raw):
    monkeypatch.setattr(reference,'XLSX_SHA256',hashlib.sha256(raw).hexdigest())


def test_selected_fixture_preserves_old_preparation_bytes_and_passive_inventory(tmp_path,monkeypatch):
    raw=workbook();pin_fixture(monkeypatch,raw)
    spec=importlib.util.spec_from_file_location('legacy',Path(__file__).resolve().parents[1]/'examples/perceptual_import/prepare_reference.py')
    legacy=importlib.util.module_from_spec(spec);spec.loader.exec_module(legacy)
    monkeypatch.setattr(legacy,'XLSX_SHA256',hashlib.sha256(raw).hexdigest())
    prepared,source=reference.prepare_keller_reference(raw)
    assert (prepared,source)==legacy.prepare_reference(raw)
    assert prepared.splitlines()[1].startswith(b'2504,2505,')
    assert source['selected_observations'][0]['source_zero_based_index']==2500
    assert 'R' not in source['original']['selected_source_columns'] and 'omitted' in source['scale_limitation']
    def forbidden(*a,**k):raise AssertionError('Preparation must not connect or launch')
    monkeypatch.setattr(subprocess,'Popen',forbidden);monkeypatch.setattr(socket,'socket',forbidden)
    target=tmp_path/'new';report=reference.write_keller_reference(raw,target)
    assert report['execution']=='not_attempted' and not report['physical_validation']
    assert set(p.name for p in target.iterdir())=={'observations.csv','source.json','preparation.json'}
    assert (target/'observations.csv').read_bytes()==prepared
    for name,entry in report['files'].items():
        data=(target/name).read_bytes();assert entry=={'sha256':hashlib.sha256(data).hexdigest(),'byte_count':len(data)}
    assert json.loads((target/'preparation.json').read_bytes())==report
    before={p.name:p.read_bytes() for p in target.iterdir()}
    with pytest.raises(FileExistsError):reference.write_keller_reference(raw,target)
    assert {p.name:p.read_bytes() for p in target.iterdir()}==before


@pytest.mark.parametrize('damage',['hash','formula','incomplete','ambiguous','bound'])
def test_invalid_selection_refuses_before_any_output(tmp_path,monkeypatch,damage):
    raw=workbook(formula=damage=='formula',incomplete=damage=='incomplete',ambiguous=damage=='ambiguous')
    if damage!='hash':pin_fixture(monkeypatch,raw)
    if damage=='bound':monkeypatch.setattr(reference,'MAX_XLSX_BYTES',len(raw)-1)
    target=tmp_path/'must-not-exist'
    with pytest.raises(ValueError):reference.write_keller_reference(raw,target)
    assert not target.exists()


@pytest.mark.parametrize('kind',['empty','file','symlink'])
def test_existing_destinations_are_not_replaced(tmp_path,monkeypatch,kind):
    raw=workbook();pin_fixture(monkeypatch,raw);target=tmp_path/'target'
    if kind=='empty':target.mkdir()
    elif kind=='file':target.write_bytes(b'caller data')
    else:target.symlink_to(tmp_path/'missing',target_is_directory=True)
    with pytest.raises(FileExistsError):reference.write_keller_reference(raw,target)
    assert target.exists() or target.is_symlink()
    if kind=='file':assert target.read_bytes()==b'caller data'


def test_returned_source_selection_is_caller_owned(monkeypatch):
    raw=workbook();pin_fixture(monkeypatch,raw)
    csv,source=reference.prepare_keller_reference(raw)
    expected=list(reference.COLUMNS)
    source['original']['selected_source_columns'].clear()
    again,second=reference.prepare_keller_reference(raw)
    assert again==csv and second['original']['selected_source_columns']==expected


@pytest.mark.parametrize('indices',[[],[-1],[True],[0,0],list(range(101)),[1.5],'0'])
def test_invalid_caller_indices_refuse_before_output(tmp_path,monkeypatch,indices):
    raw=workbook();pin_fixture(monkeypatch,raw)
    with pytest.raises(ValueError):reference.write_keller_reference(raw,tmp_path/'no-output',observations=indices)
    assert not (tmp_path/'no-output').exists()


def test_explicit_caller_order_and_missing_selection(tmp_path,monkeypatch):
    raw=workbook();pin_fixture(monkeypatch,raw)
    chosen=[0,2500];csv,source=reference.prepare_keller_reference(raw,observations=chosen)
    assert csv.splitlines()[1].startswith(b'4,5,') and csv.splitlines()[2].startswith(b'2504,2505,')
    assert [r['source_zero_based_index'] for r in source['selected_observations']]==chosen
    assert 'observations 0,2500 in that order' in source['preparation']
    with pytest.raises(ValueError,match='incomplete'):
        reference.write_keller_reference(raw,tmp_path/'no-output',observations=[1])
    assert not (tmp_path/'no-output').exists()
