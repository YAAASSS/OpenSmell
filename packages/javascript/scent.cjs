'use strict';
// Independent bounded MPEG-V2010 projection + literal-policy verification.
// Shared source projection; not an XSD validator or device chooser.
const {createHash}=require('node:crypto');
const {SaxesParser}=require('./vendor/saxes/saxes.js');
const {own,NumericToken,object,string,need,sha,parse,encode,number,same}=require('./json.cjs');
const KEY='org.opensmell.experimental.mpegv-scent-import';
const TYPE='org.opensmell.experimental.scent-effect-description';
const SEDL='urn:mpeg:mpeg-v:2010:01-SEDL-NS',SEV='urn:mpeg:mpeg-v:2010:01-SEV-NS';
const XSI='http://www.w3.org/2001/XMLSchema-instance';
const norm=x=>parse(Buffer.from(encode(x)));
const snapshot=b=>({encoding:'base64',data:b.toString('base64'),sha256:sha(b),byte_count:b.length});
function recover(s,limit){
  need(object(s)&&s.encoding==='base64'&&typeof s.data==='string'&&s.data.length<=4*Math.ceil(limit/3),'Bounded source snapshot required');
  const b=Buffer.from(s.data,'base64');
  need(b.length<=limit&&same(s,norm(snapshot(b))),'Canonical snapshot/hash/size required');return b;
}
const whole=(re,s)=>typeof s==='string'&&re.exec(s)?.[0]===s;
const pySpace=/[\t-\r\x1c-\x20\x85\xa0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]/u;
function numeric(s){need(typeof s==='string'&&s.length<=64&&whole(/[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?/,s)&&Number.isFinite(Number(s)),'Finite decimal XML token required');return Number(s);}
function uuid(name){
  const ns=Buffer.from('6ba7b8119dad11d180b400c04fd430c8','hex');
  const b=createHash('sha1').update(ns).update(name).digest().subarray(0,16);b[6]=(b[6]&15)|80;b[8]=(b[8]&63)|128;
  const h=b.toString('hex');return 'urn:uuid:'+h.slice(0,8)+'-'+h.slice(8,12)+'-'+h.slice(12,16)+'-'+h.slice(16,20)+'-'+h.slice(20);
}
function xmlTree(raw){
  need(raw.length<=262144,'XML exceeds256KiB');
  const text=new TextDecoder('utf-8',{fatal:true}).decode(raw);
  const parser=new SaxesParser({xmlns:true}),stack=[];let root,count=0;
  parser.on('error',e=>{throw e;});parser.on('doctype',()=>{throw Error('DTD/entities unsupported');});
  parser.on('xmldecl',d=>need(d.version==='1.0'&&(!d.encoding||d.encoding.toLowerCase()==='utf-8'),'Only XML1.0 UTF-8 supported'));
  parser.on('opentag',tag=>{
    need(++count<=4096&&stack.length<32,'XML structure exceeds profile bounds');
    const scope={...(stack.length?stack[stack.length-1].scope:{}),...tag.ns};
    need(Object.keys(scope).length<=64,'Namespace scope exceeds64 bindings');
    const attrs=Object.create(null);
    for(const a of Object.values(tag.attributes))if(a.uri!=='http://www.w3.org/2000/xmlns/')attrs[a.uri?'{'+a.uri+'}'+a.local:a.local]=a.value;
    need(Object.keys(attrs).length<=64,'Too many attributes');
    const node={tag:tag.uri?'{'+tag.uri+'}'+tag.local:tag.local,attrs,scope,children:[],text:''};
    if(stack.length)stack[stack.length-1].children.push(node);else{need(!root,'One XML root required');root=node;}
    stack.push(node);
  });
  const chars=t=>{if(stack.length)stack[stack.length-1].text+=t;};
  parser.on('text',chars);parser.on('cdata',chars);parser.on('closetag',()=>stack.pop());
  parser.write(text).close();need(root,'XML root required');return root;
}
function projectScent(xml,decl,ids){
  const d=parse(decl);
  need(object(d)&&['source_name','license','reference'].every(k=>string(d[k])&&Array.from(d[k]).some(ch=>!pySpace.test(ch))),'Explicit source declaration required');
  need(Array.isArray(ids)&&ids.length>=1&&ids.length<=16&&new Set(ids).size===ids.length&&ids.every(x=>whole(/[A-Za-z_][A-Za-z0-9_.-]{0,127}/,x)),'Explicit distinct effect IDs required');
  const root=xmlTree(xml);
  need(root.tag==='{'+SEDL+'}SEM'&&Object.keys(root.attrs).every(k=>k==='{'+XSI+'}schemaLocation'),'Untimed SEM root required');
  const found=new Map();
  const walk=n=>{if(own(n.attrs,'id')){need(!found.has(n.attrs.id),'Ambiguous duplicate XML id');found.set(n.attrs.id,n);}n.children.forEach(walk);};walk(root);
  const resources=ids.map(identity=>{
    const n=found.get(identity);need(n&&root.children.includes(n)&&n.tag==='{'+SEDL+'}Effect','Select direct SEM Effect');
    need(!n.children.length&&!Array.from(n.text).some(ch=>!pySpace.test(ch)),'Selected effect children/text unsupported');
    const a=n.attrs;
    need(Object.keys(a).every(k=>['id','activate','scent','intensity-value','intensity-range','{'+XSI+'}type'].includes(k)),'Selected timing/unit/extension attribute unsupported');
    const q=(a['{'+XSI+'}type']||'').split(':');
    need((q.length===2?n.scope[q[0]]:q.length===1?n.scope['']:null)===SEV&&q[q.length-1]==='ScentType','Selected type must be ScentType in SEV2010');
    need(typeof a.scent==='string'&&Array.from(a.scent).length<=2048&&whole(/[A-Za-z][A-Za-z0-9+.-]*:[\s\S]+/,a.scent)&&!pySpace.test(a.scent),'Explicit absolute scent URI required');
    need(['true','false','1','0'].includes(a.activate),'Explicit activate boolean required');
    if(own(a,'intensity-value'))numeric(a['intensity-value']);
    if(own(a,'intensity-range')){
      const bounds=a['intensity-range'].split(/[\t-\r\x1c-\x20\x85\xa0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+/u).filter(x=>x!=='');
      need(bounds.length===2&&numeric(bounds[0])<numeric(bounds[1]),'Ordered source intensity range required');
      if(own(a,'intensity-value'))need(numeric(bounds[0])<=numeric(a['intensity-value'])&&numeric(a['intensity-value'])<=numeric(bounds[1]),'Source intensity outside declared range');
    }
    return {id:uuid('https://opensmell.org/experimental/mpegv2010/'+sha(xml)+'/'+sha(decl)+'/'+identity),type:TYPE,type_version:'0.1',source_effect_id:identity,attributes:a,timing:'absent',intensity_unit:'unspecified',interpretation:'Source intent only; no command, measured odor or chemical identity'};
  });
  return {format:'org.opensmell.experimental.generic-resource-graph',version:'0.1',resources,
    [KEY]:{version:'0.1',profile:'mpegv2010-flat-untimed-scent',effect_ids:ids,xml:snapshot(xml),declaration:snapshot(decl)}};
}
function importScentBytes(xmlInput,declarationInput,effectIds){
  const {bytes}=require('./json.cjs');
  const xml=bytes(xmlInput,262144),decl=bytes(declarationInput,65536);
  // Only projected strings and snapshot byte counts are serialized here. Opaque
  // declaration fields remain in their exact original snapshot, never rounded.
  const doc=projectScent(xml,decl,effectIds);
  const output=Buffer.from(JSON.stringify(doc,null,2).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0'))+'\n');
  need(output.length<=1048576,'Scent graph exceeds1MiB');return Uint8Array.from(output);
}
function scentSelections(raw){
  need(raw.length<=1048576,'Scent graph exceeds1MiB');const graph=parse(raw);
  need(object(graph)&&!own(graph,'opensmell'),'Scent projection required');const c=graph[KEY];
  need(object(c)&&c.version==='0.1'&&c.profile==='mpegv2010-flat-untimed-scent','Scent projection0.1 required');
  const expected=projectScent(recover(c.xml,262144),recover(c.declaration,65536),c.effect_ids);
  for(const k of ['format','version','resources',KEY])need(same(graph[k],norm(expected[k])),'Scent projection/source differs: '+k);
  return new Map(expected.resources.map(r=>[r.id,r]));
}
function literalPlan(p){
  const caps=p.capabilities;
  need(object(caps)&&caps.protocol_version==='0.1'&&caps.type==='capabilities'&&string(caps.device_id)&&Array.isArray(caps.channels),'Explicit supplied capabilities required');
  const min=number(caps.min_duration,'min_duration'),max=number(caps.max_duration,'max_duration'),duration=number(p.duration,'policy duration');
  need(min>0&&min<=max&&min<=duration&&duration<=max,'Policy duration outside capabilities');
  const channels=new Map();
  for(const c of caps.channels){need(object(c),'Capability channel required');const id=number(c.channel,'channel',true),lo=number(c.min_intensity,'min'),hi=number(c.max_intensity,'max');need(!channels.has(id)&&0<=lo&&lo<=hi&&hi<=1,'Invalid capability channel');channels.set(id,{lo,hi});}
  need(Array.isArray(p.commands)&&p.commands.length>=1&&p.commands.length<=16,'Literal1..16 commands required');
  const used=new Set(),commands=p.commands.map(c=>{
    need(object(c)&&Object.keys(c).length===2&&own(c,'channel')&&own(c,'intensity'),'Literal channel/intensity only');
    const id=number(c.channel,'command.channel',true),v=number(c.intensity,'command.intensity'),cap=channels.get(id);
    need(!used.has(id)&&cap&&0<=v&&v<=1&&cap.lo<=v&&v<=cap.hi,'Duplicate/unsupported command or intensity');used.add(id);return {channel:id,intensity:v};
  });return {commands,duration,extra:{}};
}
function planScentProfile(graphRaw,graph,profile,resourceId,duration){
  need(object(profile)&&profile.format==='org.opensmell.experimental.mapping-profile'&&profile.version==='0.1'&&profile.mapper==='scent-literal','Explicit Scent mapping profile0.1 required');
  const prepared=recover(profile.prepared,2*1048576),doc=parse(prepared);
  need(object(doc),'Prepared Scent plan required');
  const source=recover(doc.source,1048576),policy=recover(doc.policy,65536),p=parse(policy);
  need(object(p)&&p.format==='org.opensmell.experimental.scent-plan-policy'&&p.version==='0.1'&&p.source_sha256===sha(source),'Scent policy/source binding mismatch');
  const selected=[...scentSelections(source).values()].filter(e=>e.source_effect_id===p.effect_id);
  need(selected.length===1&&selected[0].attributes.scent===p.scent_uri&&['true','1'].includes(selected[0].attributes.activate),'Explicit active selected effect/URI required');
  need(p.value_policy==='literal-commands-ignore-source-intensity','Literal value policy required');
  const plan=literalPlan(p);
  const expected={format:'org.opensmell.experimental.scent-plan',version:'0.1',source:snapshot(source),policy:snapshot(policy),plan,selection:{effect_id:p.effect_id,scent_uri:p.scent_uri},interpretation:'Caller application policy only; not odor reproduction or execution evidence'};
  // Python converts interpreted duration/intensities to floats. Compare their
  // numeric values here; exact source/policy snapshots keep all original tokens.
  const numericValue=x=>x instanceof NumericToken?number(x,'prepared interpreted value'):Array.isArray(x)?x.map(numericValue):object(x)?Object.fromEntries(Object.keys(x).sort().map(k=>[k,numericValue(x[k])])):x;
  for(const k of Object.keys(expected)){
    if(k==='plan')need(JSON.stringify(numericValue(doc[k]))===JSON.stringify(numericValue(plan)),'Prepared Scent plan differs from policy');
    else need(same(doc[k],norm(expected[k])),'Prepared Scent plan/source/policy mismatch: '+k);
  }
  need(same(parse(source),graph),'Prepared Scent graph differs from dossier original bytes');
  need(same(profile.capabilities,p.capabilities),'Profile capabilities differ from policy');
  need(resourceId===selected[0].id&&duration===plan.duration,'Scent request selection/duration differs from policy');
  return norm({request:{resource_id:resourceId,duration},plan});
}
function planScentBytes(sourceInput,policyInput){
  const {bytes}=require('./json.cjs');
  const source=bytes(sourceInput,1048576),policy=bytes(policyInput,65536),p=parse(policy);
  need(object(p)&&p.format==='org.opensmell.experimental.scent-plan-policy'&&p.version==='0.1'&&p.source_sha256===sha(source),'Scent policy/source binding mismatch');
  const selected=[...scentSelections(source).values()].filter(e=>e.source_effect_id===p.effect_id);
  need(selected.length===1,'Explicit imported effect selection required');
  const plan=literalPlan(p);
  const prepared=Buffer.from(encode({format:'org.opensmell.experimental.scent-plan',version:'0.1',source:snapshot(source),policy:snapshot(policy),plan,selection:{effect_id:p.effect_id,scent_uri:p.scent_uri},interpretation:'Caller application policy only; not odor reproduction or execution evidence'})+'\n');
  need(prepared.length<=2*1048576,'Prepared Scent plan exceeds2MiB');
  const profile=norm({format:'org.opensmell.experimental.mapping-profile',version:'0.1',mapper:'scent-literal',prepared:snapshot(prepared),capabilities:p.capabilities});
  const request={resource_id:selected[0].id,duration:plan.duration};
  // Reuse the consumer's whole reconstruction, including active/URI/value policy.
  planScentProfile(source,parse(source),profile,request.resource_id,request.duration);
  const profileRaw=Buffer.from(encode(profile)+'\n');
  const artifact={format:'org.opensmell.experimental.offline-plan',version:'0.1',status:'planned',execution:'not_attempted',capability_basis:'supplied_profile_not_live_device',
    source:{input:'retained-scent-graph',sha256:sha(source),document:parse(source)},
    profile:{input:'derived-scent-profile (Node lossless JSON serialization)',sha256:sha(profileRaw),document:profile},request,plan,
    limitations:['Explicit caller literal policy only; not source intensity normalization, execution or measured odor.','Interpreted values use the conservative safe binary64 subset. Derived profile digest identifies Node serialization; exact original source/policy bytes are retained.']};
  const output=Buffer.from(encode(artifact)+'\n');need(output.length<=8*1048576,'Offline plan exceeds8MiB');return Uint8Array.from(output);
}
module.exports={importScentBytes,KEY,scentSelections,planScentProfile,planScentBytes};
