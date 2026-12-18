"""Passive build/SDK-plan handoff; fake frontend is orchestration, not a compile."""
import importlib.util
import json
from pathlib import Path
import shutil
import socket
import subprocess
import pytest
from test_board_kit import entry
from test_frame_export import raw_plan

ROOT=Path(__file__).resolve().parents[1]

@pytest.fixture
def trial(entry,raw_plan,monkeypatch):
    board,root=entry
    def fake(command,**kwargs):
        if command[1]=='--version':return subprocess.CompletedProcess(command,0,stdout='PlatformIO Core, version 6.1.18')
        kwargs['stdout'].write('Explicit fake frontend; not compiler evidence\n')
        dest=root/'build/project/.pio/build/esp32-dry-load';dest.mkdir(parents=True)
        for name in board.BINARIES:(dest/name).write_bytes(('fake '+name).encode())
        return subprocess.CompletedProcess(command,0)
    monkeypatch.setattr(board.subprocess,'run',fake)
    board.build(root,Path('/fake/pio'),root/'build')
    b=root/'build/build.json';value=json.loads(b.read_bytes());value['future']={'odd':2**75+1}
    b.write_bytes((json.dumps(value,indent=3)+'\r\n').encode())
    plan=json.loads(raw_plan);plan['future']={'odd':2**70+1};(root/'plan.json').write_bytes((json.dumps(plan,indent=3)+'\r\n').encode())
    spec=importlib.util.spec_from_file_location('board_trial',ROOT/'examples/developer_kit/prepare_board_trial.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    def no(*a,**k):raise AssertionError('Passive packet opened process/socket')
    monkeypatch.setattr(subprocess,'Popen',no);monkeypatch.setattr(subprocess,'run',no);monkeypatch.setattr(socket,'socket',no)
    return module,root


def test_exact_moved_packet_without_build_or_kit_sources(trial):
    m,r=trial
    original=(r/'plan.json').read_bytes();build=(r/'build/build.json').read_bytes()
    result=m.prepare(r,r/'build',r/'plan.json',r/'packet')
    assert result['status']=='verified' and not result['physical_validation']
    assert result['transport']=='not_opened'
    assert [(c['gpio'],c['requested_duty']) for c in result['expected']['channels']]==[(23,.25),(22,.6),(21,0)]
    assert (r/'packet/plan.json').read_bytes()==original and (r/'packet/build.json').read_bytes()==build
    assert 'NOT RUN' in (r/'packet/manual-results.md').read_text()
    shutil.rmtree(r/'build');shutil.rmtree(r/'native');(r/'plan.json').unlink();(r/'packet').rename(r/'moved')
    assert m.inspect(r/'moved')==result
    (r/'moved/manual-results.md').write_text('Caller recorded actual notes here')
    assert m.inspect(r/'moved')['manual_results'].startswith('not_interpreted')


@pytest.mark.parametrize('which',['firmware','log','source','inventory','incomplete','wrong-target','version','stale-plan','duration'])
def test_bad_build_or_plan_refuses_before_output(trial,which):
    m,r=trial
    paths={'firmware':'build/artifacts/firmware.bin','log':'build/compile.log',
           'source':'build/project/platformio.ini','inventory':'native/inventory.json'}
    if which in paths:
        p=r/paths[which];p.write_bytes(p.read_bytes()+b'\nchanged')
    elif which in ('incomplete','wrong-target','version'):
        p=r/'build/build.json';b=json.loads(p.read_bytes());b[{'incomplete':'status','wrong-target':'environment','version':'version'}[which]]='other';p.write_text(json.dumps(b))
    else:
        p=r/'plan.json';b=json.loads(p.read_bytes())
        if which=='stale-plan':b['plan']['commands'][0]['intensity']=.8
        else:b['request']['duration']=b['plan']['duration']=6
        p.write_text(json.dumps(b))
    with pytest.raises((ValueError,TypeError)):m.prepare(r,r/'build',r/'plan.json',r/'no')
    assert not (r/'no').exists()


@pytest.mark.parametrize('which',['artifact','expected','plan','path','inventory','symlink'])
def test_packet_tamper_and_unknown_paths_refused(trial,which):
    m,r=trial;m.prepare(r,r/'build',r/'plan.json',r/'packet');p=r/'packet';record=json.loads((p/'packet.json').read_bytes())
    if which=='artifact':(p/'artifacts/firmware.bin').write_bytes(b'changed')
    if which=='expected':record['expected']['channels'][0]['gpio']=99
    if which=='path':record['files']['../../outside']=record['files'].pop('plan.json')
    if which=='inventory':del record['files']['plan.json']
    if which=='plan':
        v=json.loads((p/'plan.json').read_bytes());v['plan']['commands'][0]['intensity']=.8
        raw=json.dumps(v).encode();(p/'plan.json').write_bytes(raw);record['files']['plan.json']=m.digest(raw)
    if which=='symlink':
        (p/'artifacts/firmware.bin').unlink();(p/'artifacts/firmware.bin').symlink_to(r/'build/artifacts/firmware.bin')
    (p/'packet.json').write_text(json.dumps(record))
    with pytest.raises(ValueError):m.inspect(p)


def test_collision_and_bounds(trial):
    m,r=trial;m.prepare(r,r/'build',r/'plan.json',r/'packet');before=(r/'packet/packet.json').read_bytes()
    with pytest.raises(FileExistsError):m.prepare(r,r/'build',r/'plan.json',r/'packet')
    assert (r/'packet/packet.json').read_bytes()==before
    (r/'link').symlink_to(r/'packet',target_is_directory=True)
    with pytest.raises(FileExistsError):m.prepare(r,r/'build',r/'plan.json',r/'link')
    with pytest.raises(ValueError):m.read(r/'plan.json',1)
