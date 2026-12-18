"""Actual compiled-board artifact -> moved passive packet -> separate mock IO proof."""
import json
from pathlib import Path
import shutil


def verify(kit,python,build,output,run):
    output.mkdir()
    plan=output/'caller-plan.json'
    raw_plan=run([python,'-I','-m','opensmell','plan',kit/'data/multisource_diphenyl_ether.osmell',
         '--profile',kit/'native/hardware/esp32/dry_load_profile.json','--resource-id',
         'e6ad8ce3-dc6e-5d94-9287-57665d48fc0b','--duration','1'])
    with plan.open('xb') as f:f.write(raw_plan.encode('utf-8'))
    original_plan=plan.read_bytes();original_build=(build/'build.json').read_bytes()
    originals={p.name:p.read_bytes() for p in (build/'artifacts').iterdir()}
    target=output/'packet'
    command=[python,kit/'prepare_board_trial.py','prepare','--build-directory',build,'--plan',plan,'--output-directory',target]
    run(command);run(command,expected=1)
    assert (target/'plan.json').read_bytes()==original_plan and (target/'build.json').read_bytes()==original_build
    for name,raw in originals.items():assert (target/'artifacts'/name).read_bytes()==raw
    # Build the actual sketch's host wrapper separately, never execute a board
    # binary. Explicit compiler choice; this is not part of packet preparation.
    compiler=shutil.which('g++')
    if not compiler:raise ValueError('Explicit available g++ required by Linux board packet proof')
    run([python,kit/'native_bench.py','--compiler',compiler,'--output',output/'native-build'])
    host=json.loads((output/'native-build/build.json').read_bytes())['executable']
    # Delete original compiler outputs/config/source tree before reinspection.
    shutil.rmtree(build);plan.unlink();shutil.rmtree(kit/'native')
    target.rename(output/'moved-packet');target=output/'moved-packet'
    run([python,kit/'prepare_board_trial.py','inspect','--directory',target])
    run([python,'-I','-c',r'''
import json,sys
from pathlib import Path
from opensmell.experimental.native_replay import _NativePipe
p=json.loads(Path(sys.argv[1],'plan.json').read_bytes())['plan'];pipe=_NativePipe(Path(sys.argv[2]));trace=[]
def exchange(req):
 line=req if isinstance(req,str) else json.dumps(req)
 raw,reply=pipe.exchange(line+'\n');trace.append({'request':line,'reply':raw});return reply
try:
 caps=exchange({'protocol_version':'0.1','type':'get_capabilities'})
 target=json.loads(Path(sys.argv[1],'capabilities.json').read_bytes())
 assert all(caps[k]==v for k,v in target.items())
 exchange('!enable 0');exchange('!enable 1')
 a=exchange({'protocol_version':'0.1','type':'render','duration':p['duration'],'commands':p['commands']});assert a['type']=='ok'
 assert exchange('!pins')['host_pwm']==[64,153,0]
 exchange('!advance 1000')
 assert exchange({'type':'execution_status','profile':'local-simulator-lifecycle-v1','execution_id':a['execution_id']})['state']=='completed'
 assert exchange('!pins')['host_pwm']==[0,0,0]
finally:pipe.close()
Path(sys.argv[3]).write_text(json.dumps({'scope':'Separate actual-source host replay: mock GPIO/clock, not execution of retained ESP32 binary or electrical telemetry','physical_validation':False,'transcript':trace},indent=2)+'\n')
''',target,host,output/'separate-mock-transcript.json'])
    # Passive API traps after import: neither inspector nor preparer may launch
    # a process/socket. Only inspection remains possible without original build.
    run([python,'-c',r'''
import importlib.util,socket,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[1]).parent))
spec=importlib.util.spec_from_file_location('packet',sys.argv[1]);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def no(*a,**k):raise AssertionError('Passive packet opened process/socket')
subprocess.Popen=no;subprocess.run=no;socket.socket=no
assert m.inspect(sys.argv[2])['status']=='verified'
''',kit/'prepare_board_trial.py',target])
    binary=target/'artifacts/firmware.bin';raw=binary.read_bytes();binary.write_bytes(raw+b'changed')
    run([python,kit/'prepare_board_trial.py','inspect','--directory',target],expected=1);binary.write_bytes(raw)
    record=target/'manual-results.md';assert 'NOT RUN' in record.read_text()
    result={'result':'passed','exact_compiled_artifacts_and_plan':True,'original_build_source_paths_removed':True,
            'moved_installed_inspection':True,'modified_binary_refused':True,'collision_preserves_packet':True,
            'passive_no_process_or_socket':True,'manual_observations':'NOT RUN','physical_validation':False,
            'separate_host_pwm':[64,153,0],'separate_host_deadline_zero':True}
    (output/'result.json').write_text(json.dumps(result,indent=2)+'\n');return result
