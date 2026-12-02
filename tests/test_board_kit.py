"""Board entry source consistency, failure checkpoints and non-overwrite guards.

The fake frontend here checks orchestration only. The existing firmware CI also
compiles the actual extracted ESP32 project with the declared real frontend.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import pytest

ROOT=Path(__file__).resolve().parents[1]


@pytest.fixture
def entry(tmp_path,monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT/'examples/developer_kit'))
    spec=importlib.util.spec_from_file_location('board_entry',ROOT/'examples/developer_kit/board_bench.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    files={}
    for name in module.SOURCES:
        raw=(ROOT/'hardware/esp32'/name).read_bytes()
        relative='native/hardware/esp32/'+name
        target=tmp_path/relative;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
        files[relative]=module.digest(raw)
    (tmp_path/'native/inventory.json').write_text(json.dumps({'format':'org.opensmell.experimental.native-kit','version':'0.1','dependency':{'commit':'f9fe8557f13d8949eafd49ebd93a2929c4e5065f'},'files':files}))
    return module,tmp_path


def test_actual_artifact_bytes_and_collision_before_frontend(entry,monkeypatch):
    module,root=entry;calls=[]
    def run(command,**kwargs):
        calls.append(command)
        if command[1]=='--version':return subprocess.CompletedProcess(command,0,stdout='PlatformIO Core, version 6.1.18\n')
        assert command[1:]==['run','--project-dir',str(root/'out/project'),'--environment','esp32-dry-load']
        kwargs['stdout'].write('test frontend, not real compilation\n')
        destination=root/'out/project/.pio/build/esp32-dry-load';destination.mkdir(parents=True)
        for name in module.BINARIES:(destination/name).write_bytes(('distinct test bytes '+name).encode())
        return subprocess.CompletedProcess(command,0)
    monkeypatch.setattr(module.subprocess,'run',run)
    record=module.build(root,Path('/trusted/pio'),root/'out')
    assert record['status']=='compiled' and record['physical_validation'] is False
    assert len(record['artifacts'])==4
    for name,value in record['artifacts'].items():
        raw=(root/'out'/name).read_bytes();assert value=={'sha256':hashlib.sha256(raw).hexdigest(),'byte_length':len(raw)}
    before=(root/'out/build.json').read_bytes()
    with pytest.raises(FileExistsError):module.build(root,Path('/trusted/pio'),root/'out')
    assert len(calls)==2 and (root/'out/build.json').read_bytes()==before


def test_changed_project_refuses_before_output_or_frontend(entry,monkeypatch):
    module,root=entry
    (root/'native/hardware/esp32/platformio.ini').write_bytes(b'changed source')
    def forbidden(*args,**kwargs):raise AssertionError('frontend started')
    monkeypatch.setattr(module.subprocess,'run',forbidden)
    with pytest.raises(ValueError):module.build(root,Path('/trusted/pio'),root/'out')
    assert not (root/'out').exists()


@pytest.mark.parametrize('mode',['wrong-version','compiler-failure','missing-artifact'])
def test_failure_retains_incomplete_record(entry,monkeypatch,mode):
    module,root=entry
    def run(command,**kwargs):
        if command[1]=='--version':return subprocess.CompletedProcess(command,0,stdout='other version' if mode=='wrong-version' else 'PlatformIO Core, version 6.1.18')
        if mode=='compiler-failure':
            kwargs['stdout'].write('deliberate test compile failure\n')
            raise subprocess.CalledProcessError(1,command)
        return subprocess.CompletedProcess(command,0)
    monkeypatch.setattr(module.subprocess,'run',run)
    with pytest.raises((ValueError,subprocess.CalledProcessError)):
        module.build(root,Path('/trusted/pio'),root/'out')
    record=json.loads((root/'out/build.json').read_bytes())
    assert record['status']=='incomplete' and record['detail']
    assert record['artifacts']=={} and record['source_files']
