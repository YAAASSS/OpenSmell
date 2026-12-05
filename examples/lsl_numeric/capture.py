"""Bounded explicit numeric LSL capture and passive moved-record inspection.

Copied application example, not a normative SDK/LSL recording format or XDF.
Only capture imports pylsl; inspect/CSV need just the Python standard library.
"""
import argparse
import base64
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import sys
import time
import xml.etree.ElementTree as ET

MAX_CONTRACT = 16384
MAX_XML = 131072
MAX_RECORD = 2 * 1048576
POLICY = {'processing_flags': 0, 'recover': False, 'clock_correction': 'not_requested', 'sorting': 'none'}
FORMAT = 'org.opensmell.example.lsl-numeric-capture'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(',', ':')).encode()


def pairs(values):
    result = {}
    for key, value in values:
        if key in result: raise ValueError('Duplicate JSON member')
        result[key] = value
    return result


def decode(raw):
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError('Nonfinite JSON number')))


def bounded(path, limit):
    with Path(path).open('rb') as stream: raw = stream.read(limit + 1)
    if not raw or len(raw) > limit: raise ValueError('Nonempty input exceeds supported byte bound')
    return raw


def number(value):
    if type(value) not in (int, float):
        raise ValueError('Finite numeric sample/timestamp required')
    try: finite = math.isfinite(value)
    except OverflowError: finite = False
    if not finite: raise ValueError('Finite numeric sample/timestamp required')
    return value


def contract(raw):
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_CONTRACT: raise ValueError('Contract exceeds16KiB')
    value = decode(raw)
    if not isinstance(value, dict): raise ValueError('Expected channel contract object')
    for key in ('name', 'type'):
        if not isinstance(value.get(key), str) or not 0 < len(value[key]) <= 256: raise ValueError('Explicit name/type required')
    if value.get('channel_format') != 'double64' or type(value.get('nominal_srate')) not in (int, float) or value['nominal_srate'] != 0:
        raise ValueError('First example supports explicit irregular double64 streams only')
    channels = value.get('channels')
    if not isinstance(channels, list) or not 1 <= len(channels) <= 16: raise ValueError('Select1..16 expected channels')
    labels = []
    for item in channels:
        if not isinstance(item, dict) or not isinstance(item.get('label'), str) or not 0 < len(item['label']) <= 128:
            raise ValueError('Each channel requires an explicit label')
        if 'unit' in item and (not isinstance(item['unit'], str) or len(item['unit']) > 128):
            raise ValueError('Unit must be an explicit string, including empty, or absent')
        labels.append(item['label'])
    if len(set(labels)) != len(labels): raise ValueError('Channel labels must be distinct')
    return value


def leaf(node, path):
    found = node.findall(path)
    if len(found) != 1 or list(found[0]): raise ValueError('Missing/ambiguous metadata leaf: ' + path)
    return found[0].text or ''


def metadata(xml):
    if not isinstance(xml, str) or len(xml.encode('utf-8')) > MAX_XML: raise ValueError('Metadata exceeds128KiB')
    if '<!DOCTYPE' in xml or '<!ENTITY' in xml: raise ValueError('Unsupported XML declaration')
    root = ET.fromstring(xml)
    if root.tag != 'info': raise ValueError('Expected complete LSL info XML')
    channels = root.findall('desc/channels/channel')
    if not 1 <= len(channels) <= 16: raise ValueError('Expected explicit channel metadata')
    result = {'name': leaf(root, 'name'), 'type': leaf(root, 'type'),
              'source_id': leaf(root, 'source_id'), 'uid': leaf(root, 'uid'),
              'channel_count': int(leaf(root, 'channel_count')),
              'channel_format': leaf(root, 'channel_format'),
              'nominal_srate': float(leaf(root, 'nominal_srate')), 'channels': []}
    number(result['nominal_srate'])
    if not result['uid'] or result['channel_count'] != len(channels): raise ValueError('Invalid stream identity/count')
    for channel in channels:
        item = {'label': leaf(channel, 'label')}
        units = channel.findall('unit')
        if units: item['unit'] = leaf(channel, 'unit')
        result['channels'].append(item)
    return result


def match(meta, expected, source_id):
    for key in ('name', 'type', 'channel_format', 'nominal_srate'):
        if meta[key] != expected[key]: raise ValueError('Stream metadata disagrees with expected ' + key)
    if meta['source_id'] != source_id or len(meta['channels']) != len(expected['channels']):
        raise ValueError('Stream source ID/channel count mismatch')
    for actual, want in zip(meta['channels'], expected['channels']):
        projection = {k: want[k] for k in ('label', 'unit') if k in want}
        if actual != projection: raise ValueError('Channel label/unit presence or value mismatch')


def requests(source_id, samples, duration, discovery):
    if not isinstance(source_id, str) or not 0 < len(source_id) <= 256: raise ValueError('Explicit bounded source ID required')
    if type(samples) is not int or not 1 <= samples <= 1024: raise ValueError('Sample count must be1..1024')
    if not .1 <= number(duration) <= 30 or not .1 <= number(discovery) <= 5:
        raise ValueError('Duration must be0.1..30s and discovery0.1..5s')


def encode_record(payload):
    value = {'format': FORMAT, 'version': '0.1', 'payload': payload, 'sha256': sha(canonical(payload))}
    raw = (json.dumps(value, indent=2, ensure_ascii=True, allow_nan=False) + '\n').encode()
    if len(raw) > MAX_RECORD: raise ValueError('Capture record exceeds2MiB')
    return raw


def capture(source_id, raw_contract, samples, duration, discovery, output, *, lsl=None, clock=time.monotonic):
    expected = contract(raw_contract)
    requests(source_id, samples, duration, discovery)
    payload = {'status': 'incomplete', 'physical_validation': False,
               'request': {'source_id': source_id, 'samples': samples, 'duration': duration, 'discovery_timeout': discovery},
               'contract_snapshot': {'encoding': 'base64', 'data': base64.b64encode(raw_contract).decode(),
                                     'sha256': sha(raw_contract), 'byte_count': len(raw_contract)},
               'policy': dict(POLICY), 'metadata': None, 'metadata_snapshot': None, 'samples': [],
               'clock_scope': 'source_timestamp is unchanged remote LSL clock; arrival_lsl_clock is receiver local LSL clock; no clock mapping',
               'completeness_scope': 'Requested count reached only; not full stream, lossless acquisition, clock sync or causal cue/sample association',
               'error': None}
    inlet = None
    with Path(output).open('xb') as stream:
        def save():
            raw = encode_record(payload)
            stream.seek(0); stream.write(raw); stream.truncate(); stream.flush()
        save()
        try:
            if lsl is None:
                import pylsl as lsl
            if lsl.__version__ != '1.18.7': raise ValueError('Use the explicit pinned pylsl1.18.7 runtime')
            lsl.set_config_content('[multicast]\nResolveScope = machine\n[lab]\nKnownPeers = {127.0.0.1}\n')
            payload['runtime'] = {'pylsl': lsl.__version__, 'liblsl': lsl.library_info()}
            # minimum2 intentionally waits for ambiguity within the discovery window.
            found = lsl.resolve_byprop('source_id', source_id, minimum=2, timeout=discovery)
            payload['candidate_count'] = len(found)
            if len(found) != 1: raise ValueError('Require exactly one stream within explicit discovery window')
            info = found[0]
            if info.channel_count() != len(expected['channels']) or info.channel_format() != lsl.cf_double64:
                raise ValueError('Resolved format/count mismatch')
            deadline = clock() + duration
            def remaining():
                left = deadline - clock()
                if left <= 0: raise TimeoutError('Capture deadline reached before requested count')
                return left
            inlet = lsl.StreamInlet(info, max_buflen=1, max_chunklen=1, recover=False, processing_flags=0)
            xml = inlet.info(timeout=remaining()).as_xml()
            if not isinstance(xml, str) or len(xml.encode('utf-8')) > MAX_XML: raise ValueError('Metadata exceeds128KiB')
            payload['metadata_snapshot'] = {'xml': xml, 'sha256': sha(xml.encode()), 'byte_count': len(xml.encode())}
            meta = metadata(xml)
            payload['metadata'] = meta
            match(meta, expected, source_id)
            if meta['uid'] != info.uid(): raise ValueError('Stream UID changed during metadata acquisition')
            inlet.open_stream(timeout=remaining())
            save()
            while len(payload['samples']) < samples:
                values, stamp = inlet.pull_sample(timeout=min(.1, remaining()))
                if values is None: continue
                if len(values) != len(expected['channels']): raise ValueError('Sample channel count changed')
                # Preserve native float values/order, including signed zero; never repair.
                record = {'index': len(payload['samples']), 'values': [number(v) for v in values],
                          'source_timestamp': number(stamp), 'arrival_lsl_clock': number(lsl.local_clock())}
                payload['samples'].append(record); save()
            inlet.close_stream(); inlet = None
            payload['status'] = 'complete'
        except Exception as error:
            if isinstance(error, TimeoutError): status = 'incomplete'
            elif isinstance(error, (ValueError, TypeError, ET.ParseError)): status = 'invalid'
            elif lsl is not None and isinstance(error, getattr(getattr(lsl, 'util', lsl), 'LostError', ())): status = 'lost'
            else: status = 'error'
            payload.update(status=status, error=type(error).__name__ + ': ' + str(error))
        finally:
            if inlet is not None:
                try: inlet.close_stream()
                except Exception as error:
                    payload['close_error'] = type(error).__name__ + ': ' + str(error)
            save()
    return payload


def inspect_record(raw):
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_RECORD: raise ValueError('Record bytes required within2MiB')
    envelope = decode(raw)
    if not isinstance(envelope, dict) or envelope.get('format') != FORMAT or envelope.get('version') != '0.1':
        raise ValueError('Unsupported capture record')
    payload = envelope['payload']
    if not isinstance(payload, dict) or envelope.get('sha256') != sha(canonical(payload)): raise ValueError('Changed capture payload')
    wanted = payload['request']; requests(wanted['source_id'], wanted['samples'], wanted['duration'], wanted['discovery_timeout'])
    snapshot = payload['contract_snapshot']
    if snapshot.get('encoding') != 'base64' or len(snapshot['data']) > 4 * ((MAX_CONTRACT + 2) // 3): raise ValueError('Invalid contract snapshot')
    raw_contract = base64.b64decode(snapshot['data'], validate=True)
    if snapshot.get('sha256') != sha(raw_contract) or snapshot.get('byte_count') != len(raw_contract): raise ValueError('Changed contract snapshot')
    expected = contract(raw_contract)
    if payload.get('policy') != POLICY or payload.get('physical_validation') is not False: raise ValueError('Unsupported capture policy/physical claim')
    if payload.get('status') not in ('complete', 'incomplete', 'invalid', 'lost', 'error'): raise ValueError('Invalid capture state')
    rows = payload['samples']
    if not isinstance(rows, list) or len(rows) > wanted['samples']: raise ValueError('Invalid retained count')
    if payload.get('metadata_snapshot') is not None:
        meta_snapshot = payload['metadata_snapshot']; xml = meta_snapshot['xml']
        if not isinstance(xml, str) or len(xml.encode('utf-8')) > MAX_XML: raise ValueError('Metadata exceeds128KiB')
        if meta_snapshot.get('sha256') != sha(xml.encode()) or meta_snapshot.get('byte_count') != len(xml.encode()): raise ValueError('Changed metadata snapshot')
        try: meta = metadata(xml)
        except (ValueError, TypeError, ET.ParseError):
            if payload['metadata'] is not None or rows or payload['status'] != 'invalid': raise
        else:
            if payload['metadata'] != meta: raise ValueError('Metadata projection disagrees with retained XML')
            if rows or payload['status'] == 'complete': match(meta, expected, wanted['source_id'])
    elif rows or payload.get('metadata') is not None: raise ValueError('Samples require retained complete metadata')
    for i, row in enumerate(rows):
        if row.get('index') != i or type(row.get('index')) is not int or not isinstance(row.get('values'), list) or len(row['values']) != len(expected['channels']):
            raise ValueError('Invalid retained sample/index')
        for value in [*row['values'], row['source_timestamp'], row['arrival_lsl_clock']]: number(value)
    if payload['status'] == 'complete':
        if len(rows) != wanted['samples'] or payload.get('error') is not None or payload.get('close_error'):
            raise ValueError('Complete claim disagrees with count/error')
        if payload.get('candidate_count') != 1 or payload.get('runtime', {}).get('pylsl') != '1.18.7': raise ValueError('Unsupported complete runtime/discovery')
    return payload


def csv_view(payload):
    if payload['status'] != 'complete': raise ValueError('Incomplete capture is inspectable but not a complete CSV export')
    table = io.StringIO(newline=''); writer = csv.writer(table, lineterminator='\n')
    writer.writerow(['sample_index', 'source_timestamp', 'arrival_lsl_clock', 'channel_index', 'label', 'unit_presence', 'unit', 'value'])
    for row in payload['samples']:
        for i, (channel, value) in enumerate(zip(payload['metadata']['channels'], row['values'])):
            writer.writerow([row['index'], repr(row['source_timestamp']), repr(row['arrival_lsl_clock']), i,
                             channel['label'], 'present' if 'unit' in channel else 'absent', channel.get('unit', ''), repr(value)])
    return table.getvalue().encode('utf-8')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__); commands = parser.add_subparsers(dest='command', required=True)
    collect = commands.add_parser('capture'); collect.add_argument('--source-id', required=True)
    collect.add_argument('--contract', type=Path, required=True); collect.add_argument('--samples', type=int, required=True)
    collect.add_argument('--duration', type=float, required=True); collect.add_argument('--discovery-timeout', type=float, default=2)
    collect.add_argument('--output', type=Path, required=True)
    inspect = commands.add_parser('inspect'); inspect.add_argument('record', type=Path)
    inspect.add_argument('--csv', type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == 'capture':
            payload = capture(args.source_id, bounded(args.contract, MAX_CONTRACT), args.samples, args.duration, args.discovery_timeout, args.output)
        else:
            payload = inspect_record(bounded(args.record, MAX_RECORD))
            if args.csv:
                data = csv_view(payload)
                with args.csv.open('xb') as stream: stream.write(data)
        print(json.dumps({'status': payload['status'], 'samples': len(payload['samples']),
                          'expected_samples': payload['request']['samples'], 'physical_validation': False}))
        return 0 if payload['status'] == 'complete' else 3
    except (ValueError, TypeError, KeyError, OSError, ET.ParseError) as error:
        print(str(error), file=sys.stderr); return 1


if __name__ == '__main__': raise SystemExit(main())
