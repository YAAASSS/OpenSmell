"""Bounded capture with deterministic fake inlet; real separate processes in CI."""
import copy
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import types
import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('numeric_capture', ROOT / 'examples/lsl_numeric/capture.py')
capture = importlib.util.module_from_spec(spec); spec.loader.exec_module(capture)
RAW = (ROOT / 'examples/lsl_numeric/contract.json').read_bytes()
XML = '''<info><name>OpenSmell numeric software fixture</name><type>OpenSmellNumericExample</type>
<source_id>owned</source_id><uid>unique</uid><channel_count>2</channel_count><channel_format>double64</channel_format>
<nominal_srate>0</nominal_srate><desc><channels><channel><label>synthetic.a</label><unit>arbitrary</unit></channel>
<channel><label>synthetic.b</label></channel></channels><unknown>α &amp; future</unknown></desc></info>'''


class Info:
    def channel_count(self): return 2
    def channel_format(self): return 2
    def uid(self): return 'unique'
    def as_xml(self): return XML


class Fake:
    __version__ = '1.18.7'; cf_double64 = 2
    def __init__(self, rows=None, candidates=1, xml=XML):
        self.rows = list(rows if rows is not None else [([-0., 0.], 2.), ([1.25, -2.5], 1.)])
        self.candidates = candidates; self.xml = xml; self.now = 0.; self.closed = False; self.opened = False
    def library_info(self): return 'mock runtime, not a real LSL proof'
    def set_config_content(self, text): pass
    def local_clock(self): return self.now + 10
    def resolve_byprop(self, key, value, **kwargs):
        assert key == 'source_id' and value == 'owned' and kwargs == {'minimum': 2, 'timeout': .1}
        return [Info()] * self.candidates
    def StreamInlet(self, info, **kwargs):
        assert kwargs == {'max_buflen': 1, 'max_chunklen': 1, 'recover': False, 'processing_flags': 0}
        return self
    def info(self, timeout): return types.SimpleNamespace(as_xml=lambda: self.xml)
    def open_stream(self, timeout): self.opened = True
    def close_stream(self): self.closed = True
    def pull_sample(self, timeout):
        self.now += .06
        return self.rows.pop(0) if self.rows else (None, 0.)


def collect(tmp_path, fake=None, count=2):
    fake = fake or Fake(); path = tmp_path / 'record.json'
    payload = capture.capture('owned', RAW, count, .2, .1, path, lsl=fake, clock=lambda: fake.now)
    return payload, path, fake


def test_source_values_order_signed_zero_unknowns_and_passive_csv(tmp_path, monkeypatch):
    payload, path, fake = collect(tmp_path)
    assert payload['status'] == 'complete' and fake.closed
    assert [r['source_timestamp'] for r in payload['samples']] == [2., 1.]
    assert math.copysign(1, payload['samples'][0]['values'][0]) == -1
    assert payload['metadata']['channels'] == [{'label': 'synthetic.a', 'unit': 'arbitrary'}, {'label': 'synthetic.b'}]
    assert payload['metadata_snapshot']['xml'] == XML
    def forbidden(*args, **kwargs): pytest.fail('Offline inspect started a process')
    monkeypatch.setattr(subprocess, 'Popen', forbidden)
    assert capture.inspect_record(path.read_bytes()) == payload
    data = capture.csv_view(payload)
    assert b'-0.0' in data and b'absent,,0.0' in data
    # Moving/removing original contract path does not affect the retained snapshot.
    import base64
    assert base64.b64decode(payload['contract_snapshot']['data']) == RAW
    assert b'900719925474099312345' in base64.b64decode(payload['contract_snapshot']['data'])
    moved = tmp_path / 'moved.json'; path.rename(moved)
    assert capture.main(['inspect', str(moved), '--csv', str(tmp_path / 'view.csv')]) == 0
    before = (tmp_path / 'view.csv').read_bytes()
    assert capture.main(['inspect', str(moved), '--csv', str(tmp_path / 'view.csv')]) == 1
    assert (tmp_path / 'view.csv').read_bytes() == before


@pytest.mark.parametrize('bad', ['name', 'unit', 'empty-unit', 'count', 'duplicate-label', 'doctype'])
def test_wrong_metadata_never_opens_sample_subscription(tmp_path, bad):
    xml = XML
    if bad == 'name': xml = xml.replace('numeric software', 'wrong software')
    elif bad == 'unit': xml = xml.replace('arbitrary', 'volts')
    elif bad == 'empty-unit': xml = xml.replace('<label>synthetic.b</label>', '<label>synthetic.b</label><unit/>')
    elif bad == 'count': xml = xml.replace('<channel_count>2', '<channel_count>3')
    elif bad == 'duplicate-label': xml = xml.replace('<label>synthetic.a</label>', '<label>synthetic.a</label><label>duplicate</label>')
    else: xml = '<!DOCTYPE info []>' + xml
    payload, path, fake = collect(tmp_path, Fake(xml=xml))
    assert payload['status'] == 'invalid' and not fake.opened and not payload['samples']
    assert capture.inspect_record(path.read_bytes())['status'] == 'invalid'


@pytest.mark.parametrize('candidates', [0, 2])
def test_absent_ambiguous_never_open(tmp_path, candidates):
    payload, path, fake = collect(tmp_path, Fake(candidates=candidates))
    assert payload['status'] == 'invalid' and not fake.opened
    assert capture.inspect_record(path.read_bytes())['candidate_count'] == candidates


@pytest.mark.parametrize('rows', [[([1.], 1.)], [([float('nan'), 0.], 1.)], [([1., 0.], float('inf'))]])
def test_bad_sample_preserves_invalid_prefix(tmp_path, rows):
    payload, path, _ = collect(tmp_path, Fake(rows=rows))
    assert payload['status'] == 'invalid' and not payload['samples']
    assert capture.inspect_record(path.read_bytes())['status'] == 'invalid'


def test_timeout_retains_partial_without_complete_export(tmp_path):
    payload, path, _ = collect(tmp_path, Fake(rows=[([1., 2.], 3.)]))
    assert payload['status'] == 'incomplete' and len(payload['samples']) == 1
    assert capture.main(['inspect', str(path)]) == 3
    assert capture.main(['inspect', str(path), '--csv', str(tmp_path / 'no.csv')]) == 1
    assert not (tmp_path / 'no.csv').exists()


@pytest.mark.parametrize('bad', ['hash', 'policy', 'projection', 'complete-count', 'contract'])
def test_stale_and_hash_consistent_unsupported_claim_refuse(tmp_path, bad):
    payload, path, _ = collect(tmp_path)
    envelope = json.loads(path.read_bytes()); p = envelope['payload']
    if bad == 'hash': p['samples'][0]['values'][0] = 9
    elif bad == 'policy': p['policy']['processing_flags'] = 1
    elif bad == 'projection': p['metadata']['channels'][0]['unit'] = 'volts'
    elif bad == 'complete-count': p['samples'].pop()
    else: p['contract_snapshot']['data'] = 'bad'
    if bad != 'hash': envelope['sha256'] = capture.sha(capture.canonical(p))
    with pytest.raises((ValueError, KeyError, TypeError)):
        capture.inspect_record(json.dumps(envelope).encode())


@pytest.mark.parametrize('kwargs', [{'samples': 0}, {'samples': True}, {'samples': 1025}, {'duration': .01}, {'duration': 31}, {'discovery': 6}, {'source_id': ''}])
def test_request_bounds_before_output(tmp_path, kwargs):
    args = dict(source_id='owned', raw_contract=RAW, samples=2, duration=.2, discovery=.1, output=tmp_path / 'none')
    args.update(kwargs)
    with pytest.raises(ValueError): capture.capture(**args, lsl=Fake())
    assert not (tmp_path / 'none').exists()


def test_contract_and_collision_before_optional_import(tmp_path):
    for raw in [b'{}', RAW + b'x' * 16384, b'{"name":1,"name":2}', RAW.replace(b'"double64"', b'"float32"')]:
        with pytest.raises(ValueError): capture.capture('owned', raw, 2, .2, .1, tmp_path / 'no', lsl=Fake())
    path = tmp_path / 'old'; path.write_bytes(b'keep')
    with pytest.raises(FileExistsError): capture.capture('owned', RAW, 2, .2, .1, path, lsl=Fake())
    assert path.read_bytes() == b'keep'


def test_explicit_empty_unit_is_preserved_as_present(tmp_path):
    value = json.loads(RAW); value['channels'][1]['unit'] = ''
    raw = json.dumps(value).encode()
    xml = XML.replace('<label>synthetic.b</label>', '<label>synthetic.b</label><unit/>')
    fake = Fake(xml=xml); path = tmp_path / 'record.json'
    capture.capture('owned', raw, 2, .2, .1, path, lsl=fake, clock=lambda: fake.now)
    payload = capture.inspect_record(path.read_bytes())
    assert payload['metadata']['channels'][1]['unit'] == ''
    assert b'synthetic.b,present,,0.0' in capture.csv_view(payload)


def test_detected_loss_retains_prefix_and_closes_without_recovery(tmp_path):
    class LostError(Exception): pass
    fake = Fake(rows=[([1., 2.], 3.)]); fake.LostError = LostError
    original = fake.pull_sample
    def pull(timeout):
        if not fake.rows: raise LostError('Owned injected loss')
        return original(timeout)
    fake.pull_sample = pull
    payload, path, _ = collect(tmp_path, fake)
    assert payload['status'] == 'lost' and len(payload['samples']) == 1 and fake.closed
    assert capture.inspect_record(path.read_bytes())['status'] == 'lost'


def test_record_and_metadata_bounds():
    with pytest.raises(ValueError): capture.inspect_record(b'x' * (2 * 1048576 + 1))
    with pytest.raises(ValueError): capture.metadata('x' * (131072 + 1))
    with pytest.raises(ValueError): capture.number(10 ** 400)


def test_native_pylsl_util_loss_namespace_preserves_lost_state(tmp_path):
    # pylsl1.18.7 exports LostError from util, not from its package root.
    class LostError(Exception): pass
    fake = Fake(rows=[([1., 2.], 3.)])
    fake.util = types.SimpleNamespace(LostError=LostError)
    original = fake.pull_sample
    def pull(timeout):
        if not fake.rows: raise LostError('Native util loss')
        return original(timeout)
    fake.pull_sample = pull
    payload, path, _ = collect(tmp_path, fake)
    assert payload['status'] == 'lost' and len(payload['samples']) == 1 and fake.closed
    assert capture.inspect_record(path.read_bytes())['status'] == 'lost'
