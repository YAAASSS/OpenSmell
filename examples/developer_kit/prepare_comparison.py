"""Explicit two-observation comparison recipe, passive and source-retaining.

The caller selects both existing result indices and caller-owned odor IDs.
The example trial order is first, second, first again; not randomized/scientific
validation. No endpoint, port or transport is selected here.
"""
import argparse
import csv
import io
import json
from pathlib import Path
from opensmell.experimental.observation_core import export_observation_core, MAX_GRAPH_BYTES
from opensmell.experimental.core_planning import project_core_selections
from opensmell.experimental.experiment import prepare_experiment


def comparison_inputs(raw, selections, duration):
    """Compose explicit A/B/A choices through installed SDK validation, without IO."""
    if len(selections)!=2:raise ValueError('This comparison recipe requires exactly two explicit observation selections')
    if selections[0][0] == selections[1][0]:
        raise ValueError('Comparison recipe requires two distinct Observation IDs; its third trial is the explicit repeat')
    cores=[export_observation_core(raw,observation_id=oid,result_index=int(index),odor_id=odor) for oid,index,odor in selections]
    graph,ids=project_core_selections([(core,0) for core in cores])  # export_observation_core creates one representation
    table=io.StringIO(newline='');w=csv.writer(table);w.writerow(['trial_id','resource_id','duration','caller_note'])
    for trial,resource,note in [('first',ids[0],'explicit observation A'),('second',ids[1],'explicit observation B'),('third',ids[0],'intentional A repeat; no new measurement')]:
        w.writerow([trial,resource,duration,note])
    return (json.dumps(graph,ensure_ascii=True,allow_nan=False)+"\n").encode(), table.getvalue().encode(), ids


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cohort',type=Path,required=True,help='Explicit caller graph, max2MiB for embedded-source exports')
    p.add_argument('--observation',nargs=3,action='append',required=True,metavar=('ID','RESULT_INDEX','ODOR_ID'))
    p.add_argument('--profile',type=Path,required=True)
    p.add_argument('--duration',required=True,help='Caller-selected seconds for each trial')
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    with a.cohort.open('rb') as f:raw=f.read(MAX_GRAPH_BYTES+1)
    graph_raw, table_raw, ids = comparison_inputs(raw, a.observation, a.duration)
    with a.profile.open('rb') as f:profile=f.read(1048577)
    result=prepare_experiment(table_raw,graph_raw,profile,a.output)
    print(json.dumps({'status':result['status'],'resource_ids':ids,'trial_order':['first','second','third'],'physical_validation':False}))

if __name__=='__main__':main()
