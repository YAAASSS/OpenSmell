'use strict';
// Passive explicit Scent policies -> ordinary dossier for the native software bench.
const fs=require('node:fs');
const {planScentBytes}=require('@opensmell/graph-reader/scent-planning');
const {prepareScentExperiment}=require('@opensmell/graph-reader/experiment');
function read(file,bound){const fd=fs.openSync(file,'r');try{const b=Buffer.alloc(bound+1);let n=0,k;while(n<b.length&&(k=fs.readSync(fd,b,n,b.length-n,null))>0)n+=k;if(n>bound)throw Error('Input exceeds bound');return b.subarray(0,n);}finally{fs.closeSync(fd);}}
async function main(args){
 if(args.length===1&&args[0]==='--help'){console.log('Usage: node prepare_native_scent.cjs --graph GRAPH --policy-a POLICY --policy-b POLICY --output-directory NEW_DIR');return 0;}
 if(args.length!==8)throw Error('Use --help; explicit graph/two policies/new directory required');
 const o=Object.create(null);for(let i=0;i<args.length;i+=2){if(!['--graph','--policy-a','--policy-b','--output-directory'].includes(args[i])||Object.hasOwn(o,args[i]))throw Error('Invalid/duplicate option');o[args[i]]=args[i+1];}
 const graph=read(o['--graph'],1048576),a=read(o['--policy-a'],65536),b=read(o['--policy-b'],65536);
 // Inspect ONLY interpreted target/request fields. Raw policies are passed intact.
 const plans=[a,b].map(raw=>JSON.parse(Buffer.from(planScentBytes(graph,raw)).toString()));
 for(const plan of plans){
  const c=plan.profile.document.capabilities;
  if(c.device_id!=='opensmell-esp32-dry-load-001'||c.min_duration<.1||c.max_duration>5||c.channels.some(x=>![0,1,2].includes(x.channel)))throw Error('Explicit native dry-load software capabilities required');
  if(plan.plan.duration<.1||plan.plan.duration>5)throw Error('Native duration must be0.1..5s');
 }
 const table=Buffer.from('trial_id,resource_id,duration,caller_condition\n'+[['first',plans[0],'A'],['second',plans[1],'B'],['third',plans[0],'A']].map(([id,p,c])=>[id,p.request.resource_id,p.request.duration,c].join(',')).join('\n')+'\n');
 await prepareScentExperiment(table,graph,{first:a,second:b,third:a},o['--output-directory']);
 console.log(JSON.stringify({status:'prepared',execution:'not_attempted',physical_validation:false}));return 0;
}
if(require.main===module)main(process.argv.slice(2)).then(c=>{process.exitCode=c}).catch(e=>{console.error(e.message);process.exitCode=1;});
module.exports={main};
