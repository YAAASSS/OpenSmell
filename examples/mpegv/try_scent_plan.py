"""Explicit software-only execution of a revalidated prepared Scent plan."""
import json,sys,time
from pathlib import Path
from opensmell.experimental.scent_plan import inspect_scent_plan
from opensmell.experimental.rendering import DeviceCommand,RenderingPlan
from opensmell.experimental.lifecycle_adapter import LifecycleAdapter
from opensmell.experimental.lifecycle_simulator import SimulatedEndpoint,SIMULATOR_ID
view=inspect_scent_plan(Path(sys.argv[1]).read_bytes())
p=view['plan'];plan=RenderingPlan([DeviceCommand(**c) for c in p['commands']],p['duration'])
if plan.duration>1:raise ValueError('This software example permits at most1second')
with LifecycleAdapter(SimulatedEndpoint(),expected_device_id=SIMULATOR_ID) as client:
 result=client.render(plan,request_id='explicit-scent-example')
 deadline=time.monotonic()+3
 while result['state'] in ('accepted','running') and time.monotonic()<deadline:
  time.sleep(.02);result=client.status(result['execution_id'])
 if result['state']!='completed':raise ValueError('No observed software completion')
 print(json.dumps({'plan':p,'software_observation':result,'physical_validation':False}))
