"""Authored mixtures: source preservation and refusal, no blend measurements."""
import base64
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest
from opensmell.cli import main
from opensmell.experimental.mixture import compose_mass_parts, inspect_mass_parts, extract_component

ROOT = Path(__file__).resolve().parents[1]
MID = 'urn:uuid:11111111-1111-4111-8111-111111111111'


def sources():
    a = (ROOT / 'examples/geraniol.osmell').read_bytes()
    b = json.loads(a)
    b['odor']['id'] = 'urn:uuid:22222222-2222-4222-8222-222222222222'
    b['future'] = {'integer': 9007199254740993123, 'opaque': 'retained'}
    return a, (json.dumps(b, indent=1) + '\n').encode()


def mixture():
    a, b = sources()
    return compose_mass_parts([(a, '1.00'), (b, '3')], odor_id=MID)


def test_exact_sources_and_parts():
    raw = mixture()
    view = inspect_mass_parts(raw)
    assert [c['parts'] for c in view['components']] == ['1.00', '3']
    assert not view['physical_validation']
    assert [extract_component(raw, i) for i in range(2)] == list(sources())


@pytest.mark.parametrize('parts', ['0', '0.00', '-1', '+1', '1e2', '01', '', 'NaN', '1.0000000000001', '1000000000000', 1, None])
def test_invalid_parts(parts):
    a, b = sources()
    with pytest.raises(ValueError):
        compose_mass_parts([(a, parts), (b, '1')], odor_id=MID)


@pytest.mark.parametrize('change', ['hash', 'count', 'id', 'basis', 'duplicate', 'parts', 'base64', 'nested'])
def test_whole_revalidation(change):
    doc = json.loads(mixture()); data = doc['odor']['representations'][0]['data']; c = data['components']
    if change == 'hash': c[1]['source']['sha256'] = '0' * 64
    if change == 'count': c[1]['source']['byte_count'] = True
    if change == 'id': c[1]['odor_id'] = MID
    if change == 'basis': data['basis'] = 'volume-fraction'
    if change == 'duplicate': c[1] = c[0]
    if change == 'parts': c[1]['parts'] = '0'
    if change == 'base64': c[1]['source']['data'] += '\n'
    if change == 'nested':
        a, b = sources()
        with pytest.raises(ValueError): compose_mass_parts([(mixture(), '1'), (b, '2')], odor_id='urn:uuid:33333333-3333-4333-8333-333333333333')
        return
    raw = json.dumps(doc).encode()
    with pytest.raises(ValueError): extract_component(raw, 0)  # late bad entry blocks all recovery


def test_bounds_ids_duplicate_json():
    a, b = sources()
    for comp, mid in [([(a, '1')], MID), ([(a, '1'), (a, '2')], MID), ([(a, '1'), (b, '2')], 'bad'), ([(a, '1'), (b, '2')], json.loads(a)['odor']['id']), ([(a + b' ' * 131072, '1'), (b, '2')], MID)]:
        with pytest.raises(ValueError): compose_mass_parts(comp, odor_id=mid)
    with pytest.raises(ValueError): inspect_mass_parts(mixture().replace(b'"basis":', b'"basis":"x","basis":'))
    with pytest.raises(ValueError): extract_component(mixture(), -1)


def test_cli_move_collision_and_late_error(tmp_path, capsys):
    a, b = sources(); p = tmp_path / 'a'; q = tmp_path / 'b'; out = tmp_path / 'mix.osmell'
    p.write_bytes(a); q.write_bytes(b)
    args = ['compose-mixture', '--component', str(p), '1.00', '--component', str(q), '3', '--odor-id', MID, '--output', str(out)]
    assert main(args) == 0
    before = out.read_bytes()
    assert main(args) == 2
    assert out.read_bytes() == before
    p.unlink(); q.unlink()
    moved = tmp_path / 'moved'; out.rename(moved)
    assert main(['inspect-mixture', str(moved)]) == 0
    assert main(['extract-mixture-component', str(moved), '--index', '1', '--output', str(q)]) == 0
    assert q.read_bytes() == b
    bad = tmp_path / 'bad'; bad.write_bytes(before.replace(b'"parts": "3"', b'"parts": "0"'))
    assert main(['extract-mixture-component', str(bad), '--index', '0', '--output', str(p)]) == 1
    assert not p.exists()


def test_independent_node_opaque_transfer(tmp_path):
    if not shutil.which('node'): pytest.skip('Node unavailable; interoperability CI has Node')
    src = tmp_path / 'mixture.osmell'; dest = tmp_path / 'returned.osmell'
    src.write_bytes(mixture())
    result = subprocess.run(['node', str(ROOT/'packages/javascript/cli.cjs'), '--core', str(src), '--copy', str(dest)], capture_output=True, text=True)
    assert result.returncode == 3, result.stdout + result.stderr  # unknown scheme explicitly partial
    assert dest.read_bytes() == src.read_bytes()
    assert extract_component(dest.read_bytes(), 1) == sources()[1]
