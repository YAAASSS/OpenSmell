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
  console.log(JSON.stringify({result:'passed',cases,physical_validation:false}));
})().catch(e=>{console.error(e);process.exitCode=1;});
