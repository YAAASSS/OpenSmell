"""Installed independent Node Scent dossiers, explicit software runs and passive joins."""
import base64,json,shutil,os
from pathlib import Path


def verify(kit,python,dossier,stop_dossier,observations,bindings,output,run):
 output=Path(output);output.mkdir();node=Path(shutil.which('node')).resolve();identity='opensmell-node-simulator-001'
 live=output/'live-incompatible'
 run([python,'-I','-c',r"""
import base64,json,sys
from pathlib import Path
from opensmell.experimental.scent_plan import prepare_scent_plan,export_scent_plan
from opensmell.experimental.experiment import prepare_experiment_profiles
root=Path(sys.argv[1]);graph=(root/'source.osmell').read_bytes();bundle=json.loads((root/'profiles.json').read_bytes())
last=list(bundle['profiles'])[-1];profile=bundle['profiles'][last]
prepared=json.loads(base64.b64decode(profile['prepared']['data']));policy=json.loads(base64.b64decode(prepared['policy']['data']))
policy['capabilities']['channels'].append({'channel':9,'min_intensity':0,'max_intensity':1});policy['commands'][0]['channel']=9
bundle['profiles'][last]=json.loads(export_scent_plan(prepare_scent_plan(graph,json.dumps(policy).encode())))['profile']['document']
prepare_experiment_profiles((root/'trials.csv').read_bytes(),graph,json.dumps(bundle).encode(),sys.argv[2])
""",dossier,live])
 # Raw XML entry through the installed CJS/ESM API and CLI, no Python on PATH.
 source_xml=(kit/'data/authored-scent.xml').read_bytes();source_decl=(kit/'data/authored-scent-source.json').read_bytes()
 (output/'import.xml').write_bytes(source_xml);(output/'import-source.json').write_bytes(source_decl)
 importer=output/'import.cjs'
 importer.write_text(r'''const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),{createRequire}=require('node:module'),{pathToFileURL}=require('node:url');
 const kit=process.argv[2],out=process.argv[3],rq=createRequire(path.join(kit,'package.json')),api=rq('@opensmell/graph-reader/scent-import');
 require('node:child_process').spawn=()=>{throw Error('passive only')};require('node:net').connect=()=>{throw Error('offline only')};global.fetch=()=>{throw Error('offline only')};process.env.PATH='';
 (async()=>{const esm=await import(pathToFileURL(rq.resolve('@opensmell/graph-reader/scent-import').replace(/cjs$/,'mjs')).href),xml=fs.readFileSync(path.join(out,'import.xml')),decl=fs.readFileSync(path.join(out,'import-source.json')),ids=['authored_a','authored_b'];const b=api.importScentBytes(xml,decl,ids);assert.deepEqual(b,esm.importScentBytes(xml,decl,ids));fs.writeFileSync(path.join(out,'import-api.osmell'),b);})();''')
 run([node,importer,kit,output])
 import_cli=[node,kit/'node_modules/@opensmell/graph-reader/scent-import-cli.cjs',output/'import.xml','--source',output/'import-source.json','--effect','authored_a','--effect','authored_b','--output',output/'import-cli.osmell']
 run(import_cli,environment={**os.environ,'PATH':''});run(import_cli,expected=2)
 imported=output/'imported-source.osmell';(output/'import-cli.osmell').rename(imported)
 assert imported.read_bytes()==(output/'import-api.osmell').read_bytes()==(Path(dossier)/'source.osmell').read_bytes()
 (output/'import.xml').unlink();(output/'import-source.json').unlink()
 run([python,'-I','-c',r'''
import sys
from pathlib import Path
from opensmell.experimental.mpegv import import_mpegv_scent,inspect_mpegv_scent,extract_mpegv_source
kit=Path(sys.argv[1]);g=Path(sys.argv[2]).read_bytes();x=(kit/'data/authored-scent.xml').read_bytes();d=(kit/'data/authored-scent-source.json').read_bytes()
assert extract_mpegv_source(g)==x and extract_mpegv_source(g,'declaration')==d
assert g==import_mpegv_scent(x,d,effect_ids=['authored_a','authored_b'])
assert inspect_mpegv_scent(g)['physical_validation'] is False
''',kit,imported])
 # Author a NEW plan using the installed Node package; Python independently checks it.
 graph=imported.read_bytes()
 profile=next(iter(json.loads((Path(dossier)/'profiles.json').read_bytes())['profiles'].values()))
 policy=base64.b64decode(json.loads(base64.b64decode(profile['prepared']['data']))['policy']['data'])
 (output/'author-graph.osmell').write_bytes(graph);(output/'author-policy.json').write_bytes(policy)
 author=output/'author.cjs'
 author.write_text(r'''const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),{createRequire}=require('node:module'),{pathToFileURL}=require('node:url');
 const kit=process.argv[2],out=process.argv[3],rq=createRequire(path.join(kit,'package.json')),api=rq('@opensmell/graph-reader/scent-planning');
 require('node:child_process').spawn=()=>{throw Error('passive only')};global.fetch=()=>{throw Error('offline only')};process.env.PATH='';
 (async()=>{const esm=await import(pathToFileURL(rq.resolve('@opensmell/graph-reader/scent-planning').replace(/cjs$/,'mjs')).href),g=fs.readFileSync(path.join(out,'author-graph.osmell')),p=fs.readFileSync(path.join(out,'author-policy.json'));const b=api.planScentBytes(g,p);assert.deepEqual(b,esm.planScentBytes(g,p));fs.writeFileSync(path.join(out,'author-api.json'),b);})();''')
 run([node,author,kit,output])
 author_cli=[node,kit/'node_modules/@opensmell/graph-reader/scent-plan-cli.cjs',output/'author-graph.osmell','--policy',output/'author-policy.json','--output',output/'author-cli.json']
 run(author_cli,environment={**os.environ,'PATH':''});run(author_cli,expected=2)
 assert (output/'author-api.json').read_bytes()==(output/'author-cli.json').read_bytes()
 run([python,'-I','-c',r'''
import sys,json,base64
from pathlib import Path
from opensmell.experimental.frame_export import encode_plan_frame
from opensmell.experimental.scent_plan import inspect_scent_plan,prepare_scent_plan
r=Path(sys.argv[1]);raw=(r/'author-api.json').read_bytes();doc=json.loads(raw);p=(r/'author-policy.json').read_bytes();g=(r/'author-graph.osmell').read_bytes()
prepared=base64.b64decode(doc['profile']['document']['prepared']['data']);v=json.loads(prepared)
assert base64.b64decode(v['source']['data'])==g and base64.b64decode(v['policy']['data'])==p
assert inspect_scent_plan(prepared)==inspect_scent_plan(prepare_scent_plan(g,p))
encode_plan_frame(raw,json.dumps(json.loads(p)['capabilities']).encode())
''',output])
 # Normal Node-only recipe: original policies -> new0.2 dossier -> both loaders.
 node_dossier=output/'node-prepared'
 starter=output/'installed-starter'
 run([node,kit/'node_modules/@opensmell/graph-reader/scent-workspace-cli.cjs',starter],environment={**os.environ,'PATH':''})
 run([node,kit/'node_modules/@opensmell/graph-reader/scent-workspace-cli.cjs',starter],expected=2)
 prepare=[node,kit/'node_modules/@opensmell/graph-reader/scent-prepare-cli.cjs',starter,'--effect','authored_a','--effect','authored_b','--output-directory',output/'starter-prepared']
 run(prepare,environment={**os.environ,'PATH':''});run(prepare,expected=2)
 # Keep explicitly selected software code, remove every editable source path,
 # then move the ordinary prepared dossier before the existing complete/Stop/loss proof.
 starter_device=output/'starter-device.cjs';starter_device.write_bytes((starter/'device.cjs').read_bytes())
 assert (output/'starter-prepared/source.osmell').read_bytes()==imported.read_bytes()
 shutil.rmtree(starter);(output/'starter-prepared').rename(node_dossier)
 run([python,'-I','-c',"from opensmell.experimental.experiment_run import load_prepared_experiment;import sys;load_prepared_experiment(sys.argv[1])",node_dossier])
 # Exercise normal installed general CLI on exact retained inputs too.
 general=output/'general-prepared'
 compiler=[node,kit/'node_modules/@opensmell/graph-reader/prepare-experiment-cli.cjs',node_dossier/'trials.csv','--graph',node_dossier/'source.osmell','--profiles',node_dossier/'profiles.json','--output-directory',general]
 run(compiler,environment={**os.environ,'PATH':''});run(compiler,expected=2)
 for name in ('trials.csv','source.osmell','profiles.json'):assert (general/name).read_bytes()==(node_dossier/name).read_bytes()
 run([python,'-I','-c',"from opensmell.experimental.experiment_run import load_prepared_experiment;import sys;load_prepared_experiment(sys.argv[1])",general])
 dossier=node_dossier  # existing actual complete/Stop/loss/analysis proof consumes Node-produced dossier
 command=json.dumps([str(node),str(starter_device)]);script=output/'consumer.cjs'
 script.write_text(r'''
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const {createRequire}=require('node:module');const requireKit=createRequire(path.join(process.argv[2],'package.json'));
const api=requireKit('@opensmell/graph-reader/experiment');
const {LifecycleClient,ProcessTransport}=requireKit('@opensmell/lifecycle-client');
const [kit,dir,longDir,command,id,out,liveDir]=process.argv.slice(2);
fs.mkdirSync(path.join(out,'empty-path'));process.env.PATH=path.join(out,'empty-path');
(async()=>{
 const esm=await import(pathToFileURL(requireKit.resolve('@opensmell/graph-reader/experiment').replace(/\.cjs$/,'.mjs')).href);
 const loaded=await api.loadPreparedExperiment(dir),other=await esm.loadPreparedExperiment(dir);
 assert.deepEqual(loaded.context,other.context);
 for(const mode of ['complete','stop','lost','live']){
  let client,renders=0;const sent=[];
  const report=await api.runPreparedExperiment(mode==='live'?liveDir:mode==='complete'?dir:longDir,async()=>{
   const t=new ProcessTransport(JSON.parse(command)),exchange=t.exchange.bind(t);
   t.exchange=req=>{if(req.type==='render'){renders++;sent.push(JSON.parse(JSON.stringify(req)));}return exchange(req);};
   client=await LifecycleClient.connect(t,{expectedDeviceId:id});return client;
  },{expectedDeviceId:id,stopRequested:r=>mode==='stop'&&r.steps[0].state==='accepted',
     onProgress:r=>{if(mode==='lost'&&r.steps[0].state==='accepted')client.close();}});
  assert.deepEqual(report.steps.map(s=>s.state),mode==='live'?['not_attempted','not_attempted','not_attempted']:mode==='complete'?['completed','completed','completed']:[mode==='stop'?'stopped':'unknown','not_attempted','not_attempted']);
  assert.equal(renders,mode==='live'?0:mode==='complete'?3:1);
  const expected=await api.loadPreparedExperiment(mode==='live'?liveDir:mode==='complete'?dir:longDir);
  assert.deepEqual(sent.map(r=>({commands:r.commands,duration:r.duration})),expected.plans.slice(0,renders).map(b=>{const p=JSON.parse(Buffer.from(b).toString()).plan;return {commands:p.commands,duration:p.duration};}));
  fs.writeFileSync(path.join(out,mode+'.json'),JSON.stringify(report));
 }
})().catch(e=>{console.error(e);process.exitCode=1;});
''')
 run([node,script,kit,dossier,stop_dossier,command,identity,output,live])
 normal=output/'cli-complete.json'
 cli=[node,kit/'node_modules/@opensmell/graph-reader/experiment-cli.cjs']
 run([*cli,dossier,'--software-command-json',command,'--expected-device-id',identity,'--output',normal])
 starter=output/'bundled-starter.json';empty=output/'cli-empty-path';empty.mkdir()
 run([*cli,kit/'data/authored-scent-dossier','--software-command-json',command,'--expected-device-id',identity,'--output',starter],environment={k:v for k,v in {**os.environ,'PATH':str(empty)}.items() if k not in ('PYTHONPATH','PYTHONHOME','NODE_PATH','NODE_OPTIONS')})
 starter_doc=json.loads(starter.read_bytes());assert starter_doc['status']=='completed'
 assert [json.loads(base64.b64decode(s['input']['data']))['plan']['commands'] for s in starter_doc['steps']]==[[{'channel':0,'intensity':.25}],[{'channel':0,'intensity':.75}],[{'channel':0,'intensity':.25}]]
 before=normal.read_bytes();run([*cli,dossier,'--software-command-json',command,'--expected-device-id',identity,'--output',normal],expected=2);assert normal.read_bytes()==before
 retained=json.loads((output/'complete.json').read_bytes())
 for index,step in enumerate(retained['steps'],1):assert base64.b64decode(step['input']['data'])==(dossier/f'plan-{index:03d}.json').read_bytes()
 assert len({s['execution']['execution_id'] for s in retained['steps']})==3
 # Late actionable corruption with coherent file digest still refuses before
 # output/client/process; never choose an executable from a retained artifact.
 bad=output/'stale';shutil.copytree(dossier,bad)
 p=bad/'plan-003.json';a=json.loads(p.read_bytes());a['plan']['commands'][0]['intensity']=.7;p.write_text(json.dumps(a))
 import hashlib
 m=json.loads((bad/'experiment.json').read_bytes());m['files'][p.name]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'byte_count':p.stat().st_size};(bad/'experiment.json').write_text(json.dumps(m))
 spy=output/'unexpected-child';spy_command=json.dumps([str(node),'-e',"require('node:fs').writeFileSync("+json.dumps(str(spy))+",'bad')"])
 run([*cli,bad,'--software-command-json',spy_command,'--expected-device-id',identity,'--output',output/'must-not-exist.json'],expected=1)
 assert not spy.exists() and not (output/'must-not-exist.json').exists()
 obs=output/'observations.osmell';obs.write_bytes(observations);bound=output/'bindings.csv';bound.write_bytes(bindings)
 analyses={}
 for mode in ('complete','stop','lost'):
  analysis=output/(mode+'-analysis');analyses[mode]=analysis
  run([python,'-I','-m','opensmell','analyze-experiment',dossier if mode=='complete' else stop_dossier,'--report',output/(mode+'.json'),'--observations',obs,'--bindings',bound,'--output-directory',analysis],expected=0 if mode=='complete' else 3)
  doc=json.loads((analysis/'analysis.json').read_bytes());assert len(doc['tables']['measurements'])==9
  expected=['completed']*3 if mode=='complete' else ['stopped' if mode=='stop' else 'unknown','not_attempted','not_attempted']
  assert [t['receipt_state'] for t in doc['tables']['trials']]==expected
  # New independent installed Node passive analysis, same existing0.1 artifact.
  node_analysis=output/(mode+'-node-analysis.json')
  analyze_cli=[node,kit/'node_modules/@opensmell/graph-reader/analysis-cli.cjs',dossier if mode=='complete' else stop_dossier,'--report',output/(mode+'.json'),'--observations',obs,'--bindings',bound,'--output',node_analysis]
  run(analyze_cli,expected=0 if mode=='complete' else 3,environment={**os.environ,'PATH':''})
  assert json.loads(node_analysis.read_bytes())==doc
  before=node_analysis.read_bytes();run(analyze_cli,expected=2);assert node_analysis.read_bytes()==before
  restored=output/(mode+'-node-restored')
  run([python,'-I','-m','opensmell','restore-analysis',node_analysis,'--output-directory',restored])
  for name in ('trials.csv','measurements.csv'):assert (restored/'analysis'/name).read_bytes()==(analysis/name).read_bytes()
  run([python,'-I','-m','opensmell','render-analysis',node_analysis,'--output',output/(mode+'-node-review.html')])

 result={'result':'passed','installed_node_without_python_on_path':True,'cjs_esm_context_equal':True,
         'raw_xml_installed_import_api_cli_python_revalidation':True,'raw_xml_to_node_dossier':True,'installed_starter_without_repository_assets':True,'starter_sources_removed_dossier_moved':True,'independent_node_analysis_python_full_parity':True,'node_analysis_restored_csv_equal':True,'node_analysis_normal_html':True,'normal_cli_complete':True,'node_preparation_python_revalidation':True,'bundled_authored_starter_no_python':True,'original_plan_bytes':True,'sent_values_match_retained_literal_plans':True,'distinct_execution_ids':True,
         'stop_lost_halt_after_one_render':True,'late_live_capability_mismatch_zero_renders':True,'late_stale_no_output_or_process':True,
         'collision_preserved':True,'historical_values_separate':9,'physical_validation':False}
 (output/'result.json').write_text(json.dumps(result,indent=2)+'\n')
 return result,analyses['complete'],node_dossier
