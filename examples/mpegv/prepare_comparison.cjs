#!/usr/bin/env node
'use strict';
// Explicit authored A/B/A recipe. Caller order, not randomization or measurement.
const fs=require('node:fs');
const {planScentBytes}=require('@opensmell/graph-reader/scent-planning');
const {prepareScentExperiment}=require('@opensmell/graph-reader/experiment');
const args=process.argv.slice(2);
if(args.length!==5||args[3]!=='--output-directory'){
 console.error('Usage: node prepare_scent_comparison.cjs GRAPH POLICY_A POLICY_B --output-directory NEW_DIR');process.exitCode=2;
}else (async()=>{
 function read(file,bound){const fd=fs.openSync(file,'r');try{const b=Buffer.alloc(bound+1);let n=0,k;while(n<b.length&&(k=fs.readSync(fd,b,n,b.length-n,null))>0)n+=k;if(n>bound)throw Error('Input exceeds bound');return b.subarray(0,n);}finally{fs.closeSync(fd);}}
 const graph=read(args[0],1048576),a=read(args[1],65536),b=read(args[2],65536);
 const pa=JSON.parse(Buffer.from(planScentBytes(graph,a)).toString()),pb=JSON.parse(Buffer.from(planScentBytes(graph,b)).toString());
 const table=Buffer.from('trial_id,resource_id,duration,caller_condition\n'+[['a1',pa,'A'],['b',pb,'B'],['a2',pa,'A']].map(([id,p,c])=>[id,p.request.resource_id,p.request.duration,c].join(',')).join('\n')+'\n');
 await prepareScentExperiment(table,graph,{a1:a,b,a2:a},args[4]);
 console.log(JSON.stringify({status:'prepared',execution:'not_attempted',trials:3}));
})().catch(e=>{console.error(e.message);process.exitCode=1;});
