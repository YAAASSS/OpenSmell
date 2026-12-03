"""Persistent reference comparison workspace; optional explicitly chosen software IO."""
import csv
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def execute(args, root, manifest):
    from opensmell.experimental.perceptual_cohort import import_keller_cohort
    from opensmell.experimental.observation_core import export_observation_core
    from opensmell.experimental.core_planning import project_core_selections
    from opensmell.experimental.experiment import prepare_experiment

    output = Path(args.output_directory).absolute()
    if output.exists() or output.is_symlink():
        raise FileExistsError('Comparison workspace already exists')
    node = None
    if args.simulate:
        node = shutil.which('node')
        if not node or not (root/'node_modules/@opensmell/graph-reader/experiment-cli.cjs').is_file() or not (root/'node_modules/@opensmell/lifecycle-client/index.cjs').is_file():
            raise ValueError('Simulation requires Node and both locally installed npm SDKs')
    source_csv = (root/'data/synthetic_keller.csv').read_bytes()
    source_raw = (root/'data/synthetic_keller_source.json').read_bytes()
    profile = (root/'profiles/comparison.json').read_bytes()
    observed = import_keller_cohort(source_csv, rows=[1, 2], source=json.loads(source_raw))
    selected = json.loads(observed)['org.opensmell.experimental.perceptual-csv-cohort']['results']
    cores = [export_observation_core(observed, observation_id=row['observation_id'], result_index=1,
                                    odor_id='urn:caller:kit-comparison:'+str(i)) for i,row in enumerate(selected)]
    graph, ids = project_core_selections([(core,0) for core in cores])
    graph_raw = (json.dumps(graph,ensure_ascii=True,allow_nan=False)+'\n').encode()
    table=io.StringIO(newline='');w=csv.writer(table)
    w.writerow(['trial_id','resource_id','duration','caller_note'])
    for trial, resource in [('first',ids[0]),('second',ids[1]),('third',ids[0])]:
        w.writerow([trial,resource,args.duration,'Declared synthetic A/B/A; repeat supplies no new measurement'])
    table_raw=table.getvalue().encode()
    bindings=io.StringIO(newline='');w=csv.writer(bindings)
    w.writerow(['trial_id','observation_id','caller_note'])
    for trial, row in zip(('first','second'),selected):
        w.writerow([trial,row['observation_id'],'Explicit historical association, not an outcome of this run'])
    binding_raw=bindings.getvalue().encode()
    # Normal compiler validates every duration/source/profile/plan before output
    # reservation or optional simulator creation. No caller executable in data.
    with tempfile.TemporaryDirectory(prefix='opensmell-kit-comparison-') as tmp:
        prepared=Path(tmp)/'dossier'
        prepare_experiment(table_raw,graph_raw,profile,prepared)
        output.mkdir(parents=True,exist_ok=False)
        result={'status':'incomplete','experimental':True,'physical_validation':False,
                'source_kind':'declared synthetic historical data','kit_source':manifest['source'],
                'kit_manifest_sha256':hashlib.sha256((root/'manifest.json').read_bytes()).hexdigest(),
                'trial_order':['first','second','third'],'simulation_requested':args.simulate,
                'limits':['No new measurement is inferred from a repeated/completed command.',
                          'Illustrative rating0..100 to CH0 mapping; no calibration or physical validation.',
                          'Trusted fixed software endpoints only; checkpoint writes are best effort, no automatic retry/resume.']}
        def save():
            (output/'workspace.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
        save()
        try:
            shutil.copytree(prepared,output/'dossier')
            inputs=output/'inputs';inputs.mkdir()
            for name,raw in {'original.csv':source_csv,'source.json':source_raw,'observations.osmell':observed,
                             'composed.osmell':graph_raw,'profile.json':profile,'trials.csv':table_raw,
                             'associations.csv':binding_raw}.items():
                (inputs/name).write_bytes(raw)
            (output/'README.md').write_text('''# Explicit synthetic quantitative comparison

This workspace retains two historical synthetic Observations and A/B/A plans.
The profile explicitly maps flower rating0..100 to CH0:0.26/0.80/0.26.
Other supplied results remain observations, not extra commands. The third command
repeat has no new Observation. No hardware, calibrated odor or measured outcome
is established by this workspace or its optional software run.

inputs/ retains editable original CSV/declaration, observation graph, explicit
profile/trial choices and one-use associations. dossier/ is a fixed prepared
snapshot: do not edit it in place. After changing inputs, prepare a NEW dossier:

    opensmell prepare-experiment inputs/trials.csv --graph inputs/composed.osmell --profile inputs/profile.json --output-directory new-dossier

For original CSV/result changes, reimport and explicitly export/select observations
as in COMPARISON.md in the kit; do not infer IDs, units or missing values.

With --simulate, reports/ retains distinct Python and Node application receipts
and analysis/python plus analysis/node contain the passive JSON/CSV outputs.
Without --simulate no endpoint, Node interpreter or analysis is started.
The expected analysis is partial: numeric counts4/2/0, third trial unassociated.
This describes supplied historical results, not new measurements or a failed run.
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
                    capture_output=True,text=True,timeout=60)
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
