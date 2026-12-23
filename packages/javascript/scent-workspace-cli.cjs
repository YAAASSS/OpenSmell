#!/usr/bin/env node
'use strict';
const {initScentWorkspace}=require('./scent-workspace.cjs');
function main(args){
 if(args.length===1&&args[0]==='--help'){console.log('Usage: opensmell-init-scent-js NEW_DIRECTORY\nCopy passive authored Scent source/policies/CSV/software starter; no planning/execution. Exit0 created,1 invalid,2 usage/I/O.');return 0;}
 if(args.length!==1||args[0].startsWith('--')){console.error('Use --help; new directory required');return 2;}
 try{console.log(JSON.stringify(initScentWorkspace(args[0])));return 0;}catch(e){console.error(JSON.stringify({status:'error',error:e.message}));return typeof e.errno==='number'?2:1;}
}
if(require.main===module)process.exitCode=main(process.argv.slice(2));
module.exports={main};
