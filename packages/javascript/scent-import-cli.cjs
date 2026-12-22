#!/usr/bin/env node
"use strict";
const fs = require('node:fs');
const {importScentBytes} = require('./scent-import.cjs');
function read(file,limit) {
  const fd=fs.openSync(file,'r');
  try {const b=Buffer.alloc(limit+1);let n=0,k;while(n<b.length && (k=fs.readSync(fd,b,n,b.length-n,null))>0)n+=k;return b.subarray(0,n);}
  finally{fs.closeSync(fd);}
}
const usage=()=>{console.error(JSON.stringify({status:'error',error:'Use --help; explicit XML/source/effect IDs/new output required'}));return 2;};
async function main(args) {
  if (args.length===1 && args[0]==='--help') {console.log('Usage: opensmell-import-scent-js XML --source DECLARATION_JSON --effect ID [--effect ID ...] --output NEW_FILE\nPassive MPEG-V2010 flat untimed Scent projection; exact originals retained. No XSD conformance, mapping or execution. Exit0 imported,1 invalid,2 usage/I/O.');return 0;}
  if(args.length<7 || args.length%2!==1 || args[0].startsWith('--'))return usage();
  const opts=Object.create(null),ids=[];
  for(let i=1;i<args.length;i+=2){
    const k=args[i],v=args[i+1];
    if(!['--source','--output','--effect'].includes(k)||!v||v.startsWith('--'))return usage();
    if(k==='--effect')ids.push(v);else{if(Object.hasOwn(opts,k))return usage();opts[k]=v;}
  }
  if(!opts['--source']||!opts['--output']||!ids.length)return usage();
  try {
    const output=importScentBytes(read(args[0],262144),read(opts['--source'],65536),ids);
    fs.writeFileSync(opts['--output'],output,{flag:'wx'});
    console.log(JSON.stringify({status:'imported',execution:'not_attempted',xsd_conformance:'not_checked',physical_validation:false,byte_count:output.length}));return 0;
  }catch(e){console.error(JSON.stringify({status:'error',error:e.message}));return typeof e.errno === 'number'?2:1;}
}
if(require.main===module)main(process.argv.slice(2)).then(code=>{process.exitCode=code;});
module.exports={main};
