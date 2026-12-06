"""Explicit numeric application bridge; real copied/installed proof in LSL gate."""
import base64
import copy
import csv
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import pytest
from test_lsl_numeric import collect

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('numeric_observations', ROOT / 'examples/lsl_numeric/observations.py')
app = importlib.util.module_from_spec(spec); spec.loader.exec_module(app)


def inputs(tmp_path):
    payload, path, _ = collect(tmp_path)
    raw = path.read_bytes()
    policy = {'version': '0.1', 'record_sha256': app._capture.sha(raw), 'sample_index': 0,
              'declared_origin': 'software_fixture', 'unknown': {'integer': 900719925474099312345},
              'channels': [{'index': 1, 'expected_channel': {'label': 'synthetic.b'}, 'property': 'fixture.b'},
                           {'index': 0, 'expected_channel': {'label': 'synthetic.a', 'unit': 'arbitrary'}, 'property': 'fixture.a'}]}
    return raw, policy


def test_installed_models_roundtrip_values_clocks_unknowns_and_opaque_scope(tmp_path, monkeypatch):
    from opensmell.experimental.observation_table import observation_table
    def forbidden(*args, **kwargs): pytest.fail('Passive bridge started a process')
    monkeypatch.setattr(subprocess, 'Popen', forbidden)
    raw, policy = inputs(tmp_path); policy_raw = json.dumps(policy).encode()
    encoded = app.encode(app.project(raw, policy_raw))
    value, recovered, recovered_policy = app.revalidate(encoded)
    assert recovered == raw and recovered_policy == policy_raw
    assert base64.b64decode(value[app.KEY]['capture']['data']) == raw
    rows = list(csv.DictReader(io.StringIO(app.table(encoded).decode())))
    assert [r['property'] for r in rows] == ['fixture.b', 'fixture.a']
    assert [r['value'] for r in rows] == ['0.0', '-0.0']
    assert [r['unit_presence'] for r in rows] == ['absent', 'present']
    assert rows[0]['source_timestamp'] == '2.0' and rows[0]['arrival_lsl_clock'] == '10.06'
    assert value['resources'][0]['status'] == 'unspecified'
    assert value['resources'][1]['declared_origin'] == 'software_fixture'
    ordinary = observation_table(encoded)
    assert ordinary['status'] == 'partial' and ordinary['coverage']['measurement_count'] == 0
    assert ordinary['coverage']['issues'][0]['code'] == 'uninterpreted_result'
    assert app.encode(app.project(raw, policy_raw)) == encoded


@pytest.mark.parametrize('change', [
    lambda p: p.update(record_sha256='0'*64), lambda p: p.update(sample_index=True),
    lambda p: p.update(sample_index=-1), lambda p: p.update(sample_index=2),
    lambda p: p.update(declared_origin='physical_sensor'), lambda p: p.update(channels=[]),
    lambda p: p['channels'][0].update(index=True), lambda p: p['channels'][0].update(index=2),
    lambda p: p['channels'][0].update(index=0),
    lambda p: p['channels'][0]['expected_channel'].update(unit=''),
    lambda p: p['channels'][1]['expected_channel'].update(unit='volts'),
    lambda p: p['channels'][0]['expected_channel'].update(label='guessed'),
    lambda p: p['channels'][0].update(property=''),
    lambda p: p['channels'][0].update(property='fixture.a'),
])
def test_explicit_policy_refusals(tmp_path, change):
    raw, policy = inputs(tmp_path); change(policy)
    with pytest.raises(ValueError): app.project(raw, json.dumps(policy).encode())


@pytest.mark.parametrize('status', ['incomplete', 'lost', 'invalid', 'error'])
def test_noncomplete_refused_even_with_retained_prefix(tmp_path, status):
    raw, policy = inputs(tmp_path); envelope = json.loads(raw)
    envelope['payload'].update(status=status, error='retained uncertainty')
    changed = app._capture.encode_record(envelope['payload'])
    policy['record_sha256'] = app._capture.sha(changed)
    with pytest.raises(ValueError, match='complete'): app.project(changed, json.dumps(policy).encode())


@pytest.mark.parametrize('change', [
    lambda g: g['resources'][2]['results'][0]['data']['measurements'][1].update(value=0.0),
    lambda g: g['resources'][2]['context'].update(source_timestamp=99),
    lambda g: g['resources'][1].update(declared_origin='physical_sensor'),
    lambda g: g['resources'][2]['results'][0]['data']['measurements'][0].update(unit=''),
    lambda g: g.update(future='invented after projection'),
    lambda g: g[app.KEY]['capture'].update(sha256='0'*64),
])
def test_changed_derived_graph_refused(tmp_path, change):
    raw, policy = inputs(tmp_path); graph = app.project(raw, json.dumps(policy).encode()); change(graph)
    with pytest.raises(ValueError): app.revalidate(app.encode(graph))


def test_normal_entry_move_recover_collision_and_late_error_no_output(tmp_path):
    raw, policy = inputs(tmp_path)
    source = tmp_path / 'record.json'; source.write_bytes(raw)
    selected = tmp_path / 'policy.json'; selected.write_text(json.dumps(policy))
    graph = tmp_path / 'graph.json'
    assert app.main(['project', str(source), '--policy', str(selected), '--output', str(graph)]) == 0
    source.unlink(); selected.unlink()
    moved = tmp_path / 'moved.json'; graph.rename(moved)
    recovered = tmp_path / 'recover.json'; table = tmp_path / 'numeric.csv'
    assert app.main(['table', str(moved), '--output', str(table)]) == 0
    assert app.main(['recover-capture', str(moved), '--output', str(recovered)]) == 0
    assert recovered.read_bytes() == raw
    before = table.read_bytes()
    assert app.main(['table', str(moved), '--output', str(table)]) == 1
    assert table.read_bytes() == before
    changed = json.loads(moved.read_bytes()); changed['resources'][2]['context']['sample_index'] = 1
    moved.write_bytes(app.encode(changed))
    refused = tmp_path / 'no.csv'
    assert app.main(['table', str(moved), '--output', str(refused)]) == 1
    assert not refused.exists()


def test_empty_unit_and_absent_remain_distinct(tmp_path):
    raw, policy = inputs(tmp_path); value = json.loads(raw); payload = value['payload']
    original_contract = app._capture.decode(base64.b64decode(payload['contract_snapshot']['data']))
    original_contract['channels'][0]['unit'] = ''
    payload['contract_snapshot'] = app.snapshot(json.dumps(original_contract).encode())
    xml = payload['metadata_snapshot']['xml'].replace('<unit>arbitrary</unit>', '<unit></unit>')
    payload['metadata_snapshot'].update(xml=xml, sha256=app._capture.sha(xml.encode()), byte_count=len(xml.encode()))
    payload['metadata']['channels'][0]['unit'] = ''
    raw = app._capture.encode_record(payload); policy['record_sha256'] = app._capture.sha(raw)
    policy['channels'][1]['expected_channel']['unit'] = ''
    rows = list(csv.DictReader(io.StringIO(app.table(app.encode(app.project(raw, json.dumps(policy).encode()))).decode())))
    assert [r['unit_presence'] for r in rows] == ['absent', 'present']
    assert [r['unit'] for r in rows] == ['', '']
