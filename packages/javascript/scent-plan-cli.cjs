#!/usr/bin/env node
"use strict";
const fs = require('node:fs');
const {planScentBytes} = require('./scent-planning.cjs');
function read(file,limit) {
  const fd=fs.openSync(file,'r');
  try {const b=Buffer.alloc(limit+1);let n=0,k;while(n<b.length && (k=fs.readSync(fd,b,n,b.length-n,null))>0)n+=k;return b.subarray(0,n);}
  finally{fs.closeSync(fd);}
}
const usage=()=>{console.error(JSON.stringify({status:'error',error:'Use --help; explicit graph/policy/new output required'}));return 2;};
async function main(args) {
  if (args.length===1 && args[0]==='--help') {console.log('Usage: opensmell-plan-scent-js GRAPH --policy FILE --output NEW_FILE\nPassive Node-only experimental literal Scent planning. Exit0 planned,1 invalid,2 usage/I/O.');return 0;}
  if(args.length!==5 || args[0].startsWith('--'))return usage();
  const opts=Object.create(null);
  for(let i=1;i<args.length;i+=2){if(!['--policy','--output'].includes(args[i])||Object.hasOwn(opts,args[i]))return usage();opts[args[i]]=args[i+1];}
  if(!opts['--policy']||!opts['--output'])return usage();
  try {
    const output=planScentBytes(read(args[0],1048576),read(opts['--policy'],65536));
    fs.writeFileSync(opts['--output'],output,{flag:'wx'});
    console.log(JSON.stringify({status:'planned',execution:'not_attempted',byte_count:output.length}));return 0;
  }catch(e){console.error(JSON.stringify({status:'error',error:e.message}));return typeof e.errno === 'number'?2:1;}
}
if(require.main===module)main(process.argv.slice(2)).then(code=>{process.exitCode=code;});
module.exports={main};
