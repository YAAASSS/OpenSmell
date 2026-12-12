"""Persistent authored mixture workspace; optional fixed Node opaque transfer."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile


def execute(args, root, manifest):
    from opensmell.experimental.starter import init_mixture_workspace, prepare_mixture_workspace
    from opensmell.experimental.mixture_observation import inspect_mixture_association, LIMIT
    output = Path(args.output_directory).absolute()
    if output.exists() or output.is_symlink():
        raise FileExistsError('Mixture workspace already exists')
    node, reader = None, root/'node_modules/@opensmell/graph-reader/cli.cjs'
    if args.verify_node:
        node = shutil.which('node')
        if not node or not reader.is_file():
            raise ValueError('Explicit Node exchange requires Node22+ and the locally installed reader package')
    if args.input_directory is not None:
        result = prepare_mixture_workspace(args.input_directory, output)
    else:
        with tempfile.TemporaryDirectory(prefix='opensmell-authored-mixture-') as tmp:
            source = Path(tmp)/'inputs'
            init_mixture_workspace(source)
            result = prepare_mixture_workspace(source, output)
    if args.verify_node:
        report = {'status': 'incomplete', 'physical_validation': False,
                  'scope': 'Opaque copied bytes, not mixture semantics validation or independent adoption'}
        marker = output/'node-transfer.json'
        marker.write_text(json.dumps(report, indent=2)+'\n')
        try:
            original = output/'association.osmell'
            copied = output/'node-returned.osmell'
            process = subprocess.run([node, str(reader), str(original), '--copy', str(copied)],
                                     capture_output=True, timeout=30)
            report.update(exit_code=process.returncode,
                          stdout=process.stdout.decode('utf-8'), stderr=process.stderr.decode('utf-8'))
            if process.returncode != 3:
                raise ValueError('Unknown association resources must report partial / exit3')
            with copied.open('rb') as f:
                raw = f.read(LIMIT+1)
            if len(raw) > LIMIT or raw != original.read_bytes():
                raise ValueError('Node returned bytes differ from original')
            inspect_mixture_association(raw)
            report.update(status='passed', sha256=hashlib.sha256(raw).hexdigest(),
                          revalidated_by='Installed Python association API')
        except Exception as error:
            report.update(status='failed', error=str(error))
            raise
        finally:
            marker.write_text(json.dumps(report, indent=2)+'\n')
        result = dict(result, node_transfer='passed')
    print(json.dumps(result, indent=2))
    return 0
