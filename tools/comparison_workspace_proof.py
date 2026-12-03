"""Normal persistent kit comparison entry, reusable by existing archive gates."""
import json
from pathlib import Path
import shutil


def verify(kit, python, output, run):
    output.mkdir()
    base=[python,'try_kit.py','--comparison','--duration','.1','--output-directory']
    passive=output/'prepared workspace'
    run([*base,passive])
    record=json.loads((passive/'workspace.json').read_bytes())
    assert record['status']=='prepared' and record['simulation_requested'] is False
    assert not (passive/'reports').exists() and not (passive/'analysis').exists()
    assert (passive/'inputs/original.csv').read_bytes()==(kit/'data/synthetic_keller.csv').read_bytes()
    for i,value in enumerate((.26,.8,.26),1):
        assert json.loads((passive/'dossier'/f'plan-{i:03d}.json').read_bytes())['plan']['commands']==[{'channel':0,'intensity':value}]
    before=(passive/'workspace.json').read_bytes()
    run([*base,passive,'--simulate'],expected=2)
    assert (passive/'workspace.json').read_bytes()==before and not (passive/'reports').exists()
    run([python,'try_kit.py','--comparison','--duration','5.1','--output-directory',output/'invalid'],expected=1)
    assert not (output/'invalid').exists()
    run([python,'try_kit.py','--comparison','--output-directory',output/'missing-duration'],expected=2)
    assert not (output/'missing-duration').exists()
    simulated=output/'software workspace'
    run([*base,simulated,'--simulate'])
    record=json.loads((simulated/'workspace.json').read_bytes())
    assert record['status']=='simulated' and record['physical_validation'] is False
    assert record['analysis']=={name:{'status':'partial','measurement_counts':[4,2,0]} for name in ('python','node')}
    for name in ('python','node'):
        report=json.loads((simulated/'reports'/f'{name}.json').read_bytes())
        steps=report['sequence']['steps'] if name=='python' else report['steps']
        assert [s['state'] for s in steps]==['completed']*3
    assert (simulated/'analysis/python/measurements.csv').read_bytes()==(simulated/'analysis/node/measurements.csv').read_bytes()
    moved=output/'moved workspace';shutil.move(simulated,moved)
    run([python,'-I','-m','opensmell','analyze-experiment',moved/'dossier',
         '--report',moved/'reports/node.json','--observations',moved/'inputs/observations.osmell',
         '--bindings',moved/'inputs/associations.csv','--output-directory',output/'moved-analysis'],expected=3)
    assert (moved/'analysis/node/measurements.csv').read_bytes()==(output/'moved-analysis/measurements.csv').read_bytes()
    original=(kit/'data/synthetic_keller.csv').read_bytes()
    try:
        (kit/'data/synthetic_keller.csv').write_bytes(original+b'\n')
        run([*base,output/'changed-source','--simulate'],expected=1)
        assert not (output/'changed-source').exists()
    finally:(kit/'data/synthetic_keller.csv').write_bytes(original)
    result={'result':'passed','physical_validation':False,'normal_entry':'try_kit.py --comparison',
            'passive_no_reports':True,'explicit_software_python_node':True,
            'measurement_counts':[4,2,0],'partial_third_repeat':True,'same_numeric_csv':True,
            'workspace_moved_and_reanalyzed':True,'collision_invalid_changed_source_refused':True}
    (output/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    return result
