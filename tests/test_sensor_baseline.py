"""Meaningful split/source/model and normal copied-example checks."""
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import pytest
from opensmell.experimental.gas_sensor import import_gas_sensor_batch, gas_sensor_feature_csv

ROOT = Path(__file__).resolve().parents[1]


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'examples/sensor_analysis' / file)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


baseline = module('sensor_example', 'baseline.py')
synthetic = module('sensor_fixture', 'prepare_synthetic.py')


@pytest.fixture
def inputs(tmp_path):
    directory = tmp_path / 'caller'
    synthetic.prepare(directory)
    return [directory / n for n in ('train.osmell', 'train.csv', 'test.osmell', 'test.csv')]


def raw(paths):
    return [p.read_bytes() for p in paths]


def test_real_sklearn_train_only_constant_features_and_exact_sources(inputs, tmp_path):
    pytest.importorskip('sklearn')
    report, model, predictions = baseline.compute(*raw(inputs))
    assert model['mean'] == [6., 6.] + [0.] * 126
    assert model['variance'] == [17., 17.] + [0.] * 126
    assert model['scale'][2:] == [1.] * 126
    assert report['metrics']['accuracy'] == report['metrics']['balanced_accuracy'] == 1
    assert report['metrics']['confusion_matrix_true_rows_predicted_columns'] == [[1, 0], [0, 1]]
    assert report['metrics']['train_support'] == {'1': 2, '2': 2}
    assert report['metrics']['test_support'] == {'1': 1, '2': 1}
    # Dramatically changed test features/concentrations/labels cannot alter fit.
    parent = inputs[0].parent
    changed = (parent / 'test.dat').read_bytes().replace(b'1:2 ', b'1:200 ').replace(b'2:2 ', b'2:200 ')
    changed = changed.replace(b';12 ', b';99 ')
    changed = changed.replace(b'1;99', b'X;99').replace(b'2;99', b'1;99').replace(b'X;99', b'2;99')
    graph = import_gas_sensor_batch(changed, rows=[2, 1], batch=2, source_raw=(parent / 'test-source.json').read_bytes())
    _, again, _ = baseline.compute(*raw(inputs)[:2], graph, gas_sensor_feature_csv(graph))
    assert again == model
    output = tmp_path / 'analysis'
    result = baseline.run(*inputs, output)
    for path in inputs:
        assert (output / 'inputs' / path.name).read_bytes() == path.read_bytes()
    assert b'900719925474099312345' in (output / 'inputs/train.osmell').read_bytes()
    moved = tmp_path / 'moved'
    shutil.move(output, moved)
    shutil.rmtree(parent)
    args = [moved / 'inputs' / p.name for p in inputs]
    replay = tmp_path / 'replay'
    assert baseline.run(*args, replay) == result
    assert (replay / 'model.json').read_bytes() == (moved / 'model.json').read_bytes()
    assert (replay / 'predictions.csv').read_bytes() == predictions
    with pytest.raises(FileExistsError):
        baseline.run(*args, replay)


@pytest.mark.parametrize('bad', ['value', 'missing', 'duplicate', 'header', 'csv-other-graph', 'source-stale', 'late-stale'])
def test_stale_mixed_incomplete_inputs_refuse_before_output_or_model(inputs, tmp_path, monkeypatch, bad):
    graph, table, test_graph, test_csv = inputs
    if bad == 'value':
        before = table.read_bytes()
        assert b',1,,unspecified' in before
        table.write_bytes(before.replace(b',1,,unspecified', b',2,,unspecified', 1))
    elif bad == 'missing': table.write_bytes(b'\n'.join(table.read_bytes().splitlines()[:-1]) + b'\n')
    elif bad == 'duplicate': table.write_bytes(table.read_bytes() + table.read_bytes().splitlines(keepends=True)[1])
    elif bad == 'header': table.write_bytes(table.read_bytes().replace(b'value_token', b'value'))
    elif bad == 'csv-other-graph': table.write_bytes(test_csv.read_bytes())
    else:
        d = json.loads(test_graph.read_bytes())
        if bad == 'source-stale': d['org.opensmell.experimental.gas-sensor-import']['source_snapshot']['sha256'] = '0' * 64
        else: d['resources'][-1]['results'][0]['data']['sensors'][-1]['features']['delta_r'] = 1
        test_graph.write_text(json.dumps(d))
    def forbidden(*a, **k):
        pytest.fail('Invalid input reached scientific dependency import')
    # All source/CSV validation precedes any sklearn fit/import.
    import builtins
    original = builtins.__import__
    def guarded(name, *args, **kwargs):
        if name == 'sklearn' or name.startswith('sklearn.'): forbidden()
        return original(name, *args, **kwargs)
    monkeypatch.setattr(builtins, '__import__', guarded)
    with pytest.raises((ValueError, TypeError)):
        baseline.run(*inputs, tmp_path / 'no-output')
    assert not (tmp_path / 'no-output').exists()


@pytest.mark.parametrize('bad', ['same-batch', 'same-parent', 'copied-line', 'test-unseen-class', 'train-one-per-class'])
def test_explicit_split_refusals(inputs, bad):
    train_graph, train_csv, test_graph, test_csv = raw(inputs)
    directory = inputs[0].parent
    source = (directory / 'test-source.json').read_bytes()
    data = (directory / 'test.dat').read_bytes()
    batch = 2
    if bad == 'same-batch': batch = 1
    elif bad == 'same-parent': data = (directory / 'train.dat').read_bytes()
    elif bad == 'copied-line': data = (directory / 'train.dat').read_bytes().splitlines(keepends=True)[0] + data.splitlines(keepends=True)[1]
    elif bad == 'test-unseen-class': data = data.replace(b'2;12', b'3;12')
    else:
        train_graph = import_gas_sensor_batch((directory / 'train.dat').read_bytes(), rows=[1, 3], batch=1, source_raw=source)
        train_csv = gas_sensor_feature_csv(train_graph)
    test_graph = import_gas_sensor_batch(data, rows=[1, 2], batch=batch, source_raw=source)
    test_csv = gas_sensor_feature_csv(test_graph)
    with pytest.raises(ValueError):
        baseline.checked_inputs(train_graph, train_csv, test_graph, test_csv)


def test_graph_and_csv_bounds(inputs, tmp_path):
    inputs[0].write_bytes(b'x' * (1048576 + 1))
    with pytest.raises(ValueError): baseline.run(*inputs, tmp_path / 'none')
    assert not (tmp_path / 'none').exists()
    with pytest.raises(ValueError): baseline.partition(b'{}', b'x' * (2 * 1048576 + 1))


def test_numeric_overflow_refuses_before_output(inputs, tmp_path):
    pytest.importorskip('sklearn')
    directory = inputs[0].parent
    data = (directory / 'train.dat').read_bytes().replace(b'1:1 ', b'1:1e308 ').replace(b'1:11 ', b'1:-1e308 ')
    graph = import_gas_sensor_batch(data, rows=[1, 2, 3, 4], batch=1,
                                  source_raw=(directory / 'train-source.json').read_bytes())
    inputs[0].write_bytes(graph); inputs[1].write_bytes(gas_sensor_feature_csv(graph))
    with pytest.raises(ValueError): baseline.run(*inputs, tmp_path / 'no-output')
    assert not (tmp_path / 'no-output').exists()


def test_late_io_failure_retains_incomplete_status(inputs, tmp_path, monkeypatch):
    pytest.importorskip('sklearn')
    original = Path.open
    def failing(path, *args, **kwargs):
        if path.name == 'model.json' and args and args[0] == 'xb': raise OSError('injected disk failure')
        return original(path, *args, **kwargs)
    monkeypatch.setattr(Path, 'open', failing)
    output = tmp_path / 'incomplete'
    with pytest.raises(OSError): baseline.run(*inputs, output)
    assert json.loads((output / 'status.json').read_bytes())['status'] == 'incomplete'
    assert not (output / 'report.json').exists()
