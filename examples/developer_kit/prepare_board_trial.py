"""Passive, movable dry-load board-build/SDK-plan handoff; never execute or flash."""
import argparse
import json
from pathlib import Path
import shutil
import tempfile

from opensmell._json import decode_bytes
from opensmell.experimental.frame_export import encode_plan_frame
from board_bench import BINARIES, SOURCES, PROJECT, digest
from native_bench import validate

ROOT = Path(__file__).resolve().parent
ID = 'opensmell-esp32-dry-load-001'
CAPABILITIES = {'protocol_version':'0.1','type':'capabilities','device_id':ID,
                'channels':[{'channel':i,'min_intensity':0.0,'max_intensity':1.0} for i in range(3)],
                'min_duration':0.1,'max_duration':5.0}
FILES = ('build.json','compile.log','plan.json','capabilities.json','native-inventory.json',
         *('artifacts/'+n for n in BINARIES), *('source/'+n for n in SOURCES))


def read(path, bound):
    path=Path(path)
    if path.is_symlink() or not path.is_file():raise ValueError('Regular file required: '+str(path))
    with path.open('rb') as f:raw=f.read(bound+1)
    if not raw or len(raw)>bound:raise ValueError('Empty or oversized input: '+str(path))
    return raw


def checked(files):
    """Check only fixed names. No path or executable is selected from metadata."""
    if set(files)!=set(FILES):raise ValueError('Fixed handoff inventory required')
    build=decode_bytes(files['build.json'])
    if (build.get('format')!='org.opensmell.experimental.board-build' or build.get('version')!='0.1'
        or build.get('status')!='compiled' or build.get('physical_validation') is not False
        or build.get('environment')!='esp32-dry-load' or build.get('board')!='esp32dev'
        or build.get('platformio_version')!='PlatformIO Core, version 6.1.18'):
        raise ValueError('Completed declared esp32-dry-load build required')
    if (set(build.get('source_files',{}))!=set(SOURCES)
        or set(build.get('artifacts',{}))!={'artifacts/'+n for n in BINARIES}):
        raise ValueError('Exact build source/artifact inventory required')
    for key,group in [('source/',build['source_files']),('',build['artifacts'])]:
        for name,value in group.items():
            if digest(files[key+name])!=value:raise ValueError('Build bytes differ: '+name)
    if digest(files['compile.log'])!=build.get('compile_log'):raise ValueError('Compile log differs')
    if digest(files['native-inventory.json'])!=build.get('native_inventory'):raise ValueError('Native inventory differs')
    inv=decode_bytes(files['native-inventory.json'])
    if (inv.get('format')!='org.opensmell.experimental.native-kit' or inv.get('version')!='0.1'
        or inv.get('dependency',{}).get('commit')!='f9fe8557f13d8949eafd49ebd93a2929c4e5065f'):
        raise ValueError('Unsupported native inventory')
    for name in SOURCES:
        if inv.get('files',{}).get((PROJECT/name).as_posix())!=digest(files['source/'+name]):
            raise ValueError('Build is not from retained native source: '+name)
    if decode_bytes(files['capabilities.json'])!=CAPABILITIES:raise ValueError('Wrong declared target')
    frame=encode_plan_frame(files['plan.json'],files['capabilities.json'])
    plan=frame['context']['plan']
    # Expected electrical duty only. Firmware rounding/clock/current are NOT
    # measured here; no inferred PWM register, flow or odor calibration.
    duties={c['channel']:c['intensity'] for c in plan['commands']}
    return {'device_id':ID,'duration_seconds':plan['duration'],
            'channels':[{'channel':i,'gpio':[23,22,21][i],
                         'commanded':i in duties,'requested_duty':duties.get(i,0)} for i in range(3)],
            'basis':'Declared fixed dry-load target and revalidated SDK plan; not live capabilities',
            'enable_gpio':32,'max_frame_bytes':1024}


def inspect(directory):
    root=Path(directory)
    if root.is_symlink() or not root.is_dir():raise ValueError('Regular packet directory required')
    record=decode_bytes(read(root/'packet.json',1048576))
    if (record.get('format')!='org.opensmell.experimental.board-trial-packet' or record.get('version')!='0.1'
        or record.get('experimental') is not True or record.get('physical_validation') is not False
        or record.get('transport')!='not_opened' or set(record.get('files',{}))!=set(FILES)):
        raise ValueError('Unsupported passive board trial packet')
    files={name:read(root/name,16*1048576) for name in FILES}
    if any((root/name).is_symlink() for name in ('artifacts','source','source/opensmell_device_protocol_0_1')):
        raise ValueError('Symlink directory in packet')
    if {n:digest(b) for n,b in files.items()}!=record['files']:raise ValueError('Packet bytes differ')
    expected=checked(files)
    if json.dumps(record.get('expected'),sort_keys=True)!=json.dumps(expected,sort_keys=True):
        raise ValueError('Stale expected trial')
    return {'status':'verified','experimental':True,'physical_validation':False,'transport':'not_opened',
            'firmware_sha256':digest(files['artifacts/firmware.bin'])['sha256'],
            'expected':expected,'manual_results':'not_interpreted; inspect operator record separately'}


def prepare(root, build_directory, plan_path, output):
    root=Path(root);build_directory=Path(build_directory)
    validate(root)
    if build_directory.is_symlink():raise ValueError('Regular build directory required')
    files={'build.json':read(build_directory/'build.json',1048576),
           'compile.log':read(build_directory/'compile.log',8*1048576),
           'plan.json':read(plan_path,8*1048576),
           'capabilities.json':(json.dumps(CAPABILITIES,indent=2)+'\n').encode(),
           'native-inventory.json':read(root/'native/inventory.json',262144)}
    for name in BINARIES:files['artifacts/'+name]=read(build_directory/'artifacts'/name,16*1048576)
    for name in SOURCES:
        raw=read(build_directory/'project'/name,1048576)
        if raw!=read(root/PROJECT/name,1048576):raise ValueError('Build source differs from this kit')
        files['source/'+name]=raw
    expected=checked(files)
    record={'format':'org.opensmell.experimental.board-trial-packet','version':'0.1','experimental':True,
            'physical_validation':False,'transport':'not_opened','expected':expected,
            'files':{n:digest(b) for n,b in files.items()}}
    with tempfile.TemporaryDirectory(prefix='opensmell-board-packet-') as tmp:
        staged=Path(tmp)/'packet';staged.mkdir()
        for name,raw in files.items():
            path=staged/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        (staged/'packet.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
        rows='\n'.join('| {channel} | {gpio} | {commanded} | {requested_duty} | NOT RUN |'.format(**row) for row in expected['channels'])
        (staged/'manual-results.md').write_text('''# Dry-load operator record — NOT RUN

Preparation does not establish a flashed board, wiring, electrical behavior or odor.
This editable record is deliberately not hashed or interpreted by packet inspection.
Retain packet.json and all original inputs beside any completed operator record.

Operator / UTC / explicit authorization: NOT RUN
Exact board, binary flashed SHA256 / source revision: NOT RUN
BOM, MOSFET G/S/D orientation, wiring photos / supply settings: NOT RUN
Instrument identities / duty/current trace files: NOT RUN

| Channel | GPIO | Commanded | Requested duty | Independent electrical observation |
| --- | --- | --- | --- | --- |
'''+rows+'''

Boot outputs off / enable-high boot refusal: NOT RUN
Independent load disconnect / low-to-high GPIO32 permission: NOT RUN
Duration/deadline / correlated execution IDs and raw serial report: NOT RUN
Explicit Stop / enable drop / no restart / lost-link expiry: NOT RUN
Failures / uncertainty / shutdown: NOT RUN
Olfactory result: NOT RUN — resistive dummy loads only
''',encoding='utf-8')
        (staged/'README.md').write_text('''# Passive ESP32 dry-load trial packet (experimental)

Original build log/record, source files, four compiled artifacts and exact SDK
plan retained. packet.json binds their bytes and declared expected duties. No
flash, port, process, serial command, wiring or physical validation occurred.

From the trusted extracted kit with its SDK installed:
python prepare_board_trial.py inspect --directory /path/to/moved-packet

Inspection needs only this packet plus the trusted script/SDK, not original
build paths or the kit native source tree. Historical paths/compile commands in
build.json are opaque declarations and are NEVER invoked. No executable/port is
chosen from this packet. No ready-to-send wire file or automatic run is supplied.

A separately authorized human must first follow the actual BOM/wiring/bench:
https://github.com/YAAASSS/OpenSmell/blob/main/hardware/esp32/DRY_LOAD.md
Record observations separately in manual-results.md; no values are prefilled.
Inspection deliberately does not validate or interpret that editable record.
Expected duty/duration and offline capability compatibility are declarations,
not current, PWM calibration, correct flashed firmware or an olfactory result.
This packet is not authenticated/signed or an electrically validated design.

Fixed file hashes and SDK plan reconstruction establish internal consistency.
Unknown original build/plan/source content survives unchanged. Existing output
refuses; late IO may leave partial files (no atomic/durable transaction claim).
''',encoding='utf-8')
        shutil.copytree(staged,Path(output))
    return inspect(output)


def main():
    parser=argparse.ArgumentParser(description=__doc__);commands=parser.add_subparsers(dest='command',required=True)
    p=commands.add_parser('prepare');p.add_argument('--build-directory',type=Path,required=True)
    p.add_argument('--plan',type=Path,required=True);p.add_argument('--output-directory',type=Path,required=True)
    p=commands.add_parser('inspect');p.add_argument('--directory',type=Path,required=True)
    args=parser.parse_args()
    result=prepare(ROOT,args.build_directory,args.plan,args.output_directory) if args.command=='prepare' else inspect(args.directory)
    print(json.dumps(result,allow_nan=False))

if __name__=='__main__':main()
