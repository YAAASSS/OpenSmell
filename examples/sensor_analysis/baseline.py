"""Passive, explicit two-batch historical sensor-class baseline. See SENSOR_BASELINE.md.

Copied/extracted example using the installed SDK; not a new SDK or wire contract.
No download, device command, model pickle, tuning or inferred chemical identity.
"""
import argparse
import csv
import hashlib
import importlib.metadata
import io
import json
from pathlib import Path
import platform
import sys
import warnings

from opensmell.experimental.gas_sensor import gas_sensor_feature_csv, FEATURES, MAX_GRAPH_BYTES

MAX_CSV_BYTES = 2 * 1048576


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_bounded(path, bound):
    with Path(path).open('rb') as stream:
        raw = stream.read(bound + 1)
    if not raw or len(raw) > bound:
        raise ValueError(f'Input must be nonempty and within {bound} bytes')
    return raw


def partition(graph, table):
    """Use only the exact installed export of a fully revalidated retained graph."""
    if not isinstance(table, bytes) or len(table) > MAX_CSV_BYTES:
        raise ValueError('CSV bytes required within 2MiB')
    if gas_sensor_feature_csv(graph) != table:
        raise ValueError('CSV disagrees with graph export; regenerate with sensor-feature-table')
    rows = list(csv.DictReader(io.StringIO(table.decode('utf-8'))))
    observations = []
    for start in range(0, len(rows), 128):
        group = rows[start:start + 128]
        first = group[0]
        observations.append({
            'batch': int(first['batch']), 'source_row': int(first['source_row']),
            'input_sha256': first['input_sha256'],
            'source_declaration_sha256': first['source_declaration_sha256'],
            'source_line_sha256': first['source_line_sha256'],
            'observation_id': first['observation_id'],
            'class_token': first['source_class_token'],
            'concentration_ppmv_token': first['concentration_ppmv_token'],
            'values': [float(r['value_token']) for r in group],
        })
    return observations


def checked_inputs(train_graph, train_csv, test_graph, test_csv):
    train, test = partition(train_graph, train_csv), partition(test_graph, test_csv)
    # One explicit batch per side; no random split, implicit pooling or pairing.
    if len({r['batch'] for r in train}) != 1 or len({r['batch'] for r in test}) != 1:
        raise ValueError('One explicit batch per partition required')
    if train[0]['batch'] == test[0]['batch']:
        raise ValueError('Training and test batches must differ')
    if {r['input_sha256'] for r in train} & {r['input_sha256'] for r in test}:
        raise ValueError('Training and test must come from distinct parent inputs')
    for key in ('observation_id', 'source_line_sha256'):
        if {r[key] for r in train} & {r[key] for r in test}:
            raise ValueError('Overlapping observations/source lines across partitions')
    if ({(r['input_sha256'], r['source_row']) for r in train}
            & {(r['input_sha256'], r['source_row']) for r in test}):
        raise ValueError('Overlapping parent input rows across partitions')
    # Byte-different declarations may retain batch-specific acquisition context.
    classes = sorted({r['class_token'] for r in train})
    if len(classes) < 2 or any(sum(r['class_token'] == c for r in train) < 2 for c in classes):
        raise ValueError('Training requires at least two classes and two observations per class')
    if set(classes) != {r['class_token'] for r in test}:
        raise ValueError('Test must explicitly contain exactly the training classes')
    return train, test, classes


def compute(train_graph, train_csv, test_graph, test_csv):
    train, test, classes = checked_inputs(train_graph, train_csv, test_graph, test_csv)
    # Optional scientific dependencies load only after source/split validation.
    import numpy as np
    import sklearn
    from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix
    from sklearn.neighbors import NearestCentroid
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    if sklearn.__version__ != '1.7.2':
        raise ValueError('This example requires scikit-learn1.7.2; use the supplied requirements')
    x_train = np.asarray([r['values'] for r in train], dtype=np.float64)
    x_test = np.asarray([r['values'] for r in test], dtype=np.float64)
    y_train = [r['class_token'] for r in train]
    y_test = [r['class_token'] for r in test]
    estimator = make_pipeline(StandardScaler(), NearestCentroid(metric='euclidean', priors='uniform'))
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        estimator.fit(x_train, y_train)  # NEVER fit/fit_transform on the test data.
        predicted = estimator.predict(x_test).tolist()
    scaler, classifier = estimator.steps[0][1], estimator.steps[1][1]
    model = {'algorithm': 'StandardScaler -> NearestCentroid', 'metric': 'euclidean',
             'priors': 'uniform', 'shrink_threshold': None, 'fit_partition': 'train',
             'standardization': 'training mean and population variance (ddof0); constant scale1',
             'feature_indices': list(range(1, 129)),
             'feature_order': [{'sensor': i // 8 + 1, 'feature': FEATURES[i % 8]} for i in range(128)],
             'feature_units': 'unspecified; no unit conversion or calibration',
             'concentration_used_as_feature': False,
             'mean': scaler.mean_.tolist(), 'variance': scaler.var_.tolist(),
             'scale': scaler.scale_.tolist(), 'classes': classifier.classes_.tolist(),
             'centroids_standardized': classifier.centroids_.tolist()}
    # Explicit JSON finite check before any output; no opaque executable model.
    json.dumps(model, allow_nan=False)
    def selection(records):
        return [{k: v for k, v in r.items() if k != 'values'} for r in records]
    result = {'format': 'org.opensmell.example.sensor-baseline', 'version': '0.1',
              'status': 'complete', 'experimental': True, 'physical_validation': False,
              'selection': {'train': selection(train), 'test': selection(test)},
              'metrics': {'test_count': len(test), 'correct': sum(a == b for a, b in zip(y_test, predicted)),
                          'accuracy': float(accuracy_score(y_test, predicted)),
                          'balanced_accuracy': float(balanced_accuracy_score(y_test, predicted)),
                          'confusion_labels': classes,
                          'confusion_matrix_true_rows_predicted_columns': confusion_matrix(y_test, predicted, labels=classes).tolist(),
                          'train_support': {c: y_train.count(c) for c in classes},
                          'test_support': {c: y_test.count(c) for c in classes}},
              'warnings': [str(w.message) for w in caught],
              'versions': {p: importlib.metadata.version(p) for p in
                           ('opensmell', 'numpy', 'scipy', 'scikit-learn', 'joblib', 'threadpoolctl')},
              'python': platform.python_version(),
              'limits': ['Caller-selected historical features/classes; not a full-corpus benchmark, drift compensation or odor prediction.',
                         'Batch declarations and hashes are not authentication; split checks cannot establish acquisition independence.',
                         'No tuning, random split, pairing, imputation, feature selection, units inferred, calibration, mapping or transport.',
                         'No generalization/performance guarantee or new sensor/olfactory measurements; no independent adoption evidence.',
                         'Keep retained graphs for complete unknowns, declaration and exact selected source recovery; full batch not embedded.',
                         'Output is best-effort files, not an atomic transaction; incomplete IO must not be interpreted as a complete run.']}
    predictions = io.StringIO(newline='')
    writer = csv.writer(predictions, lineterminator='\n')
    writer.writerow(['observation_id', 'batch', 'source_row', 'source_line_sha256', 'true_class_token', 'predicted_class_token'])
    for row, label in zip(test, predicted):
        writer.writerow([row['observation_id'], row['batch'], row['source_row'], row['source_line_sha256'], row['class_token'], label])
    return result, model, predictions.getvalue().encode('utf-8')


def run(train_graph_path, train_csv_path, test_graph_path, test_csv_path, output):
    output = Path(output)
    if output.exists():
        raise FileExistsError('Output directory already exists; choose a NEW directory')
    raw = {'train.osmell': read_bounded(train_graph_path, MAX_GRAPH_BYTES),
           'train.csv': read_bounded(train_csv_path, MAX_CSV_BYTES),
           'test.osmell': read_bounded(test_graph_path, MAX_GRAPH_BYTES),
           'test.csv': read_bounded(test_csv_path, MAX_CSV_BYTES)}
    report, model, predictions = compute(raw['train.osmell'], raw['train.csv'], raw['test.osmell'], raw['test.csv'])
    payloads = {**{'inputs/' + name: value for name, value in raw.items()},
                'model.json': (json.dumps(model, indent=2, allow_nan=False) + '\n').encode(),
                'predictions.csv': predictions,
                'baseline.py': Path(__file__).read_bytes()}
    report['files'] = {name: {'sha256': digest(value), 'byte_count': len(value)} for name, value in payloads.items()}
    encoded = (json.dumps(report, indent=2, allow_nan=False) + '\n').encode()
    output.mkdir(parents=True, exist_ok=False)
    # No output for input/model refusal. After IO begins retain an incomplete marker.
    (output / 'status.json').write_text('{"status":"incomplete"}\n', encoding='utf-8')
    for name, value in payloads.items():
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(value)
    with (output / 'report.json').open('xb') as stream:
        stream.write(encoded)
    (output / 'status.json').write_text('{"status":"complete"}\n', encoding='utf-8')
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--train', nargs=2, metavar=('GRAPH', 'CSV'), required=True)
    parser.add_argument('--test', nargs=2, metavar=('GRAPH', 'CSV'), required=True)
    parser.add_argument('--output-directory', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        report = run(*args.train, *args.test, args.output_directory)
    except (ValueError, TypeError, OSError, ImportError) as error:
        print(str(error), file=sys.stderr)
        return 1
    print(json.dumps({'status': report['status'], 'metrics': report['metrics'], 'physical_validation': False}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
