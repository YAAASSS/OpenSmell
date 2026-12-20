#!/usr/bin/env node
"use strict";
const fs = require('node:fs');
const {prepareExperimentProfiles} = require('./experiment.cjs');
function read(file,limit) {
  const fd=fs.openSync(file,'r');
  try {const b=Buffer.alloc(limit+1);let n=0,k;while(n<b.length && (k=fs.readSync(fd,b,n,b.length-n,null))>0)n+=k;return b.subarray(0,n);}
  finally{fs.closeSync(fd);}
}
const usage=()=>{console.error(JSON.stringify({status:'error',error:'Use --help; explicit table/graph/profiles/new directory required'}));return 2;};
async function main(args) {
  if (args.length===1 && args[0]==='--help') {console.log('Usage: opensmell-prepare-experiment-js TABLE --graph FILE --profiles FILE --output-directory NEW_DIR\nPassive Node-only experimental per-trial Core/Scent dossier preparation. Exit0 prepared,1 invalid,2 usage/I/O.');return 0;}
  if(args.length!==7 || args[0].startsWith('--'))return usage();
  const opts=Object.create(null);
  for(let i=1;i<args.length;i+=2){if(!['--graph','--profiles','--output-directory'].includes(args[i])||Object.hasOwn(opts,args[i]))return usage();opts[args[i]]=args[i+1];}
  if(!opts['--graph']||!opts['--profiles']||!opts['--output-directory'])return usage();
  try {
    const manifest=await prepareExperimentProfiles(read(args[0],65536),read(opts['--graph'],8*1048576),read(opts['--profiles'],1048576),opts['--output-directory']);
    console.log(JSON.stringify({status:'prepared',execution:'not_attempted',trials:manifest.trials.length}));return 0;
  }catch(e){console.error(JSON.stringify({status:'error',error:e.message}));return typeof e.errno === 'number'?2:1;}
}
if(require.main===module)main(process.argv.slice(2)).then(code=>{process.exitCode=code;});
module.exports={main};
