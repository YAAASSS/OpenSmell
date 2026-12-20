'use strict';
// Experimental Node-only Core quantitative / retained Scent-literal dossier consumer. No device chosen
// by retained data. All files/CSV/bindings/plans are checked before connect().
const fs = require('node:fs');
const path = require('node:path');
const {randomUUID} = require('node:crypto');
const {performance} = require('node:perf_hooks');
const {own,NumericToken,object,string,need,sha,parse,encode,number,same} = require('./json.cjs');
const {planCoreBytes,_projectCoreSelection} = require('./planning.cjs');
const {KEY:SCENT,scentSelections,planScentProfile}=require('./scent.cjs');
const CORE = 'org.opensmell.experimental.core-perceptual-selection';
const CORES = 'org.opensmell.experimental.core-perceptual-selections';
const TRIAL = 'org.opensmell.experimental.trial';
const copy = x=>structuredClone(x);
const id = x=>string(x) && x.trim() && Array.from(x).length <= 128;
const snapshot = b=>({encoding:'base64',data:Buffer.from(b).toString('base64'),sha256:sha(b),byte_count:b.length});
function read(root,name,bound) {
  const file=path.join(root,name);
  need(fs.lstatSync(file).isFile(), 'Regular retained file required: '+name);
  const fd=fs.openSync(file,fs.constants.O_RDONLY | (fs.constants.O_NOFOLLOW||0) | (fs.constants.O_NONBLOCK||0));
  try {
    need(fs.fstatSync(fd).isFile(),'Regular retained file required');
    const b=Buffer.alloc(bound+1);let n=0,k;
    while(n<b.length && (k=fs.readSync(fd,b,n,b.length-n,null))) n+=k;
    need(n<=bound,'Retained file exceeds bound: '+name);return b.subarray(0,n);
  } finally {fs.closeSync(fd);}
}
function table(raw) {
  const text=new TextDecoder('utf-8',{fatal:true}).decode(raw);
  const rows=[];let row=[],field='',quoted=false,closed=false,start=true;
  const cell=()=>{row.push(field);field='';closed=false;start=true;};
  for(let i=0;i<text.length;i++) {
    const ch=text[i];
    if(quoted) {
      if(ch==='"') {if(text[i+1]==='"'){field+='"';i++;}else{quoted=false;closed=true;}}
      else field+=ch;
    } else if(ch===',') cell();
    else if(ch==='\r'||ch==='\n') {cell();rows.push(row);row=[];if(ch==='\r'&&text[i+1]==='\n')i++;}
    else {
      need(!closed,'Text after quoted CSV field');
      if(ch==='"'){need(start,'Quote in unquoted CSV field');quoted=true;}
      else field+=ch;start=false;
    }
  }
  need(!quoted,'Unclosed CSV field');
  if(field!==''||row.length||closed){cell();rows.push(row);}
  const header=rows.shift();
  need(header && new Set(header).size===header.length && header.every(x=>x.trim()) && ['trial_id','resource_id','duration'].every(k=>header.includes(k)),'Unique explicit CSV headers required');
  need(rows.length>=1&&rows.length<=16,'Dossier requires1..16 trials');
  return rows.map(r=>{need(r.length===header.length,'Complete CSV row required');return Object.fromEntries(header.map((k,i)=>[k,r[i]]));});
}
// Python-compatible sorted/ensure-ASCII compact JSON for selected0.2 profiles.
// Hash mismatch fails closed if a binary64 spelling is outside this subset.
function pyCompact(x) {
  if(x instanceof NumericToken) {
    if(/^-?\d+$/.test(x.raw))return BigInt(x.raw).toString();
    const n=Number(x.raw);need(Number.isFinite(n),'Finite profile float required');
    if(n===0)return Object.is(n,-0)?'-0.0':'0.0';
    const [mantissa,exponent]=n.toExponential().split('e'),e=Number(exponent);
    if(e>=16||e< -4)return mantissa+'e'+(e<0?'-':'+')+Math.abs(e).toString().padStart(2,'0');
    const v=n.toString();return v.includes('.')?v:v+'.0';
  }
  if(Array.isArray(x))return '['+x.map(pyCompact).join(',')+']';
  const quoted=s=>JSON.stringify(s).replace(/[\u007f-\uffff]/g,c=>'\\u'+c.charCodeAt(0).toString(16).padStart(4,'0'));
  if(object(x)) {
    const compare=(a,b)=>{const aa=Array.from(a,c=>c.codePointAt(0)),bb=Array.from(b,c=>c.codePointAt(0));for(let i=0;i<Math.min(aa.length,bb.length);i++)if(aa[i]!==bb[i])return aa[i]-bb[i];return aa.length-bb.length;};
    return '{'+Object.keys(x).sort(compare).map(k=>quoted(k)+':'+pyCompact(x[k])).join(',')+'}';
  }
  return typeof x==='string'?quoted(x):JSON.stringify(x);
}
function numericSame(a,b) {
  if(a instanceof NumericToken||b instanceof NumericToken)return a instanceof NumericToken&&b instanceof NumericToken&&number(a,'plan number')===number(b,'plan number');
  if(Array.isArray(a)||Array.isArray(b))return Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((v,i)=>numericSame(v,b[i]));
  if(object(a)||object(b))return object(a)&&object(b)&&Object.keys(a).length===Object.keys(b).length&&Object.keys(a).every(k=>own(b,k)&&numericSame(a[k],b[k]));
  return a===b;
}
// Validate the WHOLE composition independently of any selected trial/profile.
async function selections(graph) {
  need(object(graph) && !(own(graph,CORE) && own(graph,CORES)), 'Unambiguous Core projection required');
  const multiple=own(graph,CORES),context=multiple?graph[CORES]:graph[CORE];
  need(object(context)&&context.version==='0.1','Only explicit quantitative Core projections supported; no fallback');
  const entries=multiple?context.selections:[context];
  need(Array.isArray(entries)&&entries.length>=1&&entries.length<=16,'Require1..16 quantitative selections');
  const projections=[],byId=new Map();let total=0;
  for(const entry of entries){
    need(object(entry)&&entry.version==='0.1'&&object(entry.source),'Explicit source selection required');
    const source=entry.source,encoded=source.data;
    need(source.encoding==='base64'&&typeof encoded==='string'&&encoded.length<=4*Math.ceil(4194304/3),'Bounded Core snapshot required');
    const core=Buffer.from(encoded,'base64');total+=core.length;
    need(core.toString('base64')===encoded&&total<=4194304&&number(source.byte_count,'Core byte_count',true)===core.length&&sha(core)===source.sha256,'Core snapshot integrity/combined4MiB mismatch');
    const index=number(entry.representation_index,'representation_index',true);
    const p=await _projectCoreSelection(core,index);
    need(!byId.has(p.subject),'Duplicate selection; repeat its resource ID in trial CSV');
    byId.set(p.subject,{core,index});projections.push(p.projection);
  }
  const expected=multiple?{format:'org.opensmell.experimental.generic-resource-graph',version:'0.1',
    [CORES]:{version:'0.1',selections:projections.map(p=>p[CORE])},resources:projections.map(p=>p.resources[0])}:projections[0];
  need(same(graph,parse(Buffer.from(encode(expected)))),'Source composition differs from complete exact selections');
  return byId;
}
async function prepare(directory, supplied) {
  const root=supplied?null:fs.realpathSync(directory);
  const input=(name,bound)=>{if(!supplied)return read(root,name,bound);const b=supplied[name];need(b&&b.length<=bound,'Missing/oversized prepared file: '+name);return b;};
  const manifestRaw=input('experiment.json',1048576),m=parse(manifestRaw);
  need(object(m)&&m.format==='org.opensmell.experimental.prepared-experiment'&&['0.1','0.2'].includes(m.version)&&m.status==='prepared'&&m.execution==='not_attempted'&&m.experimental===true&&m.physical_validation===false,'Prepared experiment0.1/0.2 required');
  const profileName=m.version==='0.2'?'profiles.json':'profile.json';
  const inputs={'trials.csv':input('trials.csv',65536),'source.osmell':input('source.osmell',8*1048576),[profileName]:input(profileName,1048576)};
  const records=table(inputs['trials.csv']),graph=parse(inputs['source.osmell']),profiles=parse(inputs[profileName]);
  const isScent=own(graph,SCENT);
  need(!isScent||!own(graph,CORE)&&!own(graph,CORES),'Ambiguous Scent/Core conventions');
  const sources=isScent?scentSelections(inputs['source.osmell']):await selections(graph);
  if(m.version==='0.2')need(object(profiles)&&profiles.format==='org.opensmell.experimental.trial-profiles'&&profiles.version==='0.1'&&object(profiles.profiles)&&Object.keys(profiles.profiles).length===records.length&&Object.keys(profiles.profiles).every(id),'Explicit per-trial profile bundle required');
  const ids=new Set(),trials=[],plans=[],files={...inputs};let total=0,size=0;
  for(let i=0;i<records.length;i++) {
    const record=records[i];need(id(record.trial_id)&&!ids.has(record.trial_id),'Unique bounded trial IDs required');ids.add(record.trial_id);
    const text=record.duration.trim();need(/^[+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/.test(text),'Explicit decimal duration required');
    const duration=Number(text);need(Number.isFinite(duration)&&duration>0,'Positive duration required');total+=duration;need(total<=120,'Total duration exceeds120s');
    const selected=m.version==='0.2'?profiles.profiles[record.trial_id]:profiles;need(object(selected),'Explicit trial profile required');
    const profileRaw=m.version==='0.2'?Buffer.from(pyCompact(selected)):inputs[profileName];
    const source=sources.get(record.resource_id);need(source,'Trial must select an explicit composed resource ID');
    const recomputed=isScent?planScentProfile(inputs['source.osmell'],graph,selected,record.resource_id,duration):parse(await planCoreBytes(source.core,profileRaw,{representationIndex:source.index,duration}));
    need(record.resource_id===recomputed.request.resource_id,'Source selection/trial binding mismatch');
    const name='plan-'+String(i+1).padStart(3,'0')+'.json',b=input(name,8*1048576);size+=b.length;need(size<=16*1048576,'Combined plans exceed16MiB');
    const a=parse(b);need(object(a),'Plan artifact object required');
    for(const [k,v]of Object.entries({format:'org.opensmell.experimental.offline-plan',version:'0.1',status:'planned',execution:'not_attempted',capability_basis:'supplied_profile_not_live_device'}))need(a[k]===v,'Unexecuted plan required: '+k);
    need(object(a.source)&&Object.keys(a.source).length===3&&a.source.input==='source.osmell'&&a.source.sha256===sha(inputs['source.osmell'])&&same(a.source.document,graph),'Plan source mismatch');
    need(object(a.profile)&&Object.keys(a.profile).length===3&&a.profile.input===profileName&&a.profile.sha256===sha(profileRaw)&&same(a.profile.document,selected),'Plan profile mismatch or unsupported canonical numeric spelling');
    need(object(a.plan)&&Array.isArray(a.plan.commands),'Plan commands required');
    a.plan.commands.forEach(c=>number(c.channel,'command.channel',true));
    need(numericSame(a.request,recomputed.request)&&numericSame(a.plan,recomputed.plan),'Plan/request differs from recomputed mapping');
    const asFloat=n=>new NumericToken(Object.is(n,-0)?'-0.0':Number.isInteger(n)?n.toFixed(1):n.toString());
    const frame={protocol_version:'0.1',type:'render',duration:asFloat(number(a.plan.duration,'frame duration')),commands:a.plan.commands.map(c=>({channel:new NumericToken(String(number(c.channel,'frame channel',true))),intensity:asFloat(number(c.intensity,'frame intensity'))}))};
    need(Buffer.byteLength(pyCompact(frame))<=1024,'Prepared plan exceeds existing1024-byte frame bound');
    const expectedTrial={ordinal:parse(Buffer.from(String(i+1))),record,table_sha256:sha(inputs['trials.csv'])};
    need(same(a[TRIAL],expectedTrial),'Plan trial/table binding mismatch');
    need(same(a.limitations,['Caller mapping and supplied capabilities; no command, observed execution or odor result.']),'Plan limitation binding mismatch');
    const trial={ordinal:i+1,trial_id:record.trial_id,record,plan_file:name};trials.push(trial);
    plans.push({bytes:b,plan:JSON.parse(encode(recomputed.plan)),trial});files[name]=b;
  }
  if(m.version==='0.2')need(Object.keys(profiles.profiles).every(k=>ids.has(k)),'Profiles must match all and only trials');
  need(numericSame(m.trials,parse(Buffer.from(JSON.stringify(trials))))&&number(m.total_requested_duration,'total duration')===total,'Manifest trial order/total mismatch');
  need(object(m.files)&&Object.keys(m.files).length===Object.keys(files).length&&Object.keys(files).every(k=>own(m.files,k)),'Exact retained file inventory required');
  for(const [name,b]of Object.entries(files)){const entry=m.files[name];need(object(entry)&&entry.sha256===sha(b)&&number(entry.byte_count,'file byte_count',true)===b.length,'File hash/size mismatch: '+name);}
  return {plans,context:{manifest:snapshot(manifestRaw),retained_inputs:Object.fromEntries(Object.entries(inputs).map(([k,b])=>[k,snapshot(b)])),trial_order:trials},total};
}
/** Explicit policy bytes per trial; no implicit selection or table generation. */
async function prepareScentExperiment(tableInput,graphInput,policies,directory) {
  const {bytes}=require('./json.cjs'),{planScentBytes}=require('./scent.cjs');
  const tableRaw=bytes(tableInput,65536),graphRaw=bytes(graphInput,1048576);
  need(object(policies)&&Object.keys(policies).length>=1&&Object.keys(policies).length<=16&&Object.keys(policies).every(id),'Explicit1..16 trial-ID policy byte inputs required');
  const profiles=Object.fromEntries(Object.entries(policies).map(([k,b])=>[k,parse(planScentBytes(graphRaw,b)).profile.document]));
  const bundle=Buffer.from(encode({format:'org.opensmell.experimental.trial-profiles',version:'0.1',profiles})+'\n');
  return prepareExperimentProfiles(tableRaw,graphRaw,bundle,directory);
}
/** Passive compiler for the same per-trial0.2 contract consumed below. */
async function prepareExperimentProfiles(tableInput,graphInput,profilesInput,directory) {
  const {bytes}=require('./json.cjs');
  const tableRaw=bytes(tableInput,65536),graphRaw=bytes(graphInput,8*1048576),profilesRaw=bytes(profilesInput,1048576);
  need(typeof directory==='string'&&directory.length>0,'Explicit new output directory required');
  const records=table(tableRaw),graph=parse(graphRaw),bundle=parse(profilesRaw);
  need(object(bundle)&&bundle.format==='org.opensmell.experimental.trial-profiles'&&bundle.version==='0.1'&&object(bundle.profiles),'Explicit trial-profiles0.1 required');
  const isScent=own(graph,SCENT);
  need(!isScent||!own(graph,CORE)&&!own(graph,CORES),'Ambiguous Scent/Core conventions');
  const sources=isScent?scentSelections(graphRaw):await selections(graph);
  const files={'trials.csv':tableRaw,'source.osmell':graphRaw,'profiles.json':profilesRaw},trials=[];let total=0;
  for(let i=0;i<records.length;i++) {
    const record=records[i],selected=bundle.profiles[record.trial_id],text=record.duration.trim();
    need(/^[+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/.test(text),'Explicit decimal duration required');
    const duration=Number(text);need(Number.isFinite(duration)&&duration>0,'Positive duration required');total+=duration;need(total<=120,'Total duration exceeds120s');
    const source=sources.get(record.resource_id);need(source&&object(selected),'Explicit source/profile for every trial required');
    const profileRaw=Buffer.from(pyCompact(selected));
    const recomputed=isScent?planScentProfile(graphRaw,graph,selected,record.resource_id,duration):parse(await planCoreBytes(source.core,profileRaw,{representationIndex:source.index,duration}));
    const name='plan-'+String(i+1).padStart(3,'0')+'.json';
    const artifact={format:'org.opensmell.experimental.offline-plan',version:'0.1',status:'planned',execution:'not_attempted',capability_basis:'supplied_profile_not_live_device',
      source:{input:'source.osmell',sha256:sha(graphRaw),document:graph},profile:{input:'profiles.json',sha256:sha(profileRaw),document:selected},
      request:recomputed.request,plan:recomputed.plan,
      [TRIAL]:{ordinal:i+1,record,table_sha256:sha(tableRaw)},
      limitations:['Caller mapping and supplied capabilities; no command, observed execution or odor result.']};
    files[name]=Buffer.from(encode(artifact)+'\n');trials.push({ordinal:i+1,trial_id:record.trial_id,record,plan_file:name});
  }
  const manifest={format:'org.opensmell.experimental.prepared-experiment',version:'0.2',status:'prepared',experimental:true,execution:'not_attempted',physical_validation:false,
    total_requested_duration:total,trials,files:Object.fromEntries(Object.entries(files).map(([k,b])=>[k,{sha256:sha(b),byte_count:b.length}])),
    limits:['CSV order is caller design, not randomized or scientifically validated.','Preparation is passive; separate explicit invocation required for execution.','Hashes identify bytes, not authenticity or measured odor.']};
  files['experiment.json']=Buffer.from(encode(manifest)+'\n');
  // Reuse the whole consumer preflight in memory, before ANY output mutation.
  await prepare(null,files);
  fs.mkdirSync(directory); // exclusive; parent must already exist
  fs.writeFileSync(path.join(directory,'experiment.json'),' {"status":"incomplete","execution":"not_attempted"}\n',{flag:'wx'});
  for(const [name,b] of Object.entries(files))if(name!=='experiment.json')fs.writeFileSync(path.join(directory,name),b,{flag:'wx'});
  fs.writeFileSync(path.join(directory,'experiment.pending'),files['experiment.json'],{flag:'wx'});
  fs.renameSync(path.join(directory,'experiment.pending'),path.join(directory,'experiment.json'));
  return JSON.parse(encode(manifest));
}
async function loadPreparedExperiment(directory) {
  const p=await prepare(directory);
  return {trials:copy(p.context.trial_order),totalRequestedDuration:p.total,context:copy(p.context),plans:p.plans.map(s=>Uint8Array.from(s.bytes))};
}
function live(plan,caps) {
  need(plan.duration>=caps.min_duration&&plan.duration<=caps.max_duration,'Live duration mismatch');
  for(const c of plan.commands){const found=caps.channels.find(x=>x.channel===c.channel);need(found&&c.intensity>=found.min_intensity&&c.intensity<=found.max_intensity,'Live capability mismatch');}
}
async function runPreparedExperiment(directory,connect,{expectedDeviceId,onProgress,stopRequested}={}) {
  need(typeof connect==='function'&&id(expectedDeviceId),'Explicit lazy client factory and expected device ID required');
  need(onProgress===undefined||typeof onProgress==='function','Progress callback required');
  need(stopRequested===undefined||typeof stopRequested==='function','Stop callback required');
  const p=await prepare(directory); // all source/profile/CSV/plan checks before factory
  const report={format:'org.opensmell.experimental.node-experiment',version:'0.1',experimental:true,physical_validation:false,status:'incomplete',stop_requested:false,prepared_experiment:p.context,
    scope:'Explicit trusted software client; observed software state is not measured odor',
    steps:p.plans.map(s=>({...s.trial,input:snapshot(s.bytes),state:'not_attempted'}))};
  const save=async()=>{if(onProgress)await onProgress(copy(report));};
  await save();let client,active=-1;
  try {
    client=await connect();need(client&&client.deviceId===expectedDeviceId,'Unexpected software device ID');
    const caps=client.capabilities;need(object(caps)&&Array.isArray(caps.channels),'Live capabilities required');
    p.plans.forEach(s=>live(s.plan,caps)); // late incompatibility refuses before first render
    report.capabilities=caps;
    for(let i=0;i<p.plans.length;i++){
      if(stopRequested&&await stopRequested(copy(report))){report.stop_requested=true;report.status='stopped';break;}
      active=i;const step=report.steps[i];step.request_id=randomUUID();step.state='pending';await save();
      let run=await client.render(p.plans[i].plan,{requestId:step.request_id});
      step.execution=run;step.state=run.state;await save();
      const deadline=performance.now()+p.plans[i].plan.duration*1000+2000;let cancelled=false;
      while(['accepted','running'].includes(run.state)){
        if(stopRequested&&await stopRequested(copy(report))){cancelled=true;report.stop_requested=true;run=await client.stop(run.execution_id);}
        else if(performance.now()>deadline){client.close();run=client.execution;}
        else{await new Promise(r=>setTimeout(r,20));run=await client.status(run.execution_id);}
        step.execution=run;step.state=run.state;await save();
      }
      if(run.state!=='completed'){report.status=run.state;break;}
      if(cancelled){report.status='stopped';break;}
      active=-1;
      if(i===p.plans.length-1)report.status='completed';
    }
  } catch(error) {
    report.status=active<0?'incompatible':'unknown';report.detail=String(error.message);
  } finally {
    if(client){client.close();if(active>=0&&['pending','accepted','running'].includes(report.steps[active].state)){
      const current=client.execution,step=report.steps[active];
      if(current&&current.request_id===step.request_id){step.state=current.state;step.execution=current;report.status=current.state;}
      else{step.state='not_attempted';delete step.execution;report.status='incomplete';}
    }}
  }
  await save();return report;
}
module.exports={loadPreparedExperiment,runPreparedExperiment,prepareExperimentProfiles,prepareScentExperiment};
