#!/usr/bin/env node
'use strict';
const {prepareScentWorkspace}=require('./scent-workspace.cjs');
async function main(args){
 if(args.length===1&&args[0]==='--help'){console.log('Usage: opensmell-prepare-scent-js WORKSPACE --effect ID [--effect ID ...] --output-directory NEW_DIR\nPassive explicit raw source/CSV/literal A/B/A preparation. Exit0 prepared,1 invalid,2 usage/I/O.');return 0;}
 if(args.length<5||args.length%2!==1||args[0].startsWith('--'))return 2;
 const ids=[];let out;
 for(let i=1;i<args.length;i+=2){if(!args[i+1]||args[i+1].startsWith('--'))return 2;if(args[i]==='--effect')ids.push(args[i+1]);else if(args[i]==='--output-directory'&&!out)out=args[i+1];else return 2;}
 if(!out||!ids.length)return 2;
 try{const m=await prepareScentWorkspace(args[0],ids,out);console.log(JSON.stringify({status:'prepared',execution:'not_attempted',trials:m.trials.length}));return 0;}
 catch(e){console.error(JSON.stringify({status:'error',error:e.message}));return typeof e.errno==='number'?2:1;}
}
if(require.main===module)main(process.argv.slice(2)).then(c=>{process.exitCode=c;});
module.exports={main};
