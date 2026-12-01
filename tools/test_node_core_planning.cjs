"use strict";
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {planCoreBytes} = require('../packages/javascript/planning.cjs');
const core=fs.readFileSync('examples/core_perceptual_only.osmell'), rawProfile=fs.readFileSync('examples/offline_core_perceptual_profile.json');
const clone=()=>JSON.parse(rawProfile);
const input=()=>JSON.parse(core);
const encoded=x=>Buffer.from(JSON.stringify(x));
(async()=>{
  let cases=0;
  for(const [index,flower] of [[0,.25],[1,.75]]) {
    const bytes=await planCoreBytes(core,rawProfile,{representationIndex:index,duration:5});
    const plan=JSON.parse(Buffer.from(bytes));
    assert.deepEqual(plan.plan.commands,[{channel:0,intensity:flower},{channel:1,intensity:.5},{channel:2,intensity:1}]);
    const context=plan.source.document['org.opensmell.experimental.core-perceptual-selection'];
    assert.deepEqual(Buffer.from(context.source.data,'base64'),core);cases++;
  }
  const odd=Buffer.from(core.toString().replaceAll('36893488147419103232','36893488147419103233').replaceAll('1180591620717411303424','1180591620717411303425'));
  const preserved=Buffer.from(await planCoreBytes(odd,rawProfile,{representationIndex:0,duration:5}));
  assert(preserved.includes(Buffer.from('36893488147419103233')));
  const recovered=JSON.parse(preserved).source.document['org.opensmell.experimental.core-perceptual-selection'].source;
  assert.deepEqual(Buffer.from(recovered.data,'base64'),odd);cases++;
  const c=Buffer.from(core),p=Buffer.from(rawProfile),options={representationIndex:0,duration:5};
  const pending=planCoreBytes(c,p,options);c.fill(32);p.fill(32);options.representationIndex=1;
  assert.equal(JSON.parse(Buffer.from(await pending)).plan.commands[0].intensity,.25);cases++;
  async function invalid(c,p=clone(),options={representationIndex:0,duration:5}){await assert.rejects(planCoreBytes(Buffer.isBuffer(c)?c:encoded(c),Buffer.isBuffer(p)?p:encoded(p),options));cases++;}
  await invalid(input(),clone(),{duration:5});
  await invalid(input(),clone(),{representationIndex:2,duration:5});
  await invalid(input(),clone(),{representationIndex:0,duration:31});
  await invalid(Buffer.from('{"opensmell":"0.1","opensmell":"0.1"}'));
  await invalid(Buffer.from([0xff]));await invalid(Buffer.concat([Buffer.from([239,187,191]),core]));
  const exported=input();exported['org.opensmell.experimental.observation-core-export']={};await invalid(exported);
  const ambiguous=input();ambiguous.format='caller';await invalid(ambiguous);
  for(const action of [p=>delete p['org.opensmell.experimental.core-perceptual-policy'],
    p=>delete p['org.opensmell.experimental.core-perceptual-policy'].measurements[0].unit,
    p=>p['org.opensmell.experimental.core-perceptual-policy'].measurements[1].unit='rating',
    p=>p['org.opensmell.experimental.core-perceptual-policy'].measurements[0].scale.max=100,
    p=>p.bindings[1].channel=0,p=>p.bindings[0].channel=99,p=>p.bindings[0].future=true,
    p=>p.capabilities.channels[0].max_intensity=.1,p=>p.capabilities.channels[0].min_intensity=-.1,
    p=>p.capabilities.channels[1].channel=0,p=>p.capabilities.max_duration=4]) {const p=clone();action(p);await invalid(input(),p);}
  for(const action of [d=>d.odor.representations[0].data.measurements.pop(),
    d=>d.odor.representations[0].data.measurements.push(d.odor.representations[0].data.measurements[0]),
    d=>d.odor.representations[0].data.measurements[0].value=true,
    d=>d.odor.representations[0].data.measurements[0].value=11,
    d=>d.odor.representations[0].data.measurements[0].scale.max=Number.MAX_SAFE_INTEGER+1]){const d=input();action(d);await invalid(d);}
  await invalid(Buffer.from(core.toString().replace('2.5','1e-999')));
  const profile=Buffer.from(rawProfile.toString().replace('"channel": 0','"channel": 0.0'));await invalid(core,profile);
  await invalid(Buffer.alloc(4194305));await invalid(core,Buffer.alloc(1048577));

  const {createHash}=require('node:crypto');
  const hash=b=>createHash('sha256').update(b).digest('hex');
  const E='org.opensmell.experimental.observation-core-export';
  const R='org.opensmell.experimental.observation-result-context';
  const graph={format:'org.opensmell.experimental.generic-resource-graph',version:'0.1',resources:[
    {type:'observation',id:'obs',stimulus:{resource_id:'unresolved'},context:{caller:'retained'},results:[
      {scheme:{id:'org.example.opaque',version:'future'},data:{uninterpreted:true}},
      {scheme:input().odor.representations[0].scheme,data:input().odor.representations[0].data,context:{note:'selected'}}]},
    {type:'org.example.future',type_version:'9',id:'opaque',data:{preserved:true}}]};
  function exportDoc(g=graph) {
    const raw=encoded(g),selection={observation_id:'obs',result_index:1,odor_id:'caller'};
    const selected=g.resources[0].results[1];
    return {opensmell:'0.1',odor:{id:'caller',representations:[{type:'perceptual',scheme:selected.scheme,data:selected.data,
      provenance:{source_graph_sha256:hash(raw),observation_id:'obs',result_index:1,scope:'Explicit selected supplied result; no authenticated or inferred odor equivalence'},
      [R]:Object.fromEntries(Object.entries(selected).filter(([k])=>!['scheme','data'].includes(k)))}],
      metadata:{description:'Explicit projection of one supplied observation result; not inferred chemistry or presentation.'}},
      [E]:{version:'0.1',operation:'passive-result-selection',selection,source:{encoding:'base64',data:raw.toString('base64'),sha256:hash(raw),byte_count:raw.length},
      limits:['Caller odor ID is not a chemical identity or stimulus/participant equivalence claim.',
        'Only selected result is projected; exact entire graph retains context, other results and unknown data.',
        'No unit conversion, normalization, averaging, transport, execution or measured odor result is established.',
        'Integrity/content identifiers are not source authentication.']}};
  }
  const exportPlan=await planCoreBytes(encoded(exportDoc()),rawProfile,{representationIndex:0,duration:5});
  assert.equal(JSON.parse(Buffer.from(exportPlan)).plan.commands[0].intensity,.25);cases++;
  // Reordered keys and equivalent float lexemes retain Python-value parity.
  const reordered=Object.fromEntries(Object.entries(exportDoc()).reverse());
  await planCoreBytes(encoded(reordered),rawProfile,{representationIndex:0,duration:5});cases++;
  for(const action of [
    d=>d.odor.representations[0].data.measurements[0].value=3,
    d=>d.odor.representations[0][R].context.note='stale',
    d=>d.odor.id='stale',
    d=>d.odor.metadata.description='stale',
    d=>d[E].operation='other',
    d=>d[E].limits.pop(),
    d=>d[E].source.sha256='0'.repeat(64),
    d=>d[E].source.byte_count++,
    d=>d[E].source.data+='!',
    d=>d[E].selection.result_index=true,
    d=>d[E].selection.observation_id='opaque',
    d=>d[E].future='not-from-export',
    d=>d.odor.representations.push(d.odor.representations[0])
  ]){const d=JSON.parse(JSON.stringify(exportDoc()));action(d);await invalid(d);}
  for(const change of [
    g=>g.resources.push({...g.resources[0]}),
    g=>g.resources[0].stimulus=null,
    g=>g.resources[0].context=[],
    g=>g.resources[0].identifiers=[{scheme:'only'}],
    g=>g.resources[0].results[0].data=[],
    g=>g.resources[0].results[0].scheme.version='',
    g=>g.resources.push({id:'s',type:'stimulus',conditions:[{property:'duration'}]}),
    g=>g.resources.push({id:'t',type:'observation_target',identifiers:null}),
    g=>g.resources.push({id:'m',type:'org.opensmell.molecule',type_version:'0.1'}),
    g=>g.resources.push({id:'m',type:'org.opensmell.molecule',type_version:'0.1',smiles:null}),
    g=>g.resources.push({id:'a',type:'org.opensmell.annotation',type_version:'0.1',subject:null,scheme:{id:'x',version:'1'},data:{}}),
    g=>g.resources[0].type_version='0.1',
    g=>g.opensmell='0.1',
    g=>g.resources[0].results[1].data.measurements[0].value=null
  ]) {const g=JSON.parse(JSON.stringify(graph));change(g);await invalid(exportDoc(g));}


  const known=JSON.parse(JSON.stringify(graph));known.resources.push(
    {id:'m',type:'org.opensmell.molecule',type_version:'0.1',identifiers:[{scheme:'caller',value:'declared'}]},
    {id:'a',type:'org.opensmell.annotation',type_version:'0.1',subject:{resource_id:'unresolved'},scheme:{id:'unknown',version:'future'},data:{opaque:true}},
    {id:'s',type:'stimulus',conditions:[{property:'duration',value:null,unit:null}]},
    {id:'t',type:'observation_target',identifiers:[]},
    {id:'future-observation',type:'observation',type_version:'9',context:null});
  await planCoreBytes(encoded(exportDoc(known)),rawProfile,{representationIndex:0,duration:5});cases++;
  await planCoreBytes(Buffer.from(JSON.stringify(exportDoc()).replace('"value":2.5','"value":2.500')),rawProfile,{representationIndex:0,duration:5});cases++;
  const floatGraph=JSON.parse(JSON.stringify(graph));floatGraph.resources[0].results[1].float=1;
  const floatDoc=exportDoc(floatGraph),floatRaw=Buffer.from(JSON.stringify(floatGraph).replace('"float":1','"float":1.0'));
  floatDoc[E].source={encoding:'base64',data:floatRaw.toString('base64'),sha256:hash(floatRaw),byte_count:floatRaw.length};
  floatDoc.odor.representations[0].provenance.source_graph_sha256=hash(floatRaw);
  await invalid(floatDoc); // Integer Core context cannot stand in for source float.
  await planCoreBytes(Buffer.from(JSON.stringify(floatDoc).replace('"float":1','"float":1.00')),rawProfile,{representationIndex:0,duration:5});cases++;

  console.log(JSON.stringify({result:'passed',cases,physical_validation:false}));
})().catch(e=>{console.error(e);process.exitCode=1;});
