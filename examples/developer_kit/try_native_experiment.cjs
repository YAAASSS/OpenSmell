'use strict';
// Explicit trusted native software only. No port, firmware upload or endpoint
// selection from retained data. Uses the locally installed public SDK entries.
const fs = require('node:fs');
const path = require('node:path');
const {loadPreparedExperiment, runPreparedExperiment} = require('@opensmell/graph-reader/experiment');
const {LifecycleClient, ProcessTransport} = require('@opensmell/lifecycle-client');

async function main(args) {
  if (args.length === 1 && args[0] === '--help') {
    console.log('Usage: node try_native_experiment.cjs DOSSIER --native-host TRUSTED_EXECUTABLE --expected-device-id ID --action complete|stop-second|lose-second|refuse-unarmed --output NEW.json');
    return 0;
  }
  if (args.length !== 9) throw Error('Use --help for explicit native software arguments');
  const opts = Object.create(null);
  for (let i = 1; i < args.length; i += 2) {
    if (!['--native-host','--expected-device-id','--action','--output'].includes(args[i]) || Object.hasOwn(opts,args[i])) throw Error('Invalid/duplicate option');
    opts[args[i]] = args[i+1];
  }
  const action = opts['--action'];
  if (!['complete','stop-second','lose-second','refuse-unarmed'].includes(action)) throw Error('Explicit action required');
  const prepared = await loadPreparedExperiment(args[0]);
  if (prepared.trials.map(t=>t.trial_id).join(',') !== 'first,second,third') throw Error('Recipe requires first,second,third trial IDs');
  // The host is a caller-selected trusted executable, never supplied by a dossier.
  const command = [path.resolve(opts['--native-host']), '--realtime'];
  if (action !== 'refuse-unarmed') command.push('--simulate-enable');
  let fd, client;
  try {
    const report = await runPreparedExperiment(args[0], async () => {
      client = await LifecycleClient.connect(new ProcessTransport(command), {expectedDeviceId:opts['--expected-device-id']});
      return client;
    }, {
      expectedDeviceId:opts['--expected-device-id'],
      stopRequested:r=>action === 'stop-second' && r.steps[1].state === 'accepted',
      onProgress:r=>{
        // All preflight is complete before reservation, including the runner's
        // independent reload. Collision prevents factory invocation.
        if (fd === undefined) fd = fs.openSync(opts['--output'],'wx');
        const bytes = Buffer.from(JSON.stringify(r,null,2)+'\n');
        fs.ftruncateSync(fd,0);
        let n=0; while(n<bytes.length) n+=fs.writeSync(fd,bytes,n,bytes.length-n,n);
        // Deliberate software link loss after the second acceptance. It is not
        // an observed Stop, completion or claim that a real actuator went low.
        if (action === 'lose-second' && r.steps[1].state === 'accepted') client.close();
      }
    });
    console.log(JSON.stringify({status:report.status,states:report.steps.map(s=>s.state),physical_validation:false}));
    return report.status === 'completed' ? 0 : 1;
  } finally { if (fd !== undefined) fs.closeSync(fd); }
}
if (require.main === module) main(process.argv.slice(2)).then(code=>{process.exitCode=code;}).catch(e=>{console.error(e.message);process.exitCode=1;});
module.exports = {main};
