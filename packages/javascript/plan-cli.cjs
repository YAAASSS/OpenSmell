#!/usr/bin/env node
"use strict";
const fs = require('node:fs');
const {planCoreBytes} = require('./planning.cjs');
function read(file,limit) {
  const fd=fs.openSync(file,'r');
  try {const b=Buffer.alloc(limit+1);let n=0,k;while(n<b.length && (k=fs.readSync(fd,b,n,b.length-n,null))>0)n+=k;return b.subarray(0,n);}
  finally{fs.closeSync(fd);}
}
const usage=()=>{console.error(JSON.stringify({status:'error',error:'Use --help; explicit file/index/profile/duration/new output required'}));return 2;};
async function main(args) {
  if (args.length===1 && args[0]==='--help') {console.log('Usage: opensmell-plan-core-js FILE --representation-index N --profile FILE --duration SECONDS --output NEW_FILE\nPassive Node-only experimental quantitative planning. Exit0 planned,1 invalid,2 usage/I/O.');return 0;}
  if(args.length!==9 || args[0].startsWith('--'))return usage();
  const opts=Object.create(null);
  for(let i=1;i<args.length;i+=2){if(!['--representation-index','--profile','--duration','--output'].includes(args[i])||Object.hasOwn(opts,args[i]))return usage();opts[args[i]]=args[i+1];}
  if(!/^\d+$/.test(opts['--representation-index']||'') || !/^(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/.test(opts['--duration']||''))return usage();
  try {
    const output=await planCoreBytes(read(args[0],4194304),read(opts['--profile'],1048576),{representationIndex:Number(opts['--representation-index']),duration:Number(opts['--duration'])});
    fs.writeFileSync(opts['--output'],output,{flag:'wx'});
    console.log(JSON.stringify({status:'planned',execution:'not_attempted',byte_count:output.length}));return 0;
  }catch(e){console.error(JSON.stringify({status:'error',error:e.message}));return typeof e.errno === 'number'?2:1;}
}
if(require.main===module)main(process.argv.slice(2)).then(code=>{process.exitCode=code;});
module.exports={main};
