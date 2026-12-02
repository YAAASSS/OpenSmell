"""Compile the explicit ESP32 dry-load target and retain a manual-bench build record.

Requires the caller's trusted PlatformIO Core 6.1.18 and its normal toolchain
resources. PlatformIO may obtain pinned dependencies through its configuration.
No upload target, device port, serial client or native endpoint is invoked.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from native_bench import validate

ROOT = Path(__file__).resolve().parent
PROJECT = Path('native/hardware/esp32')
SOURCES = ('platformio.ini', 'lifecycle_experiment.h',
           'opensmell_device_protocol_0_1/opensmell_device_protocol_0_1.ino')
BINARIES = ('firmware.bin', 'firmware.elf', 'bootloader.bin', 'partitions.bin')


def digest(raw):
    return {'sha256': hashlib.sha256(raw).hexdigest(), 'byte_length': len(raw)}


def build(root, frontend, output):
    validate(root)  # all declared native bytes, before output/compiler
    # A new directory reserves this attempt; failed builds remain incomplete.
    output.mkdir(parents=True, exist_ok=False)
    record = {'format': 'org.opensmell.experimental.board-build', 'version': '0.1',
              'status': 'incomplete', 'physical_validation': False,
              'environment': 'esp32-dry-load', 'board': 'esp32dev',
              'platformio': str(frontend), 'native_inventory': digest((root/'native/inventory.json').read_bytes()),
              'source_files': {}, 'artifacts': {},
              'limits': ['Compilation and hashes are not electrical or olfactory observations.',
                         'Trusted PlatformIO may acquire configured dependencies; no offline or bit-reproducible build claim.',
                         'No upload, port, firmware execution or physical validation performed.']}
    def save():
        (output/'build.json').write_text(json.dumps(record, indent=2)+'\n', encoding='utf-8')
    save()
    try:
        project = output/'project'
        for name in SOURCES:
            raw = (root/PROJECT/name).read_bytes()
            target = project/name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            record['source_files'][name] = digest(raw)
        version = subprocess.run([str(frontend), '--version'], capture_output=True, text=True,
                                 check=True, timeout=30).stdout.strip()
        if version != 'PlatformIO Core, version 6.1.18':
            raise ValueError('Explicit PlatformIO Core 6.1.18 required; got '+version)
        record['platformio_version'] = version
        command = [str(frontend), 'run', '--project-dir', str(project), '--environment', 'esp32-dry-load']
        record['compile_command'] = command
        save()
        with (output/'compile.log').open('x', encoding='utf-8') as log:
            subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=600)
        artifacts = output/'artifacts'
        artifacts.mkdir()
        for name in BINARIES:
            source = project/'.pio/build/esp32-dry-load'/name
            if source.is_symlink() or not source.is_file():
                raise ValueError('Regular compiled artifact required: '+name)
            raw = source.read_bytes()
            if not raw:
                raise ValueError('Empty compiled artifact: '+name)
            (artifacts/name).write_bytes(raw)
            record['artifacts']['artifacts/'+name] = digest(raw)
        record['compile_log'] = digest((output/'compile.log').read_bytes())
        record['status'] = 'compiled'
        save()
    except Exception as error:
        record['detail'] = str(error)
        save()
        raise
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--platformio', type=Path, required=True, help='Explicit trusted PlatformIO Core 6.1.18 executable')
    parser.add_argument('--output', type=Path, required=True, help='New build directory; existing paths refuse')
    args = parser.parse_args()
    frontend = args.platformio.resolve(strict=True)
    if not frontend.is_file():
        raise ValueError('Regular PlatformIO executable required')
    result = build(ROOT, frontend, args.output.resolve())
    print(json.dumps({'status': result['status'], 'environment': result['environment'],
                      'artifacts': result['artifacts'], 'physical_validation': False}))


if __name__ == '__main__':
    main()
