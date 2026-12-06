"""Passive explicit numeric Observation/trial association with a movable bundle.

Copied application example using installed SDK dossier/receipt/binding checks.
Never launches LSL, software endpoints or hardware; no clock or causal inference.
"""
import argparse
from copy import deepcopy
import csv
import importlib.util
import io
import json
from pathlib import Path
import re
import sys
import tempfile

_path = Path(__file__).with_name('lsl_numeric_observations.py')
if not _path.exists(): _path = Path(__file__).with_name('observations.py')
_spec = importlib.util.spec_from_file_location('opensmell_numeric_observations_example', _path)
_bridge = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_bridge)
_codec = _bridge._capture
FORMAT = 'org.opensmell.example.numeric-trial-analysis'
MAX_ANALYSIS = 256 * 1048576
COLUMNS = {
    'numeric': ['ordinal', 'trial_id', 'receipt_state', 'observation_id', 'sample_index',
                'channel_index', 'property', 'label', 'unit_presence', 'unit', 'value',
                'source_timestamp', 'arrival_lsl_clock', 'declared_origin', 'binding_index',
                'binding_record', 'association_scope'],
    'trials': ['ordinal', 'trial_id', 'receipt_state', 'request_id', 'execution_id',
               'observation_ids', 'numeric_value_count', 'caller_record'],
}
LIMITS = [
    'Caller-selected ID association only, not time synchronization, causal attribution or a new acquisition.',
    'Receipt states and independently supplied numeric values remain separate; completion creates no measurement.',
    'An Observation binds once; unmatched or ambiguous bindings remain visible but produce no joined numeric row.',
    'Numeric example scheme stays opaque to ordinary perceptual analysis; no unit conversion or rating inference.',
    'Sources, IDs, origin and hashes are unauthenticated declarations, not physical or olfactory validation.',
]


def _dossier(directory):
    from opensmell.experimental.experiment_run import load_prepared_experiment
    plans, context = load_prepared_experiment(directory)
    files = {'experiment.json': context['manifest'], **context['retained_inputs']}
    for trial, raw in zip(context['trial_order'], plans):
        name = trial['plan_file']
        if not re.fullmatch(r'plan-[0-9]{3}\.json', name): raise ValueError('Unsupported generated plan filename')
        files[name] = _bridge.snapshot(raw)
    return files


def _restore_dossier(files, directory):
    if not isinstance(files, dict) or not 4 <= len(files) <= 20: raise ValueError('Unsupported dossier inventory')
    for name, value in files.items():
        if name not in {'experiment.json', 'trials.csv', 'source.osmell', 'profile.json', 'profiles.json'} and not re.fullmatch(r'plan-[0-9]{3}\.json', name):
            raise ValueError('Unsupported retained dossier filename')
        raw = _bridge.restore(value, 8 * 1048576)
        (Path(directory) / name).write_bytes(raw)


def analyze(directory, report_raw, observations_raw, bindings_raw):
    """Use existing SDK receipt/one-use ID checks, then interpret only our graph.

    Capture graph is fully reproduced from its exact record/policy snapshots.
    Dossier bytes are captured once with the normal loader; all subsequent SDK
    recomputation uses a private immutable copy, never re-reads caller paths.
    """
    from opensmell.experimental.trial_analysis import analyze_experiment
    graph, _, _ = _bridge.revalidate(observations_raw)
    files = _dossier(directory)
    with tempfile.TemporaryDirectory(prefix='opensmell-numeric-trial-') as temporary:
        _restore_dossier(files, temporary)
        sdk = analyze_experiment(temporary, report_raw, observations_raw, bindings_raw)
    observation = graph['resources'][2]
    obs_id = observation['id']
    joined = [b for b in sdk['tables']['bindings'] if b['status'] == 'joined' and b['record']['observation_id'] == obs_id]
    if len(joined) > 1: raise ValueError('SDK returned ambiguous selected Observation binding')
    rows = []
    trials = deepcopy(sdk['tables']['trials'])
    if joined:
        binding = joined[0]
        trial = next(t for t in trials if t['trial_id'] == binding['record']['trial_id'])
        context = observation['context']
        for measurement in observation['results'][0]['data']['measurements']:
            rows.append({**deepcopy(measurement), 'unit_presence': 'present' if 'unit' in measurement else 'absent',
                'observation_id': obs_id, 'sample_index': context['sample_index'],
                'source_timestamp': context['source_timestamp'], 'arrival_lsl_clock': context['arrival_lsl_clock'],
                'clock_scope': context['clock_scope'], 'declared_origin': context['declared_origin'],
                'ordinal': trial['ordinal'], 'trial_id': trial['trial_id'], 'receipt_state': trial['receipt_state'],
                'binding_index': binding['binding_index'], 'binding_record': deepcopy(binding['record']),
                'association_scope': 'caller_declared_not_time_or_causal'})
    for trial in trials:
        trial['numeric_value_count'] = sum(r['trial_id'] == trial['trial_id'] for r in rows)
    # The SDK correctly leaves this example scheme opaque. Only those two exact
    # expected projection issues are discharged by our revalidated interpretation.
    # The original SDK result/issues remain unchanged and fully retained below.
    issues = []
    for issue in sdk['coverage']['issues']:
        if issue.get('scope') == 'observations' and issue.get('code') == 'uninterpreted_result' and issue.get('path') == '/resources/2/results/0':
            continue
        if issue.get('scope') == 'join' and issue.get('code') == 'observation_without_projected_results' and issue.get('observation_id') == obs_id:
            continue
        issues.append(deepcopy(issue))
    return {'format': FORMAT, 'version': '0.1', 'experimental': True,
            'status': 'partial' if issues else 'joined', 'execution': 'not_attempted', 'physical_validation': False,
            'dossier': files, 'sdk_analysis': sdk, 'tables': {'trials': trials, 'numeric': rows},
            'coverage': {'issues': issues, 'numeric_value_count': len(rows)}, 'limitations': LIMITS}


def encode(value):
    raw = (json.dumps(value, ensure_ascii=True, indent=2, allow_nan=False) + '\n').encode()
    if len(raw) > MAX_ANALYSIS: raise ValueError('Analysis exceeds256MiB')
    return raw


def table(result, name):
    output = io.StringIO(newline=''); writer = csv.DictWriter(output, fieldnames=COLUMNS[name], lineterminator='\n')
    writer.writeheader()
    for row in result['tables'][name]:
        cells = {}
        for key in COLUMNS[name]:
            value = row.get(key)
            if key in {'value', 'source_timestamp', 'arrival_lsl_clock'}: value = repr(value)
            elif isinstance(value, (dict, list)): value = json.dumps(value, ensure_ascii=True, allow_nan=False)
            cells[key] = value
        writer.writerow(cells)
    return output.getvalue().encode()


def write_bundle(result, directory):
    """Validate complete derived data before exclusively reserving output."""
    encoded = encode(result)
    tables = {name: table(result, name) for name in COLUMNS}
    inputs = result['sdk_analysis']['inputs']
    originals = {name: _bridge.restore(inputs[key], bound) for name, key, bound in
                 [('report.json', 'execution_report', 64*1048576), ('observations.json', 'observations', _bridge.MAX_GRAPH),
                  ('bindings.csv', 'bindings', 65536)]}
    output = Path(directory); output.mkdir(parents=True, exist_ok=False)
    marker = output / 'analysis.json'
    marker.write_text('{"status":"incomplete","execution":"not_attempted"}\n')
    dossier = output / 'dossier'; dossier.mkdir()
    _restore_dossier(result['dossier'], dossier)
    for name, raw in originals.items(): (output / name).write_bytes(raw)
    for name, raw in tables.items(): (output / (name + '.csv')).write_bytes(raw)
    (output / 'analysis.pending').write_bytes(encoded)
    (output / 'analysis.pending').replace(marker)


def _read(directory, name, bound):
    path = Path(directory) / name
    if path.is_symlink() or not path.is_file(): raise ValueError('Expected regular retained file: ' + name)
    return _codec.bounded(path, bound)


def reanalyze(directory):
    """Recompute from moved retained files and reject stale derived artifacts."""
    old = _codec.decode(_read(directory, 'analysis.json', MAX_ANALYSIS))
    if not isinstance(old, dict) or old.get('format') != FORMAT or old.get('version') != '0.1':
        raise ValueError('Unsupported or incomplete numeric analysis bundle')
    result = analyze(Path(directory) / 'dossier', _read(directory, 'report.json', 64*1048576),
                     _read(directory, 'observations.json', _bridge.MAX_GRAPH), _read(directory, 'bindings.csv', 65536))
    if _codec.canonical(old) != _codec.canonical(result): raise ValueError('Bundle analysis disagrees with retained inputs')
    for name in COLUMNS:
        if _read(directory, name + '.csv', MAX_ANALYSIS) != table(result, name):
            raise ValueError('Changed derived CSV: ' + name)
    return result


def main(argv=None):
    from opensmell.exceptions import OpenSmellError
    parser = argparse.ArgumentParser(description=__doc__); commands = parser.add_subparsers(dest='command', required=True)
    create = commands.add_parser('analyze'); create.add_argument('dossier', type=Path)
    create.add_argument('--report', type=Path, required=True); create.add_argument('--observations', type=Path, required=True)
    create.add_argument('--bindings', type=Path, required=True); create.add_argument('--output-directory', type=Path, required=True)
    repeat = commands.add_parser('reanalyze'); repeat.add_argument('bundle', type=Path)
    repeat.add_argument('--output-directory', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == 'analyze':
            result = analyze(args.dossier, _codec.bounded(args.report, 64*1048576),
                             _codec.bounded(args.observations, _bridge.MAX_GRAPH), _codec.bounded(args.bindings, 65536))
        else: result = reanalyze(args.bundle)
        write_bundle(result, args.output_directory)
        print(json.dumps({'status': result['status'], 'numeric_value_count': len(result['tables']['numeric']),
                          'execution': 'not_attempted', 'physical_validation': False}))
        return 3 if result['status'] == 'partial' else 0
    except (ValueError, TypeError, KeyError, IndexError, OSError, OpenSmellError) as error:
        print(str(error), file=sys.stderr); return 1


if __name__ == '__main__': raise SystemExit(main())
