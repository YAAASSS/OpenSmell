"""Independent Node inference API and source-bound normal CLI, no sklearn required."""
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import pytest
from opensmell.experimental.gas_sensor import FEATURES
from test_sensor_baseline import synthetic, baseline

ROOT=Path(__file__).resolve().parents[1]
APP=ROOT/'examples/sensor_analysis/predict.cjs'
NODE=shutil.which('node')
pytestmark=pytest.mark.skipif(not NODE,reason='Node22+ required')


def encoded(value):return (json.dumps(value,ensure_ascii=True,allow_nan=False)+'\n').encode()


def reference_model():
    z=4/(17**.5)
    return {'algorithm':'StandardScaler -> NearestCentroid','metric':'euclidean','priors':'uniform','shrink_threshold':None,
        'fit_partition':'train','standardization':'training mean and population variance (ddof0); constant scale1',
        'feature_indices':list(range(1,129)), 'feature_order':[{'sensor':i//8+1,'feature':FEATURES[i%8]} for i in range(128)],
        'feature_units':'unspecified; no unit conversion or calibration','concentration_used_as_feature':False,
        'mean':[6.,6.]+[0.]*126,'variance':[17.,17.]+[0.]*126,'scale':[17**.5,17**.5]+[1.]*126,
        'classes':['1','2'],'centroids_standardized':[[-z,-z]+[0.]*126,[z,z]+[0.]*126]}


@pytest.fixture
def retained(tmp_path):
    caller=tmp_path/'caller';synthetic.prepare(caller)
    raw={n:(caller/n).read_bytes() for n in ('train.osmell','train.csv','test.osmell','test.csv')}
    train,test,_=baseline.checked_inputs(*raw.values())
    model=reference_model()
    def selection(rows):return [{k:v for k,v in r.items() if k!='values'} for r in rows]
    # Authored model/reference fixture, not an alleged sklearn training run.
    report={'format':'org.opensmell.example.sensor-baseline','version':'0.1','status':'complete','experimental':True,'physical_validation':False,
            'selection':{'train':selection(train),'test':selection(test)},'unknown':{'odd':900719925474099312345},
            'test_fixture':'Authored model and expected outputs; no sklearn training in this unit fixture'}
    predictions='observation_id,batch,source_row,source_line_sha256,true_class_token,predicted_class_token\n'
    for r in test:predictions+=f"{r['observation_id']},{r['batch']},{r['source_row']},{r['source_line_sha256']},{r['class_token']},{r['class_token']}\n"
    payloads={**{'inputs/'+n:v for n,v in raw.items()},'model.json':encoded(model),'predictions.csv':predictions.encode(),
              'baseline.py':b"raise RuntimeError('retained code must never execute')\n"}
    report['files']={n:{'sha256':hashlib.sha256(v).hexdigest(),'byte_count':len(v)} for n,v in payloads.items()}
    directory=tmp_path/'baseline'
    for n,v in {**payloads,'report.json':encoded(report),'status.json':b'{"status":"complete"}\n'}.items():
        p=directory/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
    return directory


def node_api(model,values):
    program="const fs=require('node:fs');const a=require(process.argv[1]);const x=JSON.parse(fs.readFileSync(0,'utf8'));try{console.log(JSON.stringify(a.predict(Buffer.from(JSON.stringify(x.model)),x.values)));}catch(e){console.error(e.message);process.exitCode=1;}"
    return subprocess.run([NODE,'-e',program,str(APP)],input=json.dumps({'model':model,'values':values}),capture_output=True,text=True)


def test_api_new_ordered_vectors_zero_constant_exact_tie_and_no_alias():
    m=reference_model();values=[6.,6.]+[0.]*126
    result=node_api(m,values);assert result.returncode==0,result.stderr
    p=json.loads(result.stdout);assert p['predicted_class_token']=='1' and p['tied_class_tokens']==['1','2']
    assert p['squared_distances'][0]==p['squared_distances'][1]
    assert json.loads(node_api(m,[10.,10.]+[0.]*126).stdout)['predicted_class_token']=='2'
    assert json.loads(node_api(m,[-0.,-0.]+[7.]*126).stdout)['predicted_class_token']=='1'
    assert m==reference_model() and values==[6.,6.]+[0.]*126


@pytest.mark.parametrize('change',[
    lambda m:m.update(metric='manhattan'),lambda m:m.update(priors='empirical'),lambda m:m.update(fit_partition='test'),
    lambda m:m['feature_indices'].reverse(),lambda m:m['feature_order'][0].update(sensor=2),
    lambda m:m['feature_order'][0].update(feature='invented'),lambda m:m['mean'].pop(),
    lambda m:m['scale'].__setitem__(0,0),lambda m:m['variance'].__setitem__(0,-1),
    lambda m:m['scale'].__setitem__(2,2),lambda m:m.update(classes=['1','1']),lambda m:m['centroids_standardized'].pop(),
])
def test_api_refuses_unsupported_policies_shapes_and_order(change):
    model=reference_model();change(model)
    assert node_api(model,[0.]*128).returncode==1


@pytest.mark.parametrize('values',[[0.]*127,[True]+[0.]*127,['0']+[0.]*127,[1e308]+[0.]*127])
def test_api_refuses_invalid_or_overflowed_vector(values):
    assert node_api(reference_model(),values).returncode==1


def run(directory,out):return subprocess.run([NODE,str(APP),str(directory),'--output-directory',str(out)],capture_output=True,text=True)


def rehash(directory,name):
    p=directory/name;report=json.loads((directory/'report.json').read_bytes())
    report['files'][name]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'byte_count':p.stat().st_size}
    (directory/'report.json').write_bytes(encoded(report))


def test_normal_node_only_no_child_retains_unknown_bytes_moves_and_repeats(retained,tmp_path):
    guard=tmp_path/'no-child.cjs';guard.write_text("const c=require('node:child_process');for(const k of ['spawn','spawnSync','exec','execSync','execFile','execFileSync','fork'])c[k]=()=>{throw Error('No child allowed')};")
    out=tmp_path/'predictions'
    r=subprocess.run([NODE,'--require',str(guard),str(APP),str(retained),'--output-directory',str(out)],capture_output=True,text=True,env={'PATH':''})
    assert r.returncode==0,r.stderr
    report=json.loads((out/'predictions.json').read_bytes())
    assert report['matches_python'] and [p['predicted_class_token'] for p in report['predictions']]==['1','2']
    for name in ['report.json','status.json','model.json','baseline.py','inputs/train.osmell','inputs/train.csv','inputs/test.osmell','inputs/test.csv','predictions.csv']:
        assert (out/'source'/name).read_bytes()==(retained/name).read_bytes()
    assert b'900719925474099312345' in (out/'source/report.json').read_bytes()
    moved=tmp_path/'moved';out.rename(moved);shutil.rmtree(retained)
    again=tmp_path/'again';assert run(moved/'source',again).returncode==0
    assert (again/'predictions.json').read_bytes()==(moved/'predictions.json').read_bytes()
    assert (again/'predictions.csv').read_bytes()==(moved/'predictions.csv').read_bytes()
    before=(again/'predictions.json').read_bytes();assert run(moved/'source',again).returncode==1
    assert (again/'predictions.json').read_bytes()==before


@pytest.mark.parametrize('changed',['model.json','inputs/test.csv','inputs/train.osmell','baseline.py','predictions.csv'])
def test_changed_retained_bytes_refuse_before_output(retained,tmp_path,changed):
    p=retained/changed;p.write_bytes(p.read_bytes()+b'changed')
    out=tmp_path/'no-output';assert run(retained,out).returncode==1;assert not out.exists()


@pytest.mark.parametrize('changed',['order','late_csv','graph_projection','selection','partial','duplicate_json'])
def test_rehashed_inconsistent_known_inputs_refuse(retained,tmp_path,changed):
    if changed=='order':
        m=json.loads((retained/'model.json').read_bytes());m['feature_order'].reverse();(retained/'model.json').write_bytes(encoded(m));rehash(retained,'model.json')
    if changed=='late_csv':
        p=retained/'inputs/test.csv';rows=p.read_text().splitlines();rows[-1]=rows[-1].replace(',128,16,',',127,16,');p.write_text('\n'.join(rows)+'\n');rehash(retained,'inputs/test.csv')
    if changed=='graph_projection':
        p=retained/'inputs/test.osmell';g=json.loads(p.read_bytes());o=next(r for r in g['resources'] if r['type']=='observation');o['results'][0]['data']['sensors'][0]['features']['delta_r']=99;p.write_bytes(encoded(g));rehash(retained,'inputs/test.osmell')
    if changed=='selection':
        p=retained/'report.json';r=json.loads(p.read_bytes());r['selection']['test'][1]['source_row']=999;p.write_bytes(encoded(r))
    if changed=='partial':(retained/'status.json').write_text('{"status":"incomplete"}')
    if changed=='duplicate_json':
        p=retained/'model.json';p.write_bytes(p.read_bytes().replace(b'{',b'{"metric":"euclidean",',1));rehash(retained,'model.json')
    out=tmp_path/'no-output';r=run(retained,out);assert r.returncode==1,r.stdout;assert not out.exists()


def test_valid_different_parameters_retain_prediction_disagreement(retained,tmp_path):
    p=retained/'model.json';m=json.loads(p.read_bytes());m['centroids_standardized'].reverse();p.write_bytes(encoded(m));rehash(retained,'model.json')
    out=tmp_path/'mismatch';r=run(retained,out);assert r.returncode==3,r.stderr
    report=json.loads((out/'predictions.json').read_bytes());assert not report['matches_python']
    assert all(not p['matches_python'] for p in report['predictions'])
