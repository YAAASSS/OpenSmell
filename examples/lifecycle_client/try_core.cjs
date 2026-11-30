'use strict';
// Caller-selected SOFTWARE only. Never use this example for physical devices.
const fs = require('node:fs');
const path = require('node:path');
const {randomUUID} = require('node:crypto');
const {planCoreBytes} = require('@opensmell/graph-reader/planning');
const {LifecycleClient, ProcessTransport} = require('@opensmell/lifecycle-client');
function readBounded(file, max) {
  const fd = fs.openSync(file, 'r');
  try {
    if (!fs.fstatSync(fd).isFile()) throw Error('Regular input file required');
    const bytes = Buffer.alloc(max + 1);
    let n = 0, count;
    while (n < bytes.length && (count = fs.readSync(fd, bytes, n, bytes.length - n, null))) n += count;
    if (n > max) throw Error('Input exceeds supported bound');
    return bytes.subarray(0, n);
  } finally { fs.closeSync(fd); }
}
(async () => {
  const args = process.argv.slice(2);
  if (args.length !== 6) throw Error('Usage: node try_core.cjs CORE PROFILE INDEX TRUSTED_SOFTWARE_COMMAND_JSON EXPECTED_DEVICE_ID NEW_OUTPUT_DIRECTORY');
  const [corePath, profilePath, indexText, commandJson, expectedDeviceId, output] = args;
  if (!/^(0|[1-9][0-9]*)$/.test(indexText)) throw Error('Explicit nonnegative representation index required');
  const command = JSON.parse(commandJson);
  if (!Array.isArray(command) || !command.length || command.some(x => typeof x !== 'string' || !x || x.includes('\0'))) throw Error('Explicit trusted software command array required');
  if (!expectedDeviceId.trim()) throw Error('Expected software device ID required');
  const core = readBounded(corePath, 4*1048576), profile = readBounded(profilePath, 1048576);
  // Every plan is computed before selecting a transport; no stale artifact input.
  const plans = [];
  for (const duration of [0.1, 5, 5]) plans.push(await planCoreBytes(core, profile, {representationIndex:Number(indexText), duration}));
  fs.mkdirSync(output); // Exclusive reservation before launching any software.
  for (let i = 0; i < plans.length; i++) fs.writeFileSync(path.join(output, 'plan-'+i+'.json'), plans[i], {flag:'wx'});
  const receipt = {experimental:true, physical_validation:false, status:'incomplete',
    scope:'Caller-selected software observations; no physical or measured odor result', results:[]};
  const save = () => fs.writeFileSync(path.join(output, 'receipt.json'), JSON.stringify(receipt,null,2)+'\n');
  save();
  let client;
  try {
    client = await LifecycleClient.connect(new ProcessTransport(command), {expectedDeviceId});
    for (let i = 0; i < plans.length; i++) {
      // Read only known plan fields. Keep original artifact bytes on disk:
      // parsing/re-emitting source/profile would round opaque large integers.
      const plan = JSON.parse(Buffer.from(plans[i]).toString('utf8')).plan;
      let run = await client.render(plan, {requestId:randomUUID()});
      if (run.state !== 'accepted') throw Error('Software render was not accepted: '+run.state);
      if (i === 0) {
        const deadline = Date.now()+10000;
        while (['accepted','running'].includes(run.state) && Date.now()<deadline) {
          await new Promise(r=>setTimeout(r,20)); run = await client.status(run.execution_id);
        }
        if (run.state !== 'completed') throw Error('Completion not observed: '+run.state);
      } else if (i === 1) {
        run = await client.stop(run.execution_id);
        if (run.state !== 'stopped') throw Error('Stop not observed: '+run.state);
      } else {
        client.close(); run = client.execution;
        if (run.state !== 'unknown') throw Error('Expected uncertainty after close');
      }
      receipt.results.push(run); save();
    }
    receipt.status = 'passed'; save(); console.log(JSON.stringify(receipt));
  } catch (error) {
    receipt.error = String(error.message); save(); throw error;
  } finally { if (client) client.close(); }
})().catch(error => { console.error(error.message); process.exitCode=1; });
