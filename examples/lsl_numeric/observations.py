"""Explicit retained LSL sample -> generic SDK graph -> revalidated numeric CSV.

Copied application example. Numeric values are not perceptual measurements.
No pylsl, process, network, device, unit conversion or time alignment occurs.
"""
import argparse
import base64
import csv
import importlib.util
import io
import json
from pathlib import Path
import sys
from uuid import UUID, uuid5

# Work both beside capture.py in the checkout and in the extracted kit.
_capture_path = Path(__file__).with_name('lsl_numeric_capture.py')
if not _capture_path.exists():
    _capture_path = Path(__file__).with_name('capture.py')
_spec = importlib.util.spec_from_file_location('opensmell_numeric_capture_example', _capture_path)
_capture = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_capture)

KEY = 'org.opensmell.example.lsl-numeric-observations'
SCHEME = 'org.opensmell.example.lsl-numeric-values'
MAX_POLICY = 32768
MAX_GRAPH = 4 * 1048576
NAMESPACE = UUID('d9ff017d-420c-47b6-a71d-1472ea01de6a')
LIMITS = [
    'Application example, not a normative numeric or perceptual scheme.',
    'Source/target/property/unit/origin declarations and hashes are not authentication or calibration.',
    'One selected sample; no pooling, resampling, normalization, chemical identity or inferred stimulus.',
    'Raw remote source and receiver arrival clocks remain separate, without synchronization or cue association.',
    'Requested-count completeness is not lossless acquisition; no physical or olfactory outcome is established.',
]


def snapshot(raw):
    return {'encoding': 'base64', 'data': base64.b64encode(raw).decode(),
            'sha256': _capture.sha(raw), 'byte_count': len(raw)}


def restore(value, bound):
    if not isinstance(value, dict) or value.get('encoding') != 'base64':
        raise ValueError('Expected retained byte snapshot')
    data = value.get('data')
    if not isinstance(data, str) or len(data) > 4 * ((bound + 2) // 3):
        raise ValueError('Snapshot exceeds byte bound')
    raw = base64.b64decode(data, validate=True)
    if not 0 < len(raw) <= bound or type(value.get('byte_count')) is not int or value['byte_count'] != len(raw) or value.get('sha256') != _capture.sha(raw):
        raise ValueError('Changed snapshot')
    return raw


def text(value, name):
    if not isinstance(value, str) or not value.strip() or len(value) > 256:
        raise ValueError('Explicit nonblank bounded ' + name + ' required')
    return value


def project(raw, policy_raw):
    """Return a graph dict using installed SDK resource/serialization models.

    Policy binds exact record bytes, sample index, origin and channel label/unit
    presence, and supplies property names. It cannot change values or units.
    Unknown input/policy content remains in exact recoverable snapshots.
    """
    from opensmell.experimental.core_interchange import interchange_registry
    from opensmell.experimental.generic_graph import GenericResourceGraph, generic_graph_to_dict
    from opensmell.experimental.resources import Observation, ObservationTarget, Reference, Result, ResultScheme, Stimulus
    payload = _capture.inspect_record(raw)
    if payload['status'] != 'complete':
        raise ValueError('Only a complete capture can be projected')
    if not isinstance(policy_raw, bytes) or not 0 < len(policy_raw) <= MAX_POLICY:
        raise ValueError('Policy bytes required within32KiB')
    policy = _capture.decode(policy_raw)
    if not isinstance(policy, dict) or policy.get('version') != '0.1' or policy.get('record_sha256') != _capture.sha(raw):
        raise ValueError('Unsupported or stale record-bound policy')
    index = policy.get('sample_index')
    if type(index) is not int or not 0 <= index < len(payload['samples']):
        raise ValueError('Explicit zero-based retained sample index required')
    contract = _capture.contract(restore(payload['contract_snapshot'], _capture.MAX_CONTRACT))
    origin = text(policy.get('declared_origin'), 'origin')
    if origin != contract.get('origin'):
        raise ValueError('Origin must match the retained contract declaration')
    channels = policy.get('channels')
    if not isinstance(channels, list) or not 1 <= len(channels) <= 16:
        raise ValueError('Select1..16 explicit channels')
    seen, properties, measurements = set(), set(), []
    sample = payload['samples'][index]
    for selection in channels:
        if not isinstance(selection, dict): raise ValueError('Expected channel selection object')
        channel = selection.get('index')
        if type(channel) is not int or not 0 <= channel < len(sample['values']) or channel in seen:
            raise ValueError('Unique zero-based retained channel indexes required')
        seen.add(channel)
        actual = payload['metadata']['channels'][channel]
        if _capture.canonical(selection.get('expected_channel')) != _capture.canonical(actual):
            raise ValueError('Channel label/unit presence or value does not match explicit policy')
        prop = text(selection.get('property'), 'property')
        if prop in properties: raise ValueError('Selected properties must be unique')
        properties.add(prop)
        measurement = {'property': prop, 'value': sample['values'][channel], 'channel_index': channel,
                       'label': actual['label']}
        if 'unit' in actual: measurement['unit'] = actual['unit']
        measurements.append(measurement)
    identity = _capture.sha(raw) + '\n' + _capture.sha(policy_raw)
    def rid(kind): return str(uuid5(NAMESPACE, identity + '\n' + kind))
    stimulus = Stimulus(id=rid('stimulus'), extra={'status': 'unspecified', 'scope': 'No presented stimulus or odor inferred from numeric stream'})
    target = ObservationTarget(id=rid('target'), extra={'kind': 'declared_lsl_source', 'declared_origin': origin,
        'source_id': payload['metadata']['source_id'], 'stream_uid': payload['metadata']['uid'], 'authenticated': False})
    observation = Observation(id=rid('observation'), stimulus=Reference(stimulus.id), target=Reference(target.id),
        results=[Result(ResultScheme(SCHEME, '0.1'), {'measurements': measurements})],
        context={'sample_index': index, 'source_timestamp': sample['source_timestamp'],
                 'arrival_lsl_clock': sample['arrival_lsl_clock'], 'clock_scope': payload['clock_scope'],
                 'declared_origin': origin, 'measurement_domain': 'caller_selected_numeric', 'physical_validation': False})
    graph = GenericResourceGraph(resources=[stimulus, target, observation], extra={KEY: {
        'version': '0.1', 'primary_resource_id': observation.id, 'capture': snapshot(raw),
        'policy': snapshot(policy_raw), 'limitations': LIMITS}})
    return generic_graph_to_dict(graph, registry=interchange_registry())


def encode(value):
    raw = (json.dumps(value, ensure_ascii=True, indent=2, allow_nan=False) + '\n').encode()
    if len(raw) > MAX_GRAPH: raise ValueError('Graph exceeds4MiB')
    return raw


def revalidate(raw):
    """Check SDK structure, recover sources, and reproduce the complete graph.

    Unknown original fields are retained; edits to the derived graph require a
    fresh explicit projection, rather than silently becoming measured evidence.
    """
    from opensmell.experimental.core_interchange import interchange_registry
    from opensmell.experimental.generic_graph import generic_graph_from_dict
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_GRAPH: raise ValueError('Graph bytes required within4MiB')
    value = _capture.decode(raw)
    generic_graph_from_dict(value, registry=interchange_registry())
    retained = value[KEY]
    if retained.get('version') != '0.1': raise ValueError('Unsupported projection')
    capture_raw = restore(retained['capture'], _capture.MAX_RECORD)
    policy_raw = restore(retained['policy'], MAX_POLICY)
    expected = project(capture_raw, policy_raw)
    # JSON canonical bytes also distinguish signed zero, int/float and unknown edits.
    if _capture.canonical(value) != _capture.canonical(expected):
        raise ValueError('Graph disagrees with retained capture/policy; project again')
    return value, capture_raw, policy_raw


def table(raw):
    value, _, _ = revalidate(raw)
    observation = value['resources'][2]
    context = observation['context']
    out = io.StringIO(newline=''); writer = csv.writer(out, lineterminator='\n')
    writer.writerow(['observation_id', 'sample_index', 'channel_index', 'property', 'label', 'unit_presence', 'unit', 'value', 'source_timestamp', 'arrival_lsl_clock', 'declared_origin'])
    for measurement in observation['results'][0]['data']['measurements']:
        writer.writerow([observation['id'], context['sample_index'], measurement['channel_index'], measurement['property'],
                         measurement['label'], 'present' if 'unit' in measurement else 'absent', measurement.get('unit', ''),
                         repr(measurement['value']), repr(context['source_timestamp']), repr(context['arrival_lsl_clock']), context['declared_origin']])
    return out.getvalue().encode()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    create = sub.add_parser('project'); create.add_argument('capture', type=Path); create.add_argument('--policy', type=Path, required=True)
    create.add_argument('--output', type=Path, required=True)
    analyze = sub.add_parser('table'); analyze.add_argument('graph', type=Path); analyze.add_argument('--output', type=Path, required=True)
    recover = sub.add_parser('recover-capture'); recover.add_argument('graph', type=Path); recover.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == 'project':
            data = encode(project(_capture.bounded(args.capture, _capture.MAX_RECORD), _capture.bounded(args.policy, MAX_POLICY)))
        else:
            raw = _capture.bounded(args.graph, MAX_GRAPH)
            data = table(raw) if args.command == 'table' else revalidate(raw)[1]
        with args.output.open('xb') as stream: stream.write(data)
        print(json.dumps({'status': 'exported', 'physical_validation': False})); return 0
    except (ValueError, TypeError, KeyError, IndexError, OSError) as error:
        print(str(error), file=sys.stderr); return 1


if __name__ == '__main__': raise SystemExit(main())
