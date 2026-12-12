import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest
from opensmell.cli import main
from opensmell.experimental.starter import init_mixture_workspace, prepare_mixture_workspace
from opensmell.experimental.mixture import inspect_mass_parts
from opensmell.experimental.mixture_observation import extract_association_source, inspect_mixture_association

ROOT=Path(__file__).resolve().parents[1]


def test_passive_creation_preparation_and_moved_edit(tmp_path, monkeypatch):
    def forbidden(*a, **k): raise AssertionError('No process or hardware in installed workspace APIs')
    monkeypatch.setattr(subprocess,'Popen',forbidden)
    import socket
    monkeypatch.setattr(socket,'socket',forbidden)
    src=tmp_path/'inputs'; report=init_mixture_workspace(src)
    assert report['execution']=='not_attempted' and not report['physical_validation']
    assert set(report['files'])=={'README.md','component-a.osmell','component-b.osmell','observations.osmell','choices.json'}
    for name,meta in report['files'].items():
        raw=(src/name).read_bytes();assert meta=={'sha256':hashlib.sha256(raw).hexdigest(),'byte_count':len(raw)}
    out=tmp_path/'prepared';prepare_mixture_workspace(src,out)
    before=(out/'association.osmell').read_bytes()
    assert extract_association_source(before,'graph')==(src/'observations.osmell').read_bytes()
    shutil.rmtree(src);out.rename(tmp_path/'moved');out=tmp_path/'moved'
    same=tmp_path/'same';prepare_mixture_workspace(out,same)
    assert (same/'association.osmell').read_bytes()==before
    c=json.loads((out/'choices.json').read_bytes());c['parts']=['2','1'];(out/'choices.json').write_text(json.dumps(c))
    changed=tmp_path/'changed';prepare_mixture_workspace(out,changed)
    assert [r['parts'] for r in inspect_mass_parts((changed/'mixture.osmell').read_bytes())['components']]==['2','1']
    assert (changed/'association.osmell').read_bytes()!=before
    assert (out/'association.osmell').read_bytes()==before
    inspect_mixture_association(before)


@pytest.mark.parametrize('bad',['parts','count','observation','version','unknown','duplicate-json','component-id','invalid-graph','large-choices'])
def test_invalid_inputs_no_output(tmp_path,bad):
    src=tmp_path/'src';init_mixture_workspace(src);c=json.loads((src/'choices.json').read_bytes())
    if bad=='parts': c['parts']=['1','0']
    if bad=='count': c['parts']=['1']
    if bad=='observation': c['observation_id']='absent'
    if bad=='version': c['version']='99'
    if bad=='unknown': c['executable']='no'
    (src/'choices.json').write_text(json.dumps(c))
    if bad=='duplicate-json': (src/'choices.json').write_text('{"version":"0.1","version":"99"}')
    if bad=='component-id': (src/'component-b.osmell').write_bytes((src/'component-a.osmell').read_bytes())
    if bad=='invalid-graph': (src/'observations.osmell').write_text('{}')
    if bad=='large-choices': (src/'choices.json').write_bytes(b' '*16385)
    dest=tmp_path/'absent'
    with pytest.raises((ValueError,TypeError)): prepare_mixture_workspace(src,dest)
    assert not dest.exists()


@pytest.mark.parametrize('kind',['directory','file','symlink'])
def test_collision_preserves_data(tmp_path,kind):
    src=tmp_path/'src';init_mixture_workspace(src);target=tmp_path/'target';target.mkdir();(target/'keep').write_bytes(b'caller')
    out=tmp_path/'out'
    if kind=='directory': out.mkdir();(out/'keep').write_bytes(b'caller')
    if kind=='file': out.write_bytes(b'caller')
    if kind=='symlink': out.symlink_to(target,target_is_directory=True)
    for action in (lambda:init_mixture_workspace(out),lambda:prepare_mixture_workspace(src,out)):
        with pytest.raises(FileExistsError):action()
    assert (target/'keep').read_bytes()==b'caller'


def test_normal_cli(tmp_path):
    src=tmp_path/'src';out=tmp_path/'out'
    assert main(['init-mixture-workspace',str(src)])==0
    assert main(['prepare-mixture-workspace',str(src),'--output-directory',str(out)])==0
    assert main(['inspect-mixture-association',str(out/'association.osmell')])==0
    assert main(['prepare-mixture-workspace',str(src),'--output-directory',str(out)])==2


def test_replacement_sources_keep_caller_provenance(tmp_path):
    src=tmp_path/'inputs';init_mixture_workspace(src)
    doc=json.loads((src/'observations.osmell').read_bytes())
    doc['example']='Caller supplied declaration, not the packaged fixture'
    doc['source']={'license':'caller declaration','unknown_integer':9007199254740993123}
    raw=(json.dumps(doc,indent=1)+'\n').encode();(src/'observations.osmell').write_bytes(raw)
    dest=tmp_path/'out';r=prepare_mixture_workspace(src,dest)
    assert 'synthetic' not in r['data_basis']
    assert (dest/'observations.osmell').read_bytes()==raw
    assert extract_association_source((dest/'association.osmell').read_bytes(),'graph')==raw
