"""Passive retained Scent/Observation workspace using the installed SDK only."""
import argparse
import json
from pathlib import Path
import shutil
import tempfile

from opensmell.experimental.scent_plan import prepare_scent_plan, export_scent_plan
from opensmell.experimental.experiment import prepare_experiment_profiles
from opensmell.experimental.experiment_run import load_prepared_experiment
from opensmell.experimental.trial_analysis import analyze_experiment, write_analysis_directory

INPUTS={'source.osmell':1048576,'policy-a.json':65536,'policy-b.json':65536,
        'observations.osmell':8*1048576,'bindings.csv':65536}


def read(path,bound):
    path=Path(path)
    if path.is_symlink() or not path.is_file():raise ValueError('Regular input file required')
    with path.open('rb') as f:raw=f.read(bound+1)
    if len(raw)>bound:raise ValueError('Input exceeds bound')
    return raw


def prepare_workspace(source,a,b,observations,bindings,output):
    """Prepare A/B/A without executing or generating any measurements/receipts."""
    raws=dict(zip(INPUTS,(source,a,b,observations,bindings)))
    for name,value in raws.items():
        if not isinstance(value,bytes) or len(value)>INPUTS[name]:raise ValueError('Bounded input bytes required: '+name)
    plans=[json.loads(export_scent_plan(prepare_scent_plan(source,p))) for p in (a,b)]
    profiles={};rows=['trial_id,resource_id,duration,caller_condition']
    for identity,label,plan in [('a1','A',plans[0]),('b','B',plans[1]),('a2','A',plans[0])]:
        rows.append(','.join((identity,plan['request']['resource_id'],str(plan['request']['duration']),label)))
        profiles[identity]=plan['profile']['document']
    table=('\n'.join(rows)+'\n').encode()
    bundle=json.dumps({'format':'org.opensmell.experimental.trial-profiles','version':'0.1','profiles':profiles},allow_nan=False).encode()
    # Use the normal compiler and analysis validator before creating output.
    with tempfile.TemporaryDirectory(prefix='opensmell-scent-workspace-') as tmp:
        dossier=Path(tmp)/'dossier';prepare_experiment_profiles(table,source,bundle,dossier)
        _,context=load_prepared_experiment(dossier)
        passive={'format':'org.opensmell.experimental.transport-sequence','version':'0.1',
                 'physical_validation':False,'status':'not_attempted','phase':'preflight',
                 'sequence':None,'prepared_experiment':context}
        preview=analyze_experiment(dossier,json.dumps(passive).encode(),observations,bindings)
        # The internal unexecuted declaration validates associations only. It is
        # not saved as a receipt; only caller-supplied reports can be analyzed.
        target=Path(output);target.mkdir(parents=True,exist_ok=False)
        (target/'inputs').mkdir();shutil.copytree(dossier,target/'dossier')
        for name,raw in raws.items():
            with (target/'inputs'/name).open('xb') as f:f.write(raw)
        (target/'README.md').write_text('''# Retained Scent comparison workspace (experimental)

Preparation was passive. No execution receipt or measurement was generated.
inputs/ contains exact caller source, both policies, observations and bindings.
dossier/ is the ordinary revalidated prepared-experiment0.2 A/B/A compilation.

Explicit software run (from a directory containing this workspace):
opensmell run-experiment WORKSPACE/dossier --software-command-json '["python","-I","-m","opensmell","simulate-device"]' --expected-device-id opensmell-local-simulator-001 --action complete --output python-receipt.json

Passive analysis with an explicitly supplied receipt:
python scent_workspace.py analyze WORKSPACE --report python-receipt.json --output-directory analysis-new

Move the entire workspace freely. Replace WORKSPACE with its actual path.
Reanalysis validates current dossier against retained source/policies. To change
those inputs, prepare a NEW workspace. Observations/bindings are caller assertions;
new supplied bytes require a NEW analysis output, leaving old snapshots unchanged.
Receipt state and provided values remain separate. Completed does not establish
measurement, presentation, causality or odor reproduction. Missing values are
not zero. Unknown/unattempted/stopped states remain visible beside supplied data.
Outputs are exclusive, not durable transactions; partial folders may remain on IO
failure. No source/receipt authentication, normalization, statistics or efficacy.
''')
    return {'status':'prepared','execution':'not_attempted','physical_validation':False,
            'trial_ids':['a1','b','a2'],'preflight_issue_codes':sorted({i['code'] for i in preview['coverage']['issues']})}


def analyze_workspace(workspace,report,output):
    """Revalidate the original compile, then analyze supplied bytes passively."""
    root=Path(workspace)
    retained={name:read(root/'inputs'/name,bound) for name,bound in INPUTS.items()}
    # Compare against a compile of retained original bytes, not a mutable marker.
    with tempfile.TemporaryDirectory(prefix='opensmell-scent-recheck-') as tmp:
        prepare_workspace(*(retained[n] for n in INPUTS),Path(tmp)/'expected')
        expected,_=load_prepared_experiment(Path(tmp)/'expected/dossier')
        actual,_=load_prepared_experiment(root/'dossier')
        if expected!=actual:raise ValueError('Workspace source/policies differ from retained dossier')
    result=analyze_experiment(root/'dossier',report,retained['observations.osmell'],retained['bindings.csv'])
    write_analysis_directory(result,output)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);commands=p.add_subparsers(dest='command',required=True)
    a=commands.add_parser('prepare')
    for name in ('graph','policy-a','policy-b','observations','bindings'):a.add_argument('--'+name,required=True)
    a.add_argument('--output-directory',required=True)
    a=commands.add_parser('analyze');a.add_argument('workspace');a.add_argument('--report',required=True);a.add_argument('--output-directory',required=True)
    a=p.parse_args()
    if a.command=='prepare':
        values=(a.graph,a.policy_a,a.policy_b,a.observations,a.bindings)
        result=prepare_workspace(*(read(path,bound) for path,bound in zip(values,INPUTS.values())),a.output_directory)
        print(json.dumps(result));return 0
    result=analyze_workspace(a.workspace,read(a.report,64*1048576),a.output_directory)
    print(json.dumps({'status':result['status'],'execution':'not_attempted','physical_validation':False,
                      'trial_count':len(result['tables']['trials']),'measurement_count':len(result['tables']['measurements']),
                      'issue_count':len(result['coverage']['issues'])}))
    return 3 if result['status']=='partial' else 0


if __name__=='__main__':raise SystemExit(main())
