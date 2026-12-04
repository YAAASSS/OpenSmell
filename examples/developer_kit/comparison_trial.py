"""Persistent explicit comparison workspace; optional explicitly chosen software IO."""
import csv
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile


def execute(args, root, manifest):
    from opensmell.experimental.perceptual_cohort import import_keller_cohort, COHORT_KEY, MAX_CSV_BYTES
    from opensmell.experimental.perceptual_import import MAX_SOURCE_BYTES
    from opensmell.experimental.observation_core import MAX_GRAPH_BYTES
    from prepare_comparison import comparison_inputs
    from opensmell.experimental.experiment import prepare_experiment

    output = Path(args.output_directory).absolute()
    if output.exists() or output.is_symlink():
        raise FileExistsError('Comparison workspace already exists')
    node = None
    if args.simulate:
        node = shutil.which('node')
        if not node or not (root/'node_modules/@opensmell/graph-reader/experiment-cli.cjs').is_file() or not (root/'node_modules/@opensmell/lifecycle-client/index.cjs').is_file():
            raise ValueError('Simulation requires Node and both locally installed npm SDKs')
    csv_caller = getattr(args, 'csv', None) is not None
    caller = csv_caller or getattr(args, 'graph', None) is not None
    csv_selections = None
    if csv_caller:
        if (getattr(args, 'source', None) is None or getattr(args, 'profile', None) is None
                or getattr(args, 'csv_selection', None) is None or len(args.csv_selection)!=2):
            raise ValueError('CSV comparison requires source, profile and two explicit record/result/odor selections')
        csv_selections=[{'data_record':int(row),'result_index':int(index),'odor_id':odor}
                        for row,index,odor in args.csv_selection]
        with args.csv.open('rb') as f: source_csv=f.read(MAX_CSV_BYTES+1)
        with args.source.open('rb') as f: source_raw=f.read(MAX_SOURCE_BYTES+1)
        if len(source_raw)>MAX_SOURCE_BYTES:raise ValueError('Source declaration exceeds1MiB')
        with args.profile.open('rb') as f: profile=f.read(1048577)
        observed=import_keller_cohort(source_csv,rows=[s['data_record'] for s in csv_selections],source=json.loads(source_raw))
        selected=json.loads(observed)[COHORT_KEY]['results']
        for row in selected:
            if row['status']!='accepted':
                raise ValueError('Comparison CSV record '+str(row['data_record'])+' refused: '+row['error'])
        selections=[(row['observation_id'],choice['result_index'],choice['odor_id'])
                    for row,choice in zip(selected,csv_selections)]
        originals={'original.csv':source_csv,'source.json':source_raw}
    elif caller:
        if getattr(args, 'profile', None) is None or getattr(args, 'observation', None) is None:
            raise ValueError('Caller comparison requires graph, profile and two explicit selections')
        with args.graph.open('rb') as f: observed=f.read(MAX_GRAPH_BYTES+1)
        with args.profile.open('rb') as f: profile=f.read(1048577)
        selections=args.observation
        originals={}
    else:
        source_csv = (root/'data/synthetic_keller.csv').read_bytes()
        source_raw = (root/'data/synthetic_keller_source.json').read_bytes()
        profile = (root/'profiles/comparison.json').read_bytes()
        observed = import_keller_cohort(source_csv, rows=[1, 2], source=json.loads(source_raw))
        selected = json.loads(observed)['org.opensmell.experimental.perceptual-csv-cohort']['results']
        selections=[(row['observation_id'],1,'urn:caller:kit-comparison:'+str(i)) for i,row in enumerate(selected)]
        originals={'original.csv':source_csv,'source.json':source_raw}
    graph_raw, table_raw, ids = comparison_inputs(observed, selections, args.duration)
    bindings=io.StringIO(newline='');w=csv.writer(bindings)
    w.writerow(['trial_id','observation_id','caller_note'])
    for trial, selection in zip(('first','second'),selections):
        w.writerow([trial,selection[0],'Explicit historical association, not an outcome of this run'])
    binding_raw=bindings.getvalue().encode()
    # Normal compiler validates every duration/source/profile/plan before output
    # reservation or optional simulator creation. No caller executable in data.
    with tempfile.TemporaryDirectory(prefix='opensmell-kit-comparison-') as tmp:
        prepared=Path(tmp)/'dossier'
        prepare_experiment(table_raw,graph_raw,profile,prepared)
        output.mkdir(parents=True,exist_ok=False)
        result={'status':'incomplete','experimental':True,'physical_validation':False,
                'source_kind':'caller-supplied prepared quantitative CSV' if csv_caller else 'caller-supplied historical observations' if caller else 'declared synthetic historical data',
                'input_mode':'prepared_csv' if csv_caller else 'graph' if caller else 'reference',
                'selections':[{'observation_id':oid,'result_index':int(index),'odor_id':odor} for oid,index,odor in selections],'kit_source':manifest['source'],
                'kit_manifest_sha256':hashlib.sha256((root/'manifest.json').read_bytes()).hexdigest(),
                'trial_order':['first','second','third'],'simulation_requested':args.simulate,
                'limits':['No new measurement is inferred from a repeated/completed command.',
                          'Explicit caller profile; no inferred units, identity, calibration or physical validation.' if caller else 'Illustrative rating0..100 to CH0 mapping; no calibration or physical validation.',
                          'Trusted fixed software endpoints only; checkpoint writes are best effort, no automatic retry/resume.']}
        if csv_selections is not None:result['csv_selections']=csv_selections
        def save():
            (output/'workspace.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
        save()
        try:
            shutil.copytree(prepared,output/'dossier')
            inputs=output/'inputs';inputs.mkdir()
            for name,raw in {**originals,'observations.osmell':observed,
                             'composed.osmell':graph_raw,'profile.json':profile,'trials.csv':table_raw,
                             'associations.csv':binding_raw}.items():
                (inputs/name).write_bytes(raw)
            intro = ('# Explicit caller quantitative comparison\n\nThis workspace retains the exact caller graph and profile with two explicitly\nselected historical Observations/results and caller-owned odor IDs. A/B/A plans\nuse the supplied unit/scale policy; no reference values or counts are assumed.\n' if caller else '# Explicit synthetic quantitative comparison\n\nThis workspace retains two historical synthetic Observations and A/B/A plans.\nThe profile explicitly maps flower rating0..100 to CH0:0.26/0.80/0.26.\n')
            expected = ('Counts depend on supplied observations; third trial is unassociated.\n' if caller else 'The expected analysis is partial: numeric counts4/2/0, third trial unassociated.\n')
            csv_help = ('''\nThe exact whole caller CSV (including unselected/refused records) and source\ndeclaration are inputs/original.csv and inputs/source.json. This is not a redacted\nexport. workspace.json csv_selections records the two one-based logical records,\nzero-based result indices and caller-owned odor IDs. No result or ID is guessed.\nTo reimport CSV/declaration changes, explicitly choose those records/results again\nwith the installed kit and a NEW workspace (replace all placeholders):\n\n    python /path/to/kit/try_kit.py --comparison --csv inputs/original.csv --source inputs/source.json --profile inputs/profile.json --csv-selection RECORD_A RESULT_INDEX_A ODOR_A --csv-selection RECORD_B RESULT_INDEX_B ODOR_B --duration SECONDS --output-directory new-csv-workspace\n\nImport remains the bounded prepared quantitative contract, not arbitrary CSV or\nExcel. A selected refusal aborts preparation; an accepted unmeasured Observation\ncan still fail the explicit result/mapping choice. Missing is never filled with0.\n''' if csv_caller else '')
            (output/'README.md').write_text(intro+csv_help+'''Other supplied results remain observations, not extra commands. The third command
repeat has no new Observation. No hardware, calibrated odor or measured outcome
is established by this workspace or its optional software run.

inputs/ retains the exact editable supplied graph/profile (and original CSV/
declaration in CSV/reference mode), explicit trial choices and one-use associations. dossier/ is a fixed prepared
snapshot: do not edit it in place. After changing inputs, prepare a NEW dossier:

    opensmell prepare-experiment inputs/trials.csv --graph inputs/composed.osmell --profile inputs/profile.json --output-directory new-dossier

For original graph/result changes, explicitly recompose using the normal kit
entry from this directory (replace placeholders using workspace.json selections,
and use the actual kit path; scripts are not copied into this workspace):

    python /path/to/kit/try_kit.py --comparison --graph inputs/observations.osmell --profile inputs/profile.json --observation OBSERVATION_A RESULT_INDEX_A ODOR_A --observation OBSERVATION_B RESULT_INDEX_B ODOR_B --duration SECONDS --output-directory new-workspace

Changing inputs/observations.osmell alone does not update inputs/composed.osmell
or dossier/. Reimport CSV changes first as in COMPARISON.md. Do not infer IDs,
units or missing values. Analysis uses all results of the associated historical
Observation; the plan uses only the explicitly selected result.

With --simulate, reports/ retains distinct Python and Node application receipts
and analysis/python plus analysis/node contain the passive JSON/CSV outputs.
Without --simulate no endpoint, Node interpreter or analysis is started.
'''+expected+'''This describes supplied historical results, not new measurements or a failed run.
Python/Node analyses are two views of the same data; do not combine them as
independent measured samples.
From this directory, reanalyze a retained receipt into another NEW directory:

    opensmell analyze-experiment dossier --report reports/node.json --observations inputs/observations.osmell --bindings inputs/associations.csv --output-directory new-analysis

A whole workspace may move; local kit executables are not copied into it. Receipt
snapshots and source provenance stay retained. Repeating the kit command requires
a NEW output directory and intentionally starts new software trials when selected.
A failed run leaves incomplete plus the available evidence. Inspect it; there is
no automatic overwrite, reconnect or resume. Follow the kit's COMPARISON.md and
TRIAL_ANALYSIS.md for Stop/unknown states and caller associations. Human electrical
and olfactory evidence remains separate and unobserved.
''',encoding='utf-8')
            result['status']='prepared'
            if args.simulate:
                from opensmell.experimental.experiment_run import run_prepared_experiment
                from opensmell.experimental.lifecycle_simulator import SimulatedEndpoint
                from opensmell.experimental.trial_analysis import analyze_experiment, write_analysis_directory
                reports=output/'reports';reports.mkdir()
                with (reports/'python.json').open('x+b') as checkpoint:
                    def progress(value):
                        raw=(json.dumps(value,indent=2)+'\n').encode()
                        checkpoint.seek(0);checkpoint.truncate();checkpoint.write(raw);checkpoint.flush()
                    py=run_prepared_experiment(output/'dossier',SimulatedEndpoint,
                        expected_device_id='opensmell-local-simulator-001',
                        transport_context={'kind':'kit_in_process_simulator','physical_validation':False},on_progress=progress)
                if py['status']!='completed':raise ValueError('Python software execution did not complete; inspect retained receipt')
                command=[str(Path(node).resolve()),str(root/'software/device.cjs')]
                result['node_software_command']=command
                save()
                process=subprocess.run([node,str(root/'node_modules/@opensmell/graph-reader/experiment-cli.cjs'),
                    str(output/'dossier'),'--software-command-json',json.dumps(command),
                    '--expected-device-id','opensmell-node-simulator-001','--output',str(reports/'node.json')],
                    capture_output=True,text=True,timeout=max(60,3*args.duration+30))
                if process.returncode:raise ValueError('Node software execution failed: '+process.stdout+process.stderr)
                result['analysis']={}
                for name in ('python','node'):
                    analysis=analyze_experiment(output/'dossier',(reports/(name+'.json')).read_bytes(),observed,binding_raw)
                    write_analysis_directory(analysis,output/'analysis'/name)
                    result['analysis'][name]={'status':analysis['status'],
                        'measurement_counts':[t['measurement_count'] for t in analysis['tables']['trials']]}
                result['status']='simulated'
            save()
        except Exception as error:
            result['status']='incomplete';result['detail']=str(error);save();raise
    print(json.dumps({'status':result['status'],'directory':str(output),'physical_validation':False,
                      'analysis':result.get('analysis'),'simulation_requested':args.simulate}))
    return 0
