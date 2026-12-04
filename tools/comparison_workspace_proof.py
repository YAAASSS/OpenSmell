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
    # Caller-owned graph/profile, reversed explicit choices, opaque unknowns and
    # a different channel policy. Runtime must not assume reference values/counts.
    caller_graph=output/'caller.osmell'
    document=json.loads((passive/'inputs/observations.osmell').read_bytes())
    document['org.caller.opaque']={'future':900719925474099312345,'nested':[None,'retain']}
    caller_raw=(json.dumps(document,indent=1)+'\n').encode();caller_graph.write_bytes(caller_raw)
    selected=document['org.opensmell.experimental.perceptual-csv-cohort']['results']
    caller_profile=output/'caller-profile.json'
    policy=json.loads((kit/'profiles/comparison.json').read_bytes())
    policy['capabilities']['channels'][0]['channel']=1;policy['bindings'][0]['channel']=1
    profile_raw=(json.dumps(policy,indent=1)+'\n').encode();caller_profile.write_bytes(profile_raw)
    choices=['--graph',caller_graph,'--profile',caller_profile,
        '--observation',selected[1]['observation_id'],'1','urn:caller:outside:B',
        '--observation',selected[0]['observation_id'],'1','urn:caller:outside:A']
    caller_passive=output/'caller prepared'
    run([*base,caller_passive,*choices])
    assert (caller_passive/'inputs/observations.osmell').read_bytes()==caller_raw
    assert (caller_passive/'inputs/profile.json').read_bytes()==profile_raw
    assert not (caller_passive/'reports').exists()
    caller_software=output/'caller software'
    run([*base,caller_software,*choices,'--simulate'])
    record=json.loads((caller_software/'workspace.json').read_bytes())
    assert record['source_kind']=='caller-supplied historical observations'
    assert record['analysis']=={name:{'status':'partial','measurement_counts':[2,4,0]} for name in ('python','node')}
    assert 'counts4/2/0' not in (caller_software/'README.md').read_text()
    for i,value in enumerate((.8,.26,.8),1):
        assert json.loads((caller_software/'dossier'/f'plan-{i:03d}.json').read_bytes())['plan']['commands']==[{'channel':1,'intensity':value}]
    for name in ('python','node'):
        report=json.loads((caller_software/'reports'/f'{name}.json').read_bytes())
        steps=report['sequence']['steps'] if name=='python' else report['steps']
        assert [s['state'] for s in steps]==['completed']*3
    assert (caller_software/'analysis/python/measurements.csv').read_bytes()==(caller_software/'analysis/node/measurements.csv').read_bytes()
    before_caller=(caller_software/'workspace.json').read_bytes()
    run([*base,caller_software,*choices,'--simulate'],expected=2)
    assert (caller_software/'workspace.json').read_bytes()==before_caller
    run([*base,output/'late-invalid',*choices[:-2],'99',choices[-1],'--simulate'],expected=1)
    assert not (output/'late-invalid').exists()
    run([*base,output/'missing-selection','--graph',caller_graph,'--profile',caller_profile],expected=2)
    assert not (output/'missing-selection').exists()
    caller_graph.unlink();caller_profile.unlink()
    caller_moved=output/'caller moved';shutil.move(caller_software,caller_moved)
    run([python,'-I','-m','opensmell','analyze-experiment',caller_moved/'dossier',
         '--report',caller_moved/'reports/node.json','--observations',caller_moved/'inputs/observations.osmell',
         '--bindings',caller_moved/'inputs/associations.csv','--output-directory',output/'caller-reanalysis'],expected=3)
    assert (caller_moved/'analysis/node/measurements.csv').read_bytes()==(output/'caller-reanalysis/measurements.csv').read_bytes()
    # CLI can use the retained editable inputs for an intentional NEW preparation.
    retained_choices=[str(x) for x in choices]
    retained_choices[1]=str(caller_moved/'inputs/observations.osmell')
    retained_choices[3]=str(caller_moved/'inputs/profile.json')
    run([*base,output/'caller-reprepared',*retained_choices])
    assert (output/'caller-reprepared/inputs/observations.osmell').read_bytes()==caller_raw
    # Caller-provided prepared CSV: different values, multiline note and source
    # declaration unknowns. Import is explicit, never chosen by dialect guessing.
    csv_path=output/'caller prepared.csv'
    csv_raw=(kit/'data/synthetic_keller.csv').read_bytes().replace(b'26,0,89',b'17,0,89').replace(b'80,20',b'63,20').replace(b'Synthetic second presentation; no averaging',b'"Caller note with comma, quote"" and\nlogical newline"')
    csv_path.write_bytes(csv_raw)
    source_path=output/'caller declaration.json'
    declaration=json.loads((kit/'data/synthetic_keller_source.json').read_bytes())
    declaration['org.caller.future']={'integer':900719925474099312345,'note':'retain'}
    source_raw=(json.dumps(declaration,indent=3)+'\n').encode();source_path.write_bytes(source_raw)
    csv_choices=['--csv',csv_path,'--source',source_path,'--profile',caller_moved/'inputs/profile.json',
        '--csv-selection','2','1','urn:caller:csv:B','--csv-selection','1','1','urn:caller:csv:A']
    csv_passive=output/'CSV prepared'
    run([*base,csv_passive,*csv_choices])
    assert not (csv_passive/'reports').exists()
    assert (csv_passive/'inputs/original.csv').read_bytes()==csv_raw
    assert (csv_passive/'inputs/source.json').read_bytes()==source_raw
    run([*base,output/'CSV refused',*csv_choices[:-3],'4','1','urn:caller:csv:refused','--simulate'],expected=1)
    assert not (output/'CSV refused').exists()
    run([*base,output/'CSV mixed',*csv_choices,'--graph',csv_passive/'inputs/observations.osmell'],expected=2)
    assert not (output/'CSV mixed').exists()
    run([*base,output/'CSV missing','--csv',csv_path,'--source',source_path],expected=2)
    assert not (output/'CSV missing').exists()
    csv_software=output/'CSV software'
    run([*base,csv_software,*csv_choices,'--simulate'])
    csv_record=json.loads((csv_software/'workspace.json').read_bytes())
    assert csv_record['input_mode']=='prepared_csv'
    assert [s['data_record'] for s in csv_record['csv_selections']]==[2,1]
    assert csv_record['analysis']=={n:{'status':'partial','measurement_counts':[2,4,0]} for n in ('python','node')}
    for i,value in enumerate((.63,.17,.63),1):
        assert json.loads((csv_software/'dossier'/f'plan-{i:03d}.json').read_bytes())['plan']['commands']==[{'channel':1,'intensity':value}]
    assert (csv_software/'analysis/python/measurements.csv').read_bytes()==(csv_software/'analysis/node/measurements.csv').read_bytes()
    for name in ('python','node'):
        report=json.loads((csv_software/'reports'/f'{name}.json').read_bytes())
        steps=report['sequence']['steps'] if name=='python' else report['steps']
        assert [s['state'] for s in steps]==['completed']*3
    before_csv=(csv_software/'workspace.json').read_bytes()
    run([*base,csv_software,*csv_choices,'--simulate'],expected=2)
    assert (csv_software/'workspace.json').read_bytes()==before_csv
    csv_path.unlink();source_path.unlink()
    csv_moved=output/'CSV moved';shutil.move(csv_software,csv_moved)
    run([python,'-I','-m','opensmell','extract-keller-source',csv_moved/'inputs/observations.osmell',
         '--output',output/'recovered-original.csv'])
    assert (output/'recovered-original.csv').read_bytes()==csv_raw
    run([python,'-I','-m','opensmell','analyze-experiment',csv_moved/'dossier',
         '--report',csv_moved/'reports/node.json','--observations',csv_moved/'inputs/observations.osmell',
         '--bindings',csv_moved/'inputs/associations.csv','--output-directory',output/'CSV reanalysis'],expected=3)
    assert (csv_moved/'analysis/node/measurements.csv').read_bytes()==(output/'CSV reanalysis/measurements.csv').read_bytes()
    retained_csv=[str(x) for x in csv_choices]
    retained_csv[1]=str(csv_moved/'inputs/original.csv');retained_csv[3]=str(csv_moved/'inputs/source.json')
    retained_csv[5]=str(csv_moved/'inputs/profile.json')
    # Editing retained source does not mutate prepared plans: explicit reimport
    # into NEW output is the only way to change this normal-entry composition.
    (csv_moved/'inputs/original.csv').write_bytes(csv_raw.replace(b'63,20',b'62,20'))
    run([*base,output/'CSV reimported',*retained_csv])
    assert json.loads((output/'CSV reimported/dossier/plan-001.json').read_bytes())['plan']['commands']==[{'channel':1,'intensity':.62}]
    assert json.loads((csv_moved/'dossier/plan-001.json').read_bytes())['plan']['commands']==[{'channel':1,'intensity':.63}]
    original=(kit/'data/synthetic_keller.csv').read_bytes()
    try:
        (kit/'data/synthetic_keller.csv').write_bytes(original+b'\n')
        run([*base,output/'changed-source','--simulate'],expected=1)
        assert not (output/'changed-source').exists()
    finally:(kit/'data/synthetic_keller.csv').write_bytes(original)
    result={'result':'passed','physical_validation':False,'normal_entry':'try_kit.py --comparison',
            'passive_no_reports':True,'explicit_software_python_node':True,
            'measurement_counts':[4,2,0],'partial_third_repeat':True,'same_numeric_csv':True,
            'caller':{'plans_CH1':[.8,.26,.8],'measurement_counts':[2,4,0],
                      'exact_graph_profile_and_unknowns_retained':True,'same_numeric_csv':True,
                      'moved_removed_originals_reanalyzed_reprepared':True,'late_invalid_refused':True},
            'caller_csv':{'CH1':[.63,.17,.63],'measurement_counts':[2,4,0],
                          'exact_whole_csv_declaration_unknowns':True,'same_numeric_csv':True,
                          'moved_removed_originals_recovered_reanalyzed':True,'explicit_changed_csv_reimport':True,
                          'refused_mixed_missing_collision_no_output':True},
            'workspace_moved_and_reanalyzed':True,'collision_invalid_changed_source_refused':True}
    (output/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    return result
