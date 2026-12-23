'use strict';
// Independent passive numeric Observation/Node receipt profile. No transport.
const {own,object,string,need,sha,bytes,parse,encode,number,same}=require('./json.cjs');
const {loadPreparedExperiment}=require('./experiment.cjs');
const limits=require('./analysis-limits.json');
const norm=x=>parse(Buffer.from(encode(x)));
const snapshot=b=>({encoding:'base64',data:Buffer.from(b).toString('base64'),sha256:sha(b),byte_count:b.length});
const nonblank=x=>string(x)&&Array.from(x).some(c=>!/[\t-\r\x1c-\x20\x85\xa0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]/u.test(c));
const identity=x=>nonblank(x)&&Array.from(x).length<=128;
const pySort=(a,b)=>{const aa=Array.from(a,c=>c.codePointAt(0)),bb=Array.from(b,c=>c.codePointAt(0));for(let i=0;i<Math.min(aa.length,bb.length);i++)if(aa[i]!==bb[i])return aa[i]-bb[i];return aa.length-bb.length;};
function bindingsCSV(raw){
 const text=new TextDecoder('utf-8',{fatal:true}).decode(raw),rows=[];let row=[],field='',quoted=false,closed=false,start=true;
 const cell=()=>{row.push(field);field='';closed=false;start=true;};
 for(let i=0;i<text.length;i++){
  const ch=text[i];
  if(quoted){if(ch==='"'){if(text[i+1]==='"'){field+='"';i++;}else{quoted=false;closed=true;}}else field+=ch;}
  else if(ch===',')cell();
  else if(ch==='\r'||ch==='\n'){cell();rows.push(row);row=[];if(ch==='\r'&&text[i+1]==='\n')i++;}
  else{need(!closed,'Text after quoted field');if(ch==='"'){need(start,'Quote in unquoted field');quoted=true;}else field+=ch;start=false;}
 }
 need(!quoted,'Unclosed CSV field');if(field!==''||row.length||closed){cell();rows.push(row);}
 const header=rows.shift();need(header&&new Set(header).size===header.length&&header.every(nonblank)&&['trial_id','observation_id'].every(k=>header.includes(k)),'Unique explicit binding headers required');
 need(rows.length<=4096,'Bindings exceed4096 records');
 return rows.map(r=>{need(r.length===header.length,'Complete binding row required');const record=Object.fromEntries(header.map((k,i)=>[k,r[i]]));need(identity(record.trial_id)&&identity(record.observation_id),'Explicit1..128 character IDs required');return record;});
}
function projection(raw){
 const doc=parse(raw);need(object(doc)&&!own(doc,'opensmell')&&doc.format==='org.opensmell.experimental.generic-resource-graph'&&doc.version==='0.1'&&Array.isArray(doc.resources)&&doc.resources.length<=4096,'Bounded generic ResourceGraph0.1 required');
 const resources=new Map(),measurements=[],observations=[],issues=[],digest=sha(raw);
 const ref=x=>need(object(x)&&nonblank(x.resource_id),'Explicit reference required');
 const identifiers=r=>{if(own(r,'identifiers'))need(Array.isArray(r.identifiers)&&r.identifiers.every(x=>object(x)&&nonblank(x.scheme)&&nonblank(x.value)),'Invalid identifiers');};
 for(const r of doc.resources){
  need(object(r)&&nonblank(r.id)&&!resources.has(r.id)&&!own(r,'type_version')&&['stimulus','observation'].includes(r.type),'Only distinct legacy stimulus/untargeted quantitative observation resources supported');resources.set(r.id,r);identifiers(r);
  if(r.type==='stimulus'){
   if(r.source!=null)ref(r.source);
   if(own(r,'conditions'))need(Array.isArray(r.conditions)&&r.conditions.every(c=>object(c)&&nonblank(c.property)&&own(c,'value')&&(c.unit==null||nonblank(c.unit))),'Invalid stimulus conditions');
  }else{ref(r.stimulus);need(r.target==null,'Targeted observations unsupported by this profile');if(own(r,'context'))need(object(r.context),'Observation context object required');need(!own(r,'results')||Array.isArray(r.results),'Observation results array required');}
 }
 for(const [index,r] of doc.resources.entries()){
  if(r.type!=='observation')continue;
  const path='/resources/'+index,before=measurements.length,sid=r.stimulus.resource_id;
  if(resources.get(sid)?.type!=='stimulus')issues.push({path:path+'/stimulus',code:'unresolved_context_reference',detail:'Referenced stimulus is unavailable; ID retained without inferred context'});
  for(const [ri,result] of (r.results||[]).entries()){
   need(object(result)&&object(result.scheme)&&result.scheme.id==='org.opensmell.perceptual.measurements'&&result.scheme.version==='0.1'&&object(result.data)&&Array.isArray(result.data.measurements)&&result.data.measurements.length>0,'Only nonempty valid perceptual measurements0.1 results supported');
   for(const [mi,m] of result.data.measurements.entries()){
    need(object(m)&&nonblank(m.property)&&object(m.scale),'Explicit property/value/scale required');
    const v=number(m.value,'measurement.value'),lo=number(m.scale.min,'scale.min'),hi=number(m.scale.max,'scale.max');
    need(lo<hi&&lo<=v&&v<=hi&&(!own(m,'unit')||m.unit===null||nonblank(m.unit)),'Invalid measurement/scale/unit');
    need(measurements.length<16384,'Measurements exceed16384 rows');
    measurements.push({source_sha256:digest,observation_id:r.id,stimulus_id:sid,target_id:null,result_index:ri,measurement_index:mi,source_path:path+'/results/'+ri+'/data/measurements/'+mi,property:m.property,value:m.value,scale_min:m.scale.min,scale_max:m.scale.max,unit:m.unit??null,unit_presence:!own(m,'unit')?'missing':m.unit===null?'null':'value'});
   }
  }
  observations.push({observation_id:r.id,stimulus_id:sid,target_id:null,measurement_count:measurements.length-before,source_path:path});
 }
 return {format:'org.opensmell.experimental.observation-table',version:'0.1',experimental:true,status:issues.length?'partial':'projected',execution:'not_attempted',physical_validation:false,source:snapshot(raw),tables:{measurements,categorical:[],observations},context:doc,coverage:{issues,measurement_count:measurements.length,categorical_count:0,observation_count:observations.length},limits:limits.observation};
}
function receiptSteps(report,p,issue){
 need(object(report)&&report.format==='org.opensmell.experimental.node-experiment'&&report.version==='0.1'&&report.experimental===true&&report.physical_validation===false&&string(report.status),'Node experiment0.1 report required');
 const retained=report.prepared_experiment;need(object(retained)&&Object.keys(p.context).every(k=>same(retained[k],norm(p.context[k]))),'Report/dossier context differs');
 const steps=report.steps;need(Array.isArray(steps)&&steps.length===p.plans.length,'One Node step per trial required');
 const requests=new Set(),executions=new Set(),terminal=new Set(['completed','stopped','rejected','unknown','not_attempted']);
 for(const [i,s] of steps.entries()){
  const trial=p.context.trial_order[i];
  need(object(s)&&['ordinal','trial_id','record','plan_file'].every(k=>same(s[k],norm(trial[k])))&&same(s.input,norm(snapshot(p.plans[i])))&&string(s.state),'Node step/trial/original plan differs');
  const state=s.state,request=s.request_id??null,execution=s.execution??null;
  if(request!==null){need(identity(request)&&!requests.has(request),'Invalid or repeated request ID');requests.add(request);}
  if(execution===null)need(!['accepted','running','completed','stopped','rejected','unknown'].includes(state)&&(state!=='pending'||identity(request)),'Execution declaration missing');
  else{
   need(state!=='not_attempted'&&object(execution)&&execution.state===state&&identity(request)&&execution.request_id===request,'Inconsistent execution/request/state');
   const eid=execution.execution_id??null;
   if(eid!==null){need(identity(eid)&&!executions.has(eid),'Invalid or repeated execution ID');executions.add(eid);}
   if(['accepted','running','completed','stopped'].includes(state))need(identity(eid),'Correlated execution ID required');
   if(state==='rejected')need(eid===null,'Rejected render cannot declare execution ID');
   const obs=execution.observation??null;
   if(obs!==null)need(object(obs)&&obs.execution_id===eid&&obs.profile==='local-simulator-lifecycle-v1','Uncorrelated lifecycle observation');
   if(['running','completed','stopped'].includes(state))need(object(obs)&&obs.state===state&&obs.execution_id===eid,'Contradictory lifecycle observation');
  }
  if(!terminal.has(state))issue('unfinished_or_uninterpreted_receipt',{trial_id:trial.trial_id,state});
 }
 if(report.status==='completed')need(steps.every(s=>s.state==='completed'),'Completed report requires all steps completed');
 if(!terminal.has(report.status)&&report.status!=='incompatible')issue('unfinished_report',{declared_status:report.status});
 return steps;
}
async function analyzeExperiment(directory,reportInput,observationsInput,bindingsInput){
 const reportRaw=bytes(reportInput,8*1048576),obsRaw=bytes(observationsInput,1048576),bindRaw=bytes(bindingsInput,65536);
 const p=await loadPreparedExperiment(directory),report=parse(reportRaw),projected=projection(obsRaw),issues=[...projected.coverage.issues.map(i=>({scope:'observations',...i}))];
 const issue=(code,details={})=>issues.push({scope:'join',code,...details});
 const steps=receiptSteps(report,p,issue);if(report.status!=='completed')issue('sequence_not_completed',{declared_status:report.status});
 const records=bindingsCSV(bindRaw),trialIds=new Set(p.context.trial_order.map(t=>t.trial_id)),obsIds=new Set(projected.tables.observations.map(o=>o.observation_id)),counts=new Map();
 records.forEach(r=>counts.set(r.observation_id,(counts.get(r.observation_id)||0)+1));
 const selected=new Map(),bindings=[];
 records.forEach((record,index)=>{const trial=record.trial_id,obs=record.observation_id,problems=[];
  if(!trialIds.has(trial))problems.push('unmatched_trial');if(!obsIds.has(obs))problems.push('unmatched_observation');if(counts.get(obs)!==1)problems.push('ambiguous_observation_binding');
  problems.forEach(code=>issue(code,{binding_index:index,trial_id:trial,observation_id:obs}));
  bindings.push({binding_index:index,record,status:problems.length?'unmatched_or_ambiguous':'joined'});if(!problems.length)selected.set(obs,{trial,index,record});
 });
 const trials=p.context.trial_order.map((t,i)=>{const matched=[...selected].filter(([o,b])=>b.trial===t.trial_id).map(([o])=>o);if(!matched.length)issue('trial_without_observation',{trial_id:t.trial_id});const s=steps[i];return {ordinal:t.ordinal,trial_id:t.trial_id,caller_record:t.record,receipt_state:s.state,request_id:s.request_id??null,execution_id:s.execution?.execution_id??null,observation_ids:matched};});
 [...obsIds].filter(o=>!selected.has(o)).sort(pySort).forEach(o=>issue('observation_without_trial',{observation_id:o}));
 const byTrial=new Map(trials.map(t=>[t.trial_id,t]));
 const measurements=projected.tables.measurements.filter(r=>selected.has(r.observation_id)).map(r=>{const b=selected.get(r.observation_id),t=byTrial.get(b.trial);return {...r,trial_id:b.trial,ordinal:t.ordinal,receipt_state:t.receipt_state,binding_index:b.index,binding_record:b.record};}).sort((a,b)=>a.ordinal-b.ordinal);
 trials.forEach(t=>{t.measurement_count=measurements.filter(r=>r.trial_id===t.trial_id).length;t.categorical_count=0;});
 for(const obs of selected.keys())if(!projected.tables.measurements.some(r=>r.observation_id===obs))issue('observation_without_projected_results',{observation_id:obs});
 const result={format:'org.opensmell.experimental.trial-analysis',version:'0.1',experimental:true,status:issues.length?'partial':'joined',execution:'not_attempted',physical_validation:false,inputs:{execution_report:snapshot(reportRaw),observations:snapshot(obsRaw),bindings:snapshot(bindRaw),prepared_experiment:p.context},tables:{trials,measurements,categorical:[],bindings},observation_projection:projected,coverage:{issues},limits:limits.analysis};
 const output=Buffer.from(encode(result)+'\n');need(output.length<=32*1048576,'Analysis exceeds32MiB');return Uint8Array.from(output);
}
module.exports={analyzeExperiment};
