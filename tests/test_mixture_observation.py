"""Declared links are separate from unchanged Observation context/results."""
import base64
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

import pytest
from opensmell.cli import main
from opensmell.experimental.mixture import compose_mass_parts, extract_component
from opensmell.experimental.mixture_observation import (
    associate_mixture, inspect_mixture_association, extract_association_source, KEY,
)
from opensmell.experimental.observation_table import observation_table

ROOT = Path(__file__).resolve().parents[1]


def inputs():
    a = (ROOT/'examples/geraniol.osmell').read_bytes(); b = json.loads(a)
    b['odor']['id'] = 'urn:uuid:22222222-2222-4222-8222-222222222222'
    b['unknown'] = 9007199254740993123
    mix = compose_mass_parts([(a, '1.00'), (json.dumps(b).encode(), '3')],
                             odor_id='urn:uuid:11111111-1111-4111-8111-111111111111')
    doc = json.loads((ROOT/'examples/multisource_diphenyl_ether.osmell').read_bytes())
    doc['unknown_source'] = {'integer': 9007199254740993123}
    raw = json.dumps(doc, indent=1).encode()
    oid = next(r['id'] for r in doc['resources'] if r['type'] == 'observation')
    return mix, raw, oid


def associated():
    m, g, oid = inputs()
    return associate_mixture(m, g, observation_id=oid)


def test_original_context_results_unknowns_and_recovery():
    m, g, oid = inputs(); raw = associated(); doc = json.loads(raw)
    assert doc['resources'][:-2] == json.loads(g)['resources']
    view = inspect_mixture_association(raw)
    assert view['observation_id'] == oid and view['physical_validation'] is False
    assert extract_association_source(raw, 'graph') == g
    assert extract_association_source(raw, 'mixture') == m
    assert extract_component(extract_association_source(raw, 'mixture'), 1) == extract_component(m, 1)
    assert associate_mixture(m, g, observation_id=oid) == raw
    recovered = observation_table(extract_association_source(raw, 'graph'))
    assert recovered == observation_table(g)


@pytest.mark.parametrize('change', ['missing', 'stimulus', 'target', 'future-observation', 'nested', 'duplicate-id', 'invalid-json', 'oversize'])
def test_invalid_selected_graph(change):
    m,g,oid = inputs(); doc = json.loads(g); obs = next(r for r in doc['resources'] if r['id']==oid)
    if change == 'missing': oid = 'absent'
    if change == 'stimulus': obs['stimulus']['resource_id'] = 'absent'
    if change == 'target': obs['target'] = {'resource_id':'absent'}
    if change == 'future-observation': obs['type_version'] = '99'
    if change == 'nested': doc = json.loads(associated())
    if change == 'duplicate-id': doc['resources'].append(obs)
    g=json.dumps(doc).encode()
    if change == 'invalid-json': g=b'{"a":1,"a":2}'
    if change == 'oversize': g=b' '*(2*1048576+1)
    with pytest.raises((ValueError,TypeError)): associate_mixture(m,g,observation_id=oid)


@pytest.mark.parametrize('change', ['hash','count','base64','version','selection','link','mixture-id','source-id','parts','projection','removed','header'])
def test_changed_association_refuses_all_recovery(change):
    doc=json.loads(associated());context=doc[KEY];source=context['graph_source']
    if change=='hash': source['sha256']='0'*64
    if change=='count': source['byte_count']=True
    if change=='base64': source['data']+='\n'
    if change=='version': context['version']='99'
    if change=='selection': context['observation_id']='absent'
    if change=='link': doc['resources'][-1]['observation']['resource_id']='absent'
    if change=='mixture-id': doc['resources'][-2]['odor_id']='other'
    if change=='source-id': doc['resources'][-2]['id']='other'
    if change=='projection': doc['resources'][0]['unknown_changed']=1
    if change=='removed': del doc['resources'][0]
    if change=='header': doc['version']='99'
    if change=='parts':
        snap=doc['resources'][-2]['core'];original=json.loads(base64.b64decode(snap['data']))
        original['odor']['representations'][0]['data']['components'][1]['parts']='0'
        raw=json.dumps(original).encode();snap.update(data=base64.b64encode(raw).decode(),sha256=hashlib.sha256(raw).hexdigest(),byte_count=len(raw))
    with pytest.raises((ValueError,TypeError)): extract_association_source(json.dumps(doc).encode(),'graph')


def test_cli_move_collision_and_no_output_on_bad_reference(tmp_path):
    m,g,oid=inputs();mp=tmp_path/'mix';gp=tmp_path/'graph';out=tmp_path/'association'
    mp.write_bytes(m);gp.write_bytes(g)
    args=['associate-mixture','--mixture',str(mp),'--graph',str(gp),'--observation-id',oid,'--output',str(out)]
    assert main(args)==0;original=out.read_bytes();assert main(args)==2;assert out.read_bytes()==original
    out.rename(tmp_path/'moved');mp.unlink();gp.unlink();out=tmp_path/'moved'
    assert main(['inspect-mixture-association',str(out)])==0
    for name,value in [('mixture',m),('graph',g)]:
        dest=tmp_path/name
        assert main(['extract-association-source',str(out),'--source',name,'--output',str(dest)])==0
        assert dest.read_bytes()==value
    bad=json.loads(original);bad['resources'][-1]['mixture']['resource_id']='missing';out.write_text(json.dumps(bad))
    dest=tmp_path/'refused'
    assert main(['extract-association-source',str(out),'--source','graph','--output',str(dest)])==1
    assert not dest.exists()


def test_independent_node_transfer(tmp_path):
    if not shutil.which('node'): pytest.skip('Node required in interoperability CI')
    p=tmp_path/'input';q=tmp_path/'returned';p.write_bytes(associated())
    r=subprocess.run(['node',str(ROOT/'packages/javascript/cli.cjs'),str(p),'--copy',str(q)],capture_output=True,text=True)
    assert r.returncode==3,r.stdout+r.stderr
    assert q.read_bytes()==p.read_bytes()
    assert extract_association_source(q.read_bytes(),'graph')==inputs()[1]
