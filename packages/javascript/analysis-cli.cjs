#!/usr/bin/env node
'use strict';
const fs=require('node:fs');
const {analyzeExperiment}=require('./analysis.cjs');
function read(file,limit){const fd=fs.openSync(file,'r');try{const b=Buffer.alloc(limit+1);let n=0,k;while(n<b.length&&(k=fs.readSync(fd,b,n,b.length-n,null))>0)n+=k;return b.subarray(0,n);}finally{fs.closeSync(fd);}}
async function main(args){
 if(args.length===1&&args[0]==='--help'){console.log('Usage: opensmell-analyze-experiment-js DOSSIER --report FILE --observations FILE --bindings FILE --output NEW_FILE\nPassive Node receipt/untargeted quantitative Observation profile. Exit0 joined,3 partial,1 invalid/unsupported,2 usage/I/O.');return 0;}
 if(args.length!==9||args[0].startsWith('--'))return 2;const opts=Object.create(null);
 for(let i=1;i<args.length;i+=2){if(!['--report','--observations','--bindings','--output'].includes(args[i])||opts[args[i]]||!args[i+1]||args[i+1].startsWith('--'))return 2;opts[args[i]]=args[i+1];}
 if(Object.keys(opts).length!==4)return 2;
 try{const b=await analyzeExperiment(args[0],read(opts['--report'],8*1048576),read(opts['--observations'],1048576),read(opts['--bindings'],65536));fs.writeFileSync(opts['--output'],b,{flag:'wx'});const status=JSON.parse(Buffer.from(b).toString()).status;console.log(JSON.stringify({status,execution:'not_attempted',physical_validation:false}));return status==='joined'?0:3;}
 catch(e){console.error(JSON.stringify({status:'error',error:e.message}));return typeof e.errno==='number'?2:1;}
}
if(require.main===module)main(process.argv.slice(2)).then(c=>{process.exitCode=c;});
module.exports={main};
