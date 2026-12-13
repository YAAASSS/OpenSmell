'use strict';
// Receives an explicitly exported, revalidated view. Does not validate source policy.
const fs=require('node:fs');
const {LifecycleClient,ProcessTransport}=require('@opensmell/lifecycle-client');
(async()=>{
 const [viewPath,commandJson,deviceId]=process.argv.slice(2);
 const view=JSON.parse(fs.readFileSync(viewPath,'utf8'));
 if(view.format!=='org.opensmell.experimental.scent-plan'||view.version!=='0.1'||view.execution!=='not_attempted')throw Error('Explicit prepared view required');
 const plan=view.plan;if(!(plan.duration>0&&plan.duration<=1))throw Error('Example permits at most1second');
 const client=await LifecycleClient.connect(new ProcessTransport(JSON.parse(commandJson)),{expectedDeviceId:deviceId});
 try{
  let result=await client.render(plan,{requestId:'explicit-scent-example'});
  const deadline=Date.now()+3000;
  while(['accepted','running'].includes(result.state)&&Date.now()<deadline){await new Promise(r=>setTimeout(r,20));result=await client.status(result.execution_id);}
  if(result.state!=='completed')throw Error('No observed software completion');
  console.log(JSON.stringify({plan,software_observation:result,physical_validation:false}));
 }finally{client.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
