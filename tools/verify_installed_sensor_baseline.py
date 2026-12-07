"""Install the kit wheel and run its copied optional scikit-learn example.

Optional analysis dependencies installed from explicitly supplied local wheels,
not part of the offline SDK closure. No downloads, redistribution or physical IO.
"""
import argparse
import csv
import io
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import venv
import zipfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--train', nargs=2, type=Path, metavar=('GRAPH', 'CSV'))
    parser.add_argument('--test', nargs=2, type=Path, metavar=('GRAPH', 'CSV'))
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--analysis-wheelhouse', type=Path, required=True,
                        help='Prepared local pinned scientific wheels; no downloader runs')
    args = parser.parse_args()
    if bool(args.train) != bool(args.test): parser.error('Supply both explicit train/test pairs')
    archive = args.archive.resolve(strict=True)
    wheelhouse = args.analysis_wheelhouse.resolve(strict=True)
    if not wheelhouse.is_dir(): parser.error('Analysis wheelhouse must be a directory')
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    kit = output / 'kit'; kit.mkdir()
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        if len(set(names)) != len(names) or any(not (kit / n).resolve().is_relative_to(kit) for n in names):
            raise ValueError('Unsafe or duplicate ZIP paths')
        z.extractall(kit)
    env = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME', 'NODE_PATH', 'NODE_OPTIONS'}}
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    environment = output / 'venv'
    venv.EnvBuilder(with_pip=True, system_site_packages=True).create(environment)
    python = environment / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    def run(command, expected=0, runtime_env=None):
        r = subprocess.run([str(x) for x in command], cwd=kit, env=env if runtime_env is None else runtime_env, capture_output=True, text=True, timeout=180)
        if r.returncode != expected: raise RuntimeError(f'{command}: {r.returncode}\n{r.stdout}\n{r.stderr}')
        return r.stdout
    wheel, = (kit / 'packages').glob('*.whl')
    run([python, '-m', 'pip', 'install', '--no-index', '--no-deps', '--ignore-installed', wheel])
    run([python, '-m', 'pip', 'install', '--no-index', '--ignore-installed', '--find-links', wheelhouse,
         '-r', kit / 'sensor-analysis-requirements.txt'])
    location = run([python, '-I', '-c', 'import opensmell;print(opensmell.__file__)']).strip()
    assert Path(location).is_relative_to(environment)
    caller = output / 'caller'
    if args.train:
        caller.mkdir()
        for src, name in zip([*args.train, *args.test], ['train.osmell', 'train.csv', 'test.osmell', 'test.csv']):
            shutil.copyfile(src.resolve(strict=True), caller / name)
    else:
        run([python, '-I', kit / 'prepare_sensor_analysis.py', '--output-directory', caller])
    inputs = [caller / n for n in ('train.osmell', 'train.csv', 'test.osmell', 'test.csv')]
    def command(script, paths, destination):
        return [python, '-I', script, '--train', *paths[:2], '--test', *paths[2:], '--output-directory', destination]
    analysis = output / 'analysis'
    run(command(kit / 'sensor_baseline.py', inputs, analysis))
    report = json.loads((analysis / 'report.json').read_bytes())
    assert report['status'] == 'complete' and report['physical_validation'] is False
    assert json.loads((analysis / 'status.json').read_bytes())['status'] == 'complete'
    for path in inputs: assert (analysis / 'inputs' / path.name).read_bytes() == path.read_bytes()
    model = json.loads((analysis / 'model.json').read_bytes())
    feature_rows = list(csv.DictReader(io.StringIO(inputs[1].read_text())))
    for i in range(128):
        values = [float(r['value_token']) for r in feature_rows[i::128]]
        mean = math.fsum(values) / len(values)
        variance = math.fsum((v - mean) ** 2 for v in values) / len(values)
        assert math.isclose(model['mean'][i], mean, rel_tol=1e-10, abs_tol=1e-12)
        assert math.isclose(model['variance'][i], variance, rel_tol=1e-10, abs_tol=1e-12)
    if not args.train:
        model = json.loads((analysis / 'model.json').read_bytes())
        assert model['mean'] == [6., 6.] + [0.] * 126
        assert model['variance'] == [17., 17.] + [0.] * 126
        assert model['scale'][2:] == [1.] * 126
        assert report['metrics']['confusion_matrix_true_rows_predicted_columns'] == [[1, 0], [0, 1]]
        assert b'900719925474099312345' in (analysis / 'inputs/train.osmell').read_bytes()
    before = (analysis / 'report.json').read_bytes()
    run(command(kit / 'sensor_baseline.py', inputs, analysis), expected=1)
    assert (analysis / 'report.json').read_bytes() == before
    run(command(kit / 'sensor_baseline.py', [*inputs[:2], *inputs[:2]], output / 'overlap'), expected=1)
    assert not (output / 'overlap').exists()
    # A missing/modified feature CSV refuses before output rather than being repaired.
    csv_before = inputs[3].read_bytes(); inputs[3].write_bytes(csv_before.rsplit(b'\n', 2)[0] + b'\n')
    run(command(kit / 'sensor_baseline.py', inputs, output / 'stale'), expected=1)
    assert not (output / 'stale').exists()
    inputs[3].write_bytes(csv_before)
    moved = output / 'moved analysis'; shutil.move(analysis, moved)
    shutil.rmtree(caller)
    paths = [moved / 'inputs' / p.name for p in inputs]
    rerun = output / 'recomputed'
    run(command(moved / 'baseline.py', paths, rerun))
    for name in ['report.json', 'model.json', 'predictions.csv']:
        assert (moved / name).read_bytes() == (rerun / name).read_bytes()
    # Standalone Node consumer, no Python on PATH and all child creation denied.
    node = shutil.which('node')
    if not node: raise ValueError('Node22+ required for scientific consumer proof')
    node = Path(node).resolve()
    node_only = output / 'node-only'; node_only.mkdir()
    if os.name == 'nt': shutil.copyfile(node, node_only / 'node.exe')
    else: (node_only / 'node').symlink_to(node)
    node_env = dict(env, PATH=str(node_only))
    guard = output / 'no-child.cjs'
    guard.write_text("const c=require('node:child_process');for(const k of ['spawn','spawnSync','exec','execSync','execFile','execFileSync','fork'])c[k]=()=>{throw Error('No child allowed')};\n")
    consumer = kit / 'sensor_predict.cjs'
    def consume(directory, destination, expected=0):
        return json.loads(run([node, '--require', guard, consumer, directory, '--output-directory', destination], expected, runtime_env=node_env)) if expected != 1 else run([node, '--require', guard, consumer, directory, '--output-directory', destination], 1, runtime_env=node_env)
    node_output = output / 'node predictions'
    summary = consume(moved, node_output)
    assert summary['matches_python'] and summary['count'] == report['metrics']['test_count']
    node_report = json.loads((node_output / 'predictions.json').read_bytes())
    assert all(p['matches_python'] for p in node_report['predictions'])
    for name in ['report.json', 'status.json', *report['files']]:
        assert (node_output / 'source' / name).read_bytes() == (moved / name).read_bytes()
    # The copied model/graphs/declarations remain sufficient after original paths
    # and even the Python executable environment are unavailable to the consumer.
    moved_node = output / 'moved node predictions'; node_output.rename(moved_node)
    shutil.rmtree(moved); shutil.rmtree(rerun)
    node_again = output / 'node repeated'
    consume(moved_node / 'source', node_again)
    for name in ('predictions.json', 'predictions.csv'):
        assert (node_again / name).read_bytes() == (moved_node / name).read_bytes()
    before = (node_again / 'predictions.json').read_bytes()
    consume(moved_node / 'source', node_again, 1)
    assert (node_again / 'predictions.json').read_bytes() == before
    stale_node = output / 'changed baseline copy'; shutil.copytree(moved_node / 'source', stale_node)
    (stale_node / 'model.json').write_bytes((stale_node / 'model.json').read_bytes() + b' ')
    refused = output / 'no stale node output'
    consume(stale_node, refused, 1); assert not refused.exists()
    result = {'result': 'passed', 'physical_validation': False, 'installed_sdk': location,
              'caller_data': bool(args.train), 'metrics': report['metrics'], 'versions': report['versions'],
              'scaler_matches_training_only_statistics': True, 'exact_retained_inputs': True,
              'moved_removed_input_paths_recomputed': True, 'same_report_model_predictions': True,
              'stale_overlap_collision_refused': True,
              'node_consumer': {'matches_python': True, 'count': len(node_report['predictions']),
                  'node_version': node_report['node'], 'no_python_path_and_no_child': True,
                  'unknown_source_bytes_retained': True, 'moved_repeat_identical': True, 'stale_collision_refused': True},
              'dependency_scope': 'Pinned scientific stack installed from explicit local wheels; SDK build dependencies inherited, not a new closed offline SDK target or adoption proof'}
    (output / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
