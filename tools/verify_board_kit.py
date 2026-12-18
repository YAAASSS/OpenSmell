"""Compile an actual ESP32 target from the extracted kit; never upload or execute it."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import venv
import zipfile


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path)
    p.add_argument('--platformio',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();archive=a.archive.resolve(strict=True);frontend=a.platformio.resolve(strict=True)
    output=a.output.resolve();output.mkdir(parents=True,exist_ok=False)
    result={'result':'incomplete','physical_validation':False,'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest()}
    def save():(output/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    save()
    with tempfile.TemporaryDirectory(prefix='opensmell-board-kit-') as tmp:
        kit=Path(tmp)/'extracted kit with spaces';kit.mkdir()
        with zipfile.ZipFile(archive) as z:
            names=z.namelist()
            if len(set(names))!=len(names) or any(not (kit/n).resolve().is_relative_to(kit) for n in names):raise ValueError('Unsafe ZIP')
            z.extractall(kit)
        env={k:v for k,v in os.environ.items() if k not in {'PYTHONPATH','PYTHONHOME'}}
        def run(destination,expected=0):
            r=subprocess.run([sys.executable,'board_bench.py','--platformio',str(frontend),'--output',str(destination)],cwd=kit,env=env,capture_output=True,text=True,timeout=650)
            if r.returncode!=expected:raise RuntimeError(f'Board entry returned {r.returncode}: {r.stdout} {r.stderr}')
        build=output/'build'
        run(build)
        raw=(build/'build.json').read_bytes();record=json.loads(raw)
        assert record['status']=='compiled' and record['environment']=='esp32-dry-load'
        assert record['platformio_version']=='PlatformIO Core, version 6.1.18'
        assert len(record['artifacts'])==4 and not record['physical_validation']
        for name,expected in record['artifacts'].items():
            data=(build/name).read_bytes()
            assert {'byte_length':len(data),'sha256':hashlib.sha256(data).hexdigest()}==expected
        for name,expected in record['source_files'].items():
            data=(kit/'native/hardware/esp32'/name).read_bytes()
            assert data==(build/'project'/name).read_bytes()
            assert {'byte_length':len(data),'sha256':hashlib.sha256(data).hexdigest()}==expected
        log=(build/'compile.log').read_bytes()
        run(build,expected=1)
        assert (build/'build.json').read_bytes()==raw and (build/'compile.log').read_bytes()==log
        changed=kit/'native/hardware/esp32/platformio.ini';changed.write_bytes(changed.read_bytes()+b'\n; changed\n')
        run(output/'changed-source',expected=1)
        assert not (output/'changed-source').exists()
        result.update(result='passed',environment=record['environment'],platformio_version=record['platformio_version'],
                      source_files=record['source_files'],artifacts=record['artifacts'],
                      collision_preserves_build=True,changed_project_refuses_before_output=True,
                      scope='Actual extracted ESP32 compile; no flash, physical port, firmware execution or electrical/olfactory validation')
        changed.write_bytes(changed.read_bytes().removesuffix(b'\n; changed\n'))
        environment=Path(tmp)/'sdk environment'
        venv.EnvBuilder(with_pip=True,system_site_packages=True).create(environment)
        python=environment/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
        def sdk_run(command,expected=0):
            value=subprocess.run(list(map(str,command)),cwd=kit,env=env,capture_output=True,text=True,timeout=180)
            if value.returncode!=expected:raise RuntimeError(f'{command}: {value.returncode} {value.stdout[-2000:]} {value.stderr[-2000:]}')
            return value.stdout
        wheel,=(kit/'packages').glob('*.whl')
        sdk_run([python,'-m','pip','install','--no-index','--no-deps','--ignore-installed',wheel])
        location=sdk_run([python,'-I','-c','import opensmell;print(opensmell.__file__)']).strip()
        assert Path(location).is_relative_to(environment)
        from .board_trial_proof import verify as verify_packet
        result['trial_packet']=verify_packet(kit,python,build,output/'trial-packet',sdk_run)
        save()
    print(json.dumps(result))


if __name__=='__main__':main()
