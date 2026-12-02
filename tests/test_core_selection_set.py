"""Multiple explicit quantitative sources reuse ordinary planning/dossier boundaries."""
import base64
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import pytest
from opensmell.experimental.core_planning import project_core_selections, validate_core_projection, SELECTIONS_KEY
from opensmell.experimental.observation_core import export_observation_core, extract_observation_source
from opensmell.experimental.perceptual_cohort import import_keller_cohort
from opensmell.experimental.experiment import prepare_experiment, prepare_experiment_profiles
from opensmell.experimental.experiment_run import load_prepared_experiment
from opensmell.experimental.frame_export import encode_plan_frame

ROOT=Path(__file__).resolve().parents[1]

def encoded(value):return (json.dumps(value,ensure_ascii=True,allow_nan=False,indent=2)+'\n').encode()

@pytest.fixture
def inputs():
    graph=import_keller_cohort((ROOT/'examples/synthetic_keller.csv').read_bytes(),rows=[1,2],
                              source=json.loads((ROOT/'examples/synthetic_keller_source.json').read_bytes()))
    graph=json.loads(graph)
    graph['future']={'odd':2**70+1,'uninterpreted':[None,True]}
    raw=encoded(graph);rows=graph['org.opensmell.experimental.perceptual-csv-cohort']['results']
    cores=[export_observation_core(raw,observation_id=row['observation_id'],result_index=1,odor_id='urn:caller:selection:'+str(i)) for i,row in enumerate(rows)]
    profile=json.loads((ROOT/'hardware/esp32/dry_load_quantitative_profile.json').read_bytes())
    profile['org.opensmell.experimental.core-perceptual-policy']['measurements'][0]['scale']['max']=100
    return raw,cores,profile


def table(ids):
    return ('trial_id,resource_id,duration,note\nfirst,'+ids[0]+',.1,sourceA\nsecond,'+ids[1]+',.1,sourceB\nthird,'+ids[0]+',.1,explicit-repeat\n').encode()


@pytest.mark.parametrize('per_trial',[False,True])
def test_two_actual_observations_retain_sources_and_use_normal_dossier(inputs,tmp_path,per_trial):
    original,cores,profile=inputs
    graph,ids=project_core_selections([(core,0) for core in cores]);assert ids[0]!=ids[1]
    validate_core_projection(graph)
    for selection,core in zip(graph[SELECTIONS_KEY]['selections'],cores):
        assert base64.b64decode(selection['source']['data'])==core
        assert extract_observation_source(core)==original
    if per_trial:
        profiles={'format':'org.opensmell.experimental.trial-profiles','version':'0.1','profiles':{k:deepcopy(profile) for k in ('first','second','third')}}
        prepare_experiment_profiles(table(ids),encoded(graph),encoded(profiles),tmp_path/'dossier')
    else:prepare_experiment(table(ids),encoded(graph),encoded(profile),tmp_path/'dossier')
    plans,context=load_prepared_experiment(tmp_path/'dossier')
    assert [json.loads(p)['plan']['commands'] for p in plans]==[[{'channel':0,'intensity':x}] for x in (.26,.8,.26)]
    for plan in plans:
        assert json.loads(encode_plan_frame(plan,encoded(profile['capabilities']))['frame']['line'])['commands']==json.loads(plan)['plan']['commands']


@pytest.mark.parametrize('change',['value','hash','count','index','extra','missing','reorder','duplicate','version','ambiguous','unknown_resource'])
def test_entire_projection_revalidated_even_when_first_trial_selected(inputs,tmp_path,change):
    _,cores,profile=inputs;graph,ids=project_core_selections([(c,0) for c in cores]);s=graph[SELECTIONS_KEY]
    if change=='value':graph['resources'][1]['data']['measurements'][0]['value']=99
    if change=='hash':s['selections'][1]['source']['sha256']='0'*64
    if change=='count':s['selections'][1]['source']['byte_count']+=1
    if change=='index':s['selections'][1]['representation_index']=True
    if change=='extra':s['future']='not a recomputed projection'
    if change=='missing':s['selections'].pop()
    if change=='reorder':graph['resources'].reverse()
    if change=='duplicate':s['selections'][1]=deepcopy(s['selections'][0])
    if change=='version':s['version']='9'
    if change=='ambiguous':graph['org.opensmell.experimental.core-perceptual-selection']=deepcopy(s['selections'][0])
    if change=='unknown_resource':graph['resources'].append({'id':'unretained','type':'future'})
    with pytest.raises((ValueError,TypeError)):
        prepare_experiment(table(ids),encoded(graph),encoded(profile),tmp_path/'bad')
    assert not (tmp_path/'bad').exists()


@pytest.mark.parametrize('bad',[[],[(b'{}',0)],[(b'{}',False)],[(b'{}','0')],[(b'{}',0)]*17,[b'{}'],[(b' '*(4*1048576+1),0)]])
def test_count_type_and_source_bounds(bad):
    with pytest.raises((ValueError,TypeError,KeyError)):
        project_core_selections(bad)


def test_duplicate_semantic_and_aggregate_sources_refuse(inputs):
    _,cores,_=inputs
    with pytest.raises(ValueError,match='Duplicate'):project_core_selections([(cores[0],0)]*2)
    semantic=(ROOT/'examples/core_semantic_only.osmell').read_bytes()
    with pytest.raises(ValueError,match='quantitative'):project_core_selections([(semantic,0)])
    core=json.loads(cores[0]);core.pop('org.opensmell.experimental.observation-core-export')
    core['padding']='x'*(2200000);large=encoded(core)
    with pytest.raises(ValueError,match='Combined'):project_core_selections([(large,0),(large,0)])


def test_normal_installed_cli_shape_collision_and_invalid_last_selection(inputs,tmp_path):
    _,cores,_=inputs
    files=[tmp_path/'a.osmell',tmp_path/'b.osmell']
    for f,raw in zip(files,cores):f.write_bytes(raw)
    out=tmp_path/'set.osmell'
    cmd=[sys.executable,'-m','opensmell','combine-core-selections','--selection',str(files[0]),'0','--selection',str(files[1]),'0','--output',str(out)]
    r=subprocess.run(cmd,capture_output=True);assert r.returncode==0,r.stderr
    before=out.read_bytes();validate_core_projection(json.loads(before))
    assert subprocess.run(cmd,capture_output=True).returncode==2 and out.read_bytes()==before
    cmd[-1]=str(tmp_path/'bad');cmd[cmd.index(str(files[1]))+1]='99'
    assert subprocess.run(cmd,capture_output=True).returncode==1 and not (tmp_path/'bad').exists()
