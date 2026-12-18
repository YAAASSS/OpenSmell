#!/usr/bin/env node
'use strict';
const fs=require('node:fs');
const {runPreparedExperiment}=require('./experiment.cjs');
async function main(args) {
  if(args.length===1&&args[0]==='--help'){
    console.log('Usage: opensmell-run-experiment-js DIRECTORY --software-command-json JSON_ARRAY --expected-device-id ID --output NEW_REPORT.json\nExperimental Core quantitative or retained Scent-literal dossier0.1/0.2 software execution only. Exit0 completed,1 invalid/failed/uncertain,2 usage/I/O.');return 0;
  }
  if(args.length!==7) return 2;
  const opts=Object.create(null);
  for(let i=1;i<args.length;i+=2){
    if(!['--software-command-json','--expected-device-id','--output'].includes(args[i])||Object.hasOwn(opts,args[i]))return 2;
    opts[args[i]]=args[i+1];
  }
  let fd;
  try {
    const command=JSON.parse(opts['--software-command-json']);
    if(!Array.isArray(command)||!command.length||command.some(v=>typeof v!=='string'||!v||v.includes('\0')))throw Error('Explicit trusted software command array required');
    const report=await runPreparedExperiment(args[0],async()=>{
      const {LifecycleClient,ProcessTransport}=require('@opensmell/lifecycle-client');
      return LifecycleClient.connect(new ProcessTransport(command),{expectedDeviceId:opts['--expected-device-id']});
    },{expectedDeviceId:opts['--expected-device-id'],onProgress:r=>{
      // Called only after all preflight checks, but before any client factory.
      if(fd===undefined)fd=fs.openSync(opts['--output'],'wx');
      const b=Buffer.from(JSON.stringify(r,null,2)+'\n');fs.ftruncateSync(fd,0);
      let n=0;while(n<b.length)n+=fs.writeSync(fd,b,n,b.length-n,n);
    }});
    console.log(JSON.stringify({status:report.status,physical_validation:false,states:report.steps.map(s=>s.state)}));
    return report.status==='completed'?0:1;
  }catch(error){console.error(JSON.stringify({status:'error',error:error.message}));return typeof error.errno==='number'?2:1;}
  finally{if(fd!==undefined)fs.closeSync(fd);}
}
if(require.main===module)main(process.argv.slice(2)).then(code=>{process.exitCode=code;});
module.exports={main};
