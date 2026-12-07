'use strict';
// Copied passive example. No Python, sklearn, fitting, process or device access.
const fs = require('node:fs');
const path = require('node:path');
const helper = path.join(__dirname, 'sensor_json.cjs');
const J = require(fs.existsSync(helper) ? helper : '../../packages/javascript/json.cjs');
const {need,sha,parse,NumericToken,object} = J;
const FEATURES = ['delta_r','normalized_delta_r','ema_rise_0.001','ema_rise_0.01','ema_rise_0.1','ema_decay_0.001','ema_decay_0.01','ema_decay_0.1'];
const FIELDS = ['graph_sha256','input_sha256','source_declaration_sha256','batch','source_row','observation_id','stimulus_id','target_id','source_line_sha256','source_class_token','concentration_ppmv_token','concentration_unit','feature_index','sensor','feature','value_token','feature_unit','feature_unit_presence'];
const FILES = {'inputs/train.osmell':1048576,'inputs/train.csv':2097152,'inputs/test.osmell':1048576,'inputs/test.csv':2097152,'model.json':262144,'predictions.csv':65536,'baseline.py':65536};
const FORMAT = 'org.opensmell.example.node-sensor-predictions';
const text = b => new TextDecoder('utf-8',{fatal:true}).decode(b);
const eq = (a,b) => JSON.stringify(a) === JSON.stringify(b);
function number(x) {
  need(x instanceof NumericToken,'Explicit JSON numeric parameter required');
  const n=Number(x.raw); need(Number.isFinite(n),'Nonfinite numeric parameter');
  need(n!==0 || !/[1-9]/.test(x.raw.split(/[eE]/)[0]),'Underflowed numeric parameter'); return n;
}
function integer(x,low,high) {const n=number(x);need(Number.isSafeInteger(n)&&n>=low&&n<=high,'Out-of-range integer');return n;}
function vector(x) {need(Array.isArray(x)&&x.length===128,'Exactly128 numeric features required');return x.map(number);}
function model(raw) {
  need(raw instanceof Uint8Array&&raw.length>0&&raw.length<=262144,'Model bytes within256KiB required');
  const m=parse(raw);need(object(m),'Model object required');
  for(const [k,v] of Object.entries({algorithm:'StandardScaler -> NearestCentroid',metric:'euclidean',priors:'uniform',fit_partition:'train',
      standardization:'training mean and population variance (ddof0); constant scale1',feature_units:'unspecified; no unit conversion or calibration',
      concentration_used_as_feature:false,shrink_threshold:null}))need(m[k]===v,'Unsupported model policy: '+k);
  need(Array.isArray(m.feature_indices)&&m.feature_indices.length===128&&Array.isArray(m.feature_order)&&m.feature_order.length===128,'Feature order required');
  for(let i=0;i<128;i++) {
    need(integer(m.feature_indices[i],1,128)===i+1,'Changed feature index order');
    const f=m.feature_order[i];need(object(f)&&integer(f.sensor,1,16)===Math.floor(i/8)+1&&f.feature===FEATURES[i%8],'Changed sensor feature order');
  }
  const mean=vector(m.mean),variance=vector(m.variance),scale=vector(m.scale);
  for(let i=0;i<128;i++)need(variance[i]>=0&&scale[i]>0&&(variance[i]!==0||scale[i]===1),'Invalid variance/scale or constant-feature policy');
  need(Array.isArray(m.classes)&&m.classes.length>=2&&m.classes.length<=6&&m.classes.every(c=>typeof c==='string'&&c.trim()&&c.length<=128)&&new Set(m.classes).size===m.classes.length,'Explicit distinct ordered class tokens required');
  need(Array.isArray(m.centroids_standardized)&&m.centroids_standardized.length===m.classes.length,'Centroids/class count mismatch');
  return {mean,scale,classes:[...m.classes],centroids:m.centroids_standardized.map(vector)};
}
function apply(m,values) {
  need(Array.isArray(values)&&values.length===128&&values.every(v=>typeof v==='number'&&Number.isFinite(v)),'Supply128 finite Number values in declared feature order');
  const z=values.map((v,i)=>(v-m.mean[i])/m.scale[i]);need(z.every(Number.isFinite),'Standardization overflow');
  const distances=m.centroids.map(c=>{let sum=0;for(let i=0;i<128;i++) {const d=z[i]-c[i];sum+=d*d;}need(Number.isFinite(sum),'Squared-distance overflow');return sum;});
  const minimum=Math.min(...distances), tied=m.classes.filter((_,i)=>distances[i]===minimum);
  return {predicted_class_token:tied[0],squared_distances:distances,tied_class_tokens:tied,tie_policy:'first in retained model class order'};
}
function predict(modelBytes,values) {return apply(model(modelBytes),values);}
function csv(raw) {
  const s=text(raw);need(!s.startsWith('\ufeff'),'CSV without BOM required');const rows=[];let row=[],cell='',quoted=false,closed=false;
  for(let i=0;i<s.length;i++) {
    const c=s[i];
    if(quoted) {if(c==='"') {if(s[i+1]==='"'){cell+='"';i++;}else {quoted=false;closed=true;}}else cell+=c;continue;}
    if(c==='"') {need(!cell&&!closed,'Unexpected CSV quote');quoted=true;continue;}
    if(c===','||c==='\n'||c==='\r') {row.push(cell);cell='';closed=false;if(c!==','){if(c==='\r'&&s[i+1]==='\n')i++;rows.push(row);row=[];}continue;}
    need(!closed,'Characters after closing CSV quote');cell+=c;
  }
  need(!quoted,'Unclosed CSV quote');if(cell||row.length||closed){row.push(cell);rows.push(row);}return rows;
}
function decimal(token) {
  need(typeof token==='string'&&token.length<=256&&/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/.test(token),'Unsupported numeric source token');
  const parts=token.toLowerCase().split('e'), exp=Number(parts[1]||0);need(Number.isSafeInteger(exp)&&Math.abs(exp)<=10000,'Unsupported numeric exponent');
  const negative=parts[0].startsWith('-'), unsigned=parts[0].replace(/^[+-]/,''), dot=unsigned.indexOf('.');
  let digits=unsigned.replace('.','').replace(/^0+/,'');let power=exp-(dot<0?0:unsigned.length-dot-1);
  if(!digits)return '0';while(digits.endsWith('0')){digits=digits.slice(0,-1);power++;}return (negative?'-':'')+digits+'e'+power;
}
function sourceNumber(token) {const n=Number(token);need(Number.isFinite(n)&&decimal(token)===decimal(n.toString()),'Source numeric token would overflow, underflow or round');return n;}
function snapshot(value,bound) {
  need(object(value)&&value.encoding==='base64'&&typeof value.data==='string'&&value.data.length<=4*Math.ceil(bound/3)&&/^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(value.data),'Invalid source snapshot');
  const b=Buffer.from(value.data,'base64');need(b.length>0&&b.length<=bound&&integer(value.byte_count,1,bound)===b.length&&value.sha256===sha(b),'Changed source snapshot');return b;
}
function partition(graphRaw,tableRaw,selection) {
  const graph=parse(graphRaw),context=graph['org.opensmell.experimental.gas-sensor-import'];
  need(graph.format==='org.opensmell.experimental.generic-resource-graph'&&graph.version==='0.1'&&!Object.hasOwn(graph,'opensmell'),'Sensor Generic ResourceGraph required');
  need(object(context)&&context.operation==='explicit-batch-row-selection'&&context.version==='0.1'&&Array.isArray(context.records)&&context.records.length>=1&&context.records.length<=16,'Retained sensor import context required');
  const batch=integer(context.batch,1,10),source=snapshot(context.source_snapshot,65536), sourceHash=sha(source);
  need(object(context.input)&&/^[0-9a-f]{64}$/.test(context.input.sha256),'Parent fingerprint required');
  const parentBytes=integer(context.input.byte_count,1,8388608),lineCount=integer(context.input.line_count,1,parentBytes),ranges=[];
  need(Array.isArray(selection)&&selection.length===context.records.length,'Selection/count mismatch');
  const cells=csv(tableRaw);need(eq(cells.shift(),FIELDS)&&cells.length===128*selection.length,'Incomplete/reordered feature CSV');
  need(Array.isArray(graph.resources),'Graph resources required');const seen=new Set(),records=[];
  for(let r=0;r<selection.length;r++) {
    const retained=context.records[r],line=snapshot(retained,16384),lineText=text(line);
    need(/^[\x00-\x7f]*$/.test(lineText),'ASCII source line required');
    const tokens=lineText.trim().split(/\s+/);need(tokens.length===129,'128 source features required');
    const head=tokens[0].split(';');need(head.length===2&&/^[1-6]$/.test(head[0])&&sourceNumber(head[1])>=0,'Invalid source class/concentration');
    const row=integer(retained.row,1,lineCount),offset=integer(retained.byte_offset,0,parentBytes-1),selected=selection[r];need(object(selected),'Selection object required');
    need(offset+line.length<=parentBytes&&(row!==lineCount||offset+line.length===parentBytes)&&(row===lineCount||line.at(-1)===10),'Inconsistent source line boundary');
    need(!ranges.some(([a,b])=>offset<b&&offset+line.length>a),'Overlapping source line ranges');ranges.push([offset,offset+line.length]);
    const observations=graph.resources.filter(o=>o.type==='observation'&&o.context&&integer(o.context.source_row,1,8388608)===row);
    need(observations.length===1,'Missing/ambiguous Observation');const observation=observations[0];
    need(!seen.has(observation.id),'Repeated Observation');seen.add(observation.id);
    need(integer(observation.context.batch,1,10)===batch&&observation.context.source_line_sha256===sha(line),'Observation/source binding mismatch');
    const common={graph_sha256:sha(graphRaw),input_sha256:context.input.sha256,source_declaration_sha256:sourceHash,batch:String(batch),source_row:String(row),
      observation_id:observation.id,stimulus_id:observation.stimulus.resource_id,target_id:observation.target.resource_id,source_line_sha256:sha(line),
      source_class_token:head[0],concentration_ppmv_token:head[1],concentration_unit:'ppmv',feature_unit:'',feature_unit_presence:'unspecified'};
    for(const k of ['input_sha256','source_declaration_sha256','source_line_sha256','observation_id','class_token','concentration_ppmv_token']) {
      const field=k==='class_token'?'source_class_token':k;need(selected[k]===common[field],'Stale selection/source binding: '+k);
    }
    need(integer(selected.batch,1,10)===batch&&integer(selected.source_row,1,8388608)===row,'Stale selection row/batch');
    const values=[];
    for(let i=0;i<128;i++) {
      const parts=tokens[i+1].split(':');need(parts.length===2&&parts[0]===String(i+1),'Reordered source feature');
      const expected={...common,feature_index:String(i+1),sensor:String(Math.floor(i/8)+1),feature:FEATURES[i%8],value_token:parts[1]};
      need(eq(cells[r*128+i],FIELDS.map(k=>expected[k])),'CSV disagrees with retained graph/source/order');values.push(sourceNumber(parts[1]));
    }
    // Known numeric result projection only; unknown graph/source fields remain
    // opaque in the exact copied bytes. UUID derivation/full SDK import is not rerun.
    const result=observation.results?.[0];need(result?.scheme?.id==='org.opensmell.experimental.sensor-array.features'&&result.scheme.version==='0.1'&&Array.isArray(result.data?.sensors)&&result.data.sensors.length===16,'Unsupported sensor result');
    result.data.sensors.forEach((s,i)=>{need(integer(s.sensor,1,16)===i+1,'Sensor order mismatch');FEATURES.forEach((f,j)=>need(Object.is(number(s.features[f]),values[i*8+j]),'Result/source numeric mismatch'));});
    records.push({batch,source_row:row,observation_id:observation.id,source_line_sha256:sha(line),input_sha256:context.input.sha256,class_token:head[0],values});
  }
  return records;
}
function read(root,name,bound) {
  const filename=path.join(root,name);need(!fs.lstatSync(filename).isSymbolicLink(),'Retained files must not be symlinks');
  const fd=fs.openSync(filename,'r');try {need(fs.fstatSync(fd).isFile(),'Regular file required');const b=Buffer.alloc(bound+1);let n=0,c;
    while(n<b.length&&(c=fs.readSync(fd,b,n,b.length-n,null))>0)n+=c;need(n>0&&n<=bound,'Input byte bound exceeded');return b.subarray(0,n);
  }finally{fs.closeSync(fd);}
}
function rowCsv(rows) {const cell=x=>'"'+String(x).replaceAll('"','""')+'"';return Buffer.from(rows.map(r=>r.map(cell).join(',')).join('\n')+'\n');}
function inspectBaseline(root) {
  const raw={'report.json':read(root,'report.json',1048576),'status.json':read(root,'status.json',1024)};
  const report=parse(raw['report.json']),status=parse(raw['status.json']);
  need(report.format==='org.opensmell.example.sensor-baseline'&&report.version==='0.1'&&report.status==='complete'&&report.experimental===true&&report.physical_validation===false&&status.status==='complete','Complete experimental baseline required');
  need(object(report.files)&&eq(Object.keys(report.files).sort(),Object.keys(FILES).sort()),'Unsupported baseline inventory');
  for(const [name,bound] of Object.entries(FILES)) {raw[name]=read(root,name,bound);const d=report.files[name];need(object(d)&&d.sha256===sha(raw[name])&&integer(d.byte_count,1,bound)===raw[name].length,'Changed retained baseline file: '+name);}
  const m=model(raw['model.json']);
  const train=partition(raw['inputs/train.osmell'],raw['inputs/train.csv'],report.selection?.train),test=partition(raw['inputs/test.osmell'],raw['inputs/test.csv'],report.selection?.test);
  need(new Set(train.map(r=>r.batch)).size===1&&new Set(test.map(r=>r.batch)).size===1&&train[0].batch!==test[0].batch,'Distinct declared batches required');
  for(const k of ['input_sha256','source_line_sha256','observation_id'])need(!train.some(a=>test.some(b=>a[k]===b[k])),'Overlapping declared partitions');
  const classes=[...new Set(train.map(r=>r.class_token))].sort();need(eq(classes,m.classes)&&eq([...new Set(test.map(r=>r.class_token))].sort(),classes)&&classes.every(c=>train.filter(r=>r.class_token===c).length>=2),'Class/split/model mismatch');
  const expectedHeader=['observation_id','batch','source_row','source_line_sha256','true_class_token','predicted_class_token'];
  const reference=csv(raw['predictions.csv']);need(eq(reference.shift(),expectedHeader)&&reference.length===test.length,'Unsupported Python predictions');
  const predictions=test.map((r,i)=>{const p=apply(m,r.values);const identity=[r.observation_id,String(r.batch),String(r.source_row),r.source_line_sha256,r.class_token];
    need(eq(reference[i].slice(0,5),identity)&&reference[i].length===6&&m.classes.includes(reference[i][5]),'Stale Python prediction/source binding');
    return {...r,values:undefined,...p,python_class_token:reference[i][5],matches_python:p.predicted_class_token===reference[i][5]};});
  return {raw,predictions,model_sha256:sha(raw['model.json'])};
}
function runBaseline(directory,outputDirectory) {
  const checked=inspectBaseline(directory),out=path.resolve(outputDirectory);
  const columns=['observation_id','batch','source_row','source_line_sha256','true_class_token','predicted_class_token','python_class_token','matches_python'];
  const table=rowCsv([columns,...checked.predictions.map(r=>[r.observation_id,r.batch,r.source_row,r.source_line_sha256,r.class_token,r.predicted_class_token,r.python_class_token,r.matches_python])]);
  const result={format:FORMAT,version:'0.1',status:'complete',experimental:true,physical_validation:false,execution:'not_attempted',node:process.version,
    model_sha256:checked.model_sha256,predictions:checked.predictions,matches_python:checked.predictions.every(r=>r.matches_python),
    inputs:Object.fromEntries(Object.entries(checked.raw).map(([k,v])=>[k,{sha256:sha(v),byte_count:v.length}])),
    limits:['Retained test-partition inference only; no fit, tuning, new labels, calibration or odor prediction.',
      'API predict accepts caller-owned ordered128-value vectors without source/graph validation; caller is responsible for their origin/order/units.',
      'CLI checks byte bindings and known source/table/result subset, not full SDK import/UUID derivation or source authentication; unknown fields retained as exact files.',
      'Squared-distance arithmetic may differ in rounding from NumPy; agreement is observed for supplied cases, not guaranteed near every decision boundary.',
      'Exact ties select the first retained model class; all tied tokens and squared distances are reported.',
      'Original report/model/graphs/CSV/code bytes retained, never executed; hashes are not signatures or physical/adoption evidence.']};
  const encoded=Buffer.from(JSON.stringify(result,null,2)+'\n');need(encoded.length<=1048576,'Prediction report exceeds1MiB');
  fs.mkdirSync(out);fs.writeFileSync(path.join(out,'status.json'),'{"status":"incomplete"}\n',{flag:'wx'});
  for(const [name,b] of Object.entries(checked.raw)){const destination=path.join(out,'source',name);fs.mkdirSync(path.dirname(destination),{recursive:true});fs.writeFileSync(destination,b,{flag:'wx'});}
  fs.writeFileSync(path.join(out,'predictions.csv'),table,{flag:'wx'});fs.writeFileSync(path.join(out,'predictions.json'),encoded,{flag:'wx'});
  fs.writeFileSync(path.join(out,'status.json'),'{"status":"complete"}\n');return result;
}
function main(args) {
  try {need(Number(process.versions.node.split('.')[0])>=22,'Node22+ required');need(args.length===3&&args[1]==='--output-directory','Usage: node sensor_predict.cjs BASELINE_DIRECTORY --output-directory NEW_DIRECTORY');
    const result=runBaseline(args[0],args[2]);console.log(JSON.stringify({status:result.status,matches_python:result.matches_python,count:result.predictions.length,physical_validation:false}));return result.matches_python?0:3;
  }catch(e){console.error(String(e.message));return 1;}
}
if(require.main===module)process.exitCode=main(process.argv.slice(2));
module.exports={predict,inspectBaseline,runBaseline,main};
