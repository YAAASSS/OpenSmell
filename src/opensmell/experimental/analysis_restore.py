"""Passive exact restoration from existing trial-analysis0.1 snapshots.

Never regenerates missing original plans, selects a transport or executes receipts.
"""
import base64
import json
from pathlib import Path
import shutil
import tempfile

from .._json import decode_bytes
from .frame_export import _snapshot
from .experiment_run import load_prepared_experiment
from .trial_analysis import analyze_experiment, write_analysis_directory

MAX_BYTES = 256 * 1048576


def _recover(value, bound):
    if (not isinstance(value, dict) or value.get('encoding') != 'base64'
            or not isinstance(value.get('data'), str)
            or len(value['data']) > 4*((bound+2)//3)):
        raise ValueError('Bounded canonical base64 snapshot required')
    raw=base64.b64decode(value['data'],validate=True)
    if (len(raw)>bound or type(value.get('byte_count')) is not int
            or value!=_snapshot(raw)):
        raise ValueError('Snapshot bytes/hash/size mismatch')
    return raw


def _same(a,b):
    return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)


def restore_analysis(raw, directory):
    """Recover originals and recompute analysis before exclusive publication.

    Return restoration status independently of joined/partial analysis coverage.
    Unknown outer analysis fields survive in analysis-source.json; generated
    analysis/ is a fresh known projection, not a byte claim about the original.
    """
    if not isinstance(raw,bytes) or len(raw)>MAX_BYTES:
        raise ValueError('Analysis bytes <=256MiB required')
    doc=decode_bytes(raw)
    if (not isinstance(doc,dict) or doc.get('format')!='org.opensmell.experimental.trial-analysis'
            or doc.get('version')!='0.1' or doc.get('experimental') is not True
            or doc.get('execution')!='not_attempted' or doc.get('physical_validation') is not False):
        raise ValueError('Passive experimental trial-analysis0.1 required')
    inputs=doc.get('inputs')
    if not isinstance(inputs,dict):raise ValueError('Analysis input snapshots required')
    report_raw=_recover(inputs.get('execution_report'),64*1048576)
    observations=_recover(inputs.get('observations'),8*1048576)
    bindings=_recover(inputs.get('bindings'),65536)
    context=inputs.get('prepared_experiment')
    if not isinstance(context,dict):raise ValueError('Retained dossier context required')
    manifest_raw=_recover(context.get('manifest'),1048576);manifest=decode_bytes(manifest_raw)
    if (not isinstance(manifest,dict) or manifest.get('format')!='org.opensmell.experimental.prepared-experiment'
            or manifest.get('version') not in ('0.1','0.2')):
        raise ValueError('Retained prepared-experiment0.1/0.2 required')
    trials=manifest.get('trials')
    if not isinstance(trials,list) or not 1<=len(trials)<=16:raise ValueError('Retained1..16 trial rows required')
    profile='profiles.json' if manifest['version']=='0.2' else 'profile.json'
    retained=context.get('retained_inputs')
    if not isinstance(retained,dict) or set(retained)!={'trials.csv','source.osmell',profile}:
        raise ValueError('Exact fixed retained input inventory required')
    files={'experiment.json':manifest_raw}
    for name,bound in (('trials.csv',65536),('source.osmell',8*1048576),(profile,1048576)):
        files[name]=_recover(retained[name],bound)
    report=decode_bytes(report_raw)
    if not isinstance(report,dict) or report.get('version')!='0.1':raise ValueError('Supported retained receipt required')
    if report.get('format')=='org.opensmell.experimental.transport-sequence':
        sequence=report.get('sequence')
        steps=sequence.get('steps') if isinstance(sequence,dict) else None
        def snapshot(step):
            value=step.get('context')
            return value.get('input') if isinstance(value,dict) else None
    elif report.get('format')=='org.opensmell.experimental.node-experiment':
        steps=report.get('steps')
        def snapshot(step):return step.get('input')
    else:raise ValueError('Unsupported receipt format')
    if not isinstance(steps,list) or len(steps)!=len(trials):
        raise ValueError('Original plan snapshots unavailable; no regeneration is permitted')
    total=0
    for index,(trial,step) in enumerate(zip(trials,steps),1):
        name=f'plan-{index:03d}.json'
        if not isinstance(trial,dict) or trial.get('plan_file')!=name or not isinstance(step,dict):
            raise ValueError('Fixed original plan inventory required')
        plan=_recover(snapshot(step),8*1048576);total+=len(plan)
        if total>16*1048576:raise ValueError('Combined original plans exceed16MiB')
        files[name]=plan
    # Only fixed names are ever used. Compiler/loader rechecks the manifest and
    # all retained plans/sources; it does not supply missing original bytes.
    with tempfile.TemporaryDirectory(prefix='opensmell-analysis-restore-') as tmp:
        staging=Path(tmp)/'restored';dossier=staging/'dossier';dossier.mkdir(parents=True)
        for name,value in files.items():(dossier/name).write_bytes(value)
        _,verified_context=load_prepared_experiment(dossier)
        if not _same(context,verified_context):raise ValueError('Retained dossier context differs from recovered originals')
        expected=analyze_experiment(dossier,report_raw,observations,bindings)
        for key,value in expected.items():
            if key not in doc or not _same(doc[key],value):raise ValueError('Stale analysis projection: '+key)
        for name,value in (('analysis-source.json',raw),('execution-report.json',report_raw),
                           ('observations.osmell',observations),('bindings.csv',bindings)):
            (staging/name).write_bytes(value)
        write_analysis_directory(expected,staging/'analysis')
        (staging/'README.md').write_text('''# Restored retained experiment analysis (experimental)

All dossier files, report, observations, bindings and analysis-source.json were
recovered exactly from supplied snapshots, then revalidated before output.
analysis/ is a recomputed known projection. Unknown outer source fields remain
in analysis-source.json. No transport opened, command replayed or new measurement.

Passive reanalysis (replace RESTORED with this directory, choose a NEW output):
opensmell analyze-experiment RESTORED/dossier --report RESTORED/execution-report.json --observations RESTORED/observations.osmell --bindings RESTORED/bindings.csv --output-directory reanalysis-new

Partial/unknown/stopped states remain as supplied. Restoration is consistency,
not authentication, source validity, physical delivery or odor reproduction.
Source metadata never selects a transport/executable. No automatic replay.
Outputs are exclusive, not durable transactions; late IO may leave partial files.
''')
        # copytree refuses an existing destination, including symlinks. Invalid
        # inputs above never create the public destination. Late IO may be partial.
        shutil.copytree(staging,Path(directory))
    return {'status':'restored','analysis_status':expected['status'],'experimental':True,
            'execution':'not_attempted','physical_validation':False,'original_plan_count':len(trials),
            'dossier_version':manifest['version'],'original_dossier_files':list(files)}
