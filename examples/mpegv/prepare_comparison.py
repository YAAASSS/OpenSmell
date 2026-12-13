"""Explicit passive A/B/A application design; not randomized/scientific validity."""
import argparse,json
from pathlib import Path
from opensmell.experimental.scent_plan import prepare_scent_plan,export_scent_plan
from opensmell.experimental.experiment import prepare_experiment_profiles
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('graph');p.add_argument('policy_a');p.add_argument('policy_b');p.add_argument('--output-directory',required=True)
a=p.parse_args()
def read(path,bound):
 with Path(path).open('rb') as f:raw=f.read(bound+1)
 if len(raw)>bound:raise ValueError('Input exceeds bound')
 return raw
graph=read(a.graph,1048576)
plans=[json.loads(export_scent_plan(prepare_scent_plan(graph,read(path,65536)))) for path in (a.policy_a,a.policy_b)]
rows=['trial_id,resource_id,duration,caller_condition'];profiles={}
for identity,condition,plan in [('a1','A',plans[0]),('b','B',plans[1]),('a2','A',plans[0])]:
 rows.append(','.join([identity,plan['request']['resource_id'],str(plan['request']['duration']),condition]))
 profiles[identity]=plan['profile']['document']
result=prepare_experiment_profiles(('\n'.join(rows)+'\n').encode(),graph,json.dumps({'format':'org.opensmell.experimental.trial-profiles','version':'0.1','profiles':profiles},allow_nan=False).encode(),a.output_directory)
print(json.dumps(result))
