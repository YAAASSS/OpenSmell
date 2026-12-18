"""Passive build-time fixture compiler; explicit authored source/policies only."""
import json
from pathlib import Path
from opensmell.experimental.mpegv import import_mpegv_scent
from opensmell.experimental.scent_plan import prepare_scent_plan,export_scent_plan
from opensmell.experimental.experiment import prepare_experiment_profiles


def prepare(root,output):
    root=Path(root);source=root/'examples/mpegv'
    graph=import_mpegv_scent((source/'authored.xml').read_bytes(),(source/'source.json').read_bytes(),effect_ids=['authored_a','authored_b'])
    plans=[json.loads(export_scent_plan(prepare_scent_plan(graph,(source/name).read_bytes())))
           for name in ('plan-policy.json','plan-policy-b.json')]
    rows=['trial_id,resource_id,duration,caller_condition'];profiles={}
    for identity,label,plan in [('a1','authored-A',plans[0]),('b','authored-B',plans[1]),('a2','authored-A',plans[0])]:
        rows.append(','.join([identity,plan['request']['resource_id'],str(plan['plan']['duration']),label]))
        profiles[identity]=plan['profile']['document']
    return prepare_experiment_profiles(('\n'.join(rows)+'\n').encode(),graph,
        json.dumps({'format':'org.opensmell.experimental.trial-profiles','version':'0.1','profiles':profiles},allow_nan=False).encode(),output)
