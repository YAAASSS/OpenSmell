"use strict";
// Node-only, passive Core quantitative planning. Original number tokens are
// retained in the projection; only explicitly interpreted fields become Number.
const {inspectCoreBytes, CORE_LIMIT} = require('./reader.cjs');
const SELECTION = 'org.opensmell.experimental.core-perceptual-selection';
const POLICY = 'org.opensmell.experimental.core-perceptual-policy';
const NORMALIZATION = 'value-minus-min-over-range';
const {own,NumericToken,object,string,need,sha,bytes,parse,encode,number,scale,unit,same} = require('./json.cjs');
const EXPORT = 'org.opensmell.experimental.observation-core-export';
const RESULT_CONTEXT = 'org.opensmell.experimental.observation-result-context';
// Compare the Python JSON value model: integers remain exact, floats use
// binary64, and integer/float tokens remain distinct (as in Python dumps).
function validateExportGraph(graph) {
  need(object(graph) && !own(graph,'opensmell') && graph.format === 'org.opensmell.experimental.generic-resource-graph' && graph.version === '0.1' && Array.isArray(graph.resources), 'Expected unambiguous graph0.1');
  const ids = new Set();
  const ref = x => need(object(x) && string(x.resource_id), 'Structural resource reference required');
  const scheme = x => need(object(x) && string(x.id) && string(x.version), 'Versioned result scheme required');
  function list(o,k,check) {
    if (!own(o,k)) return;
    need(Array.isArray(o[k]), k+' requires array'); o[k].forEach(check);
  }
  const identifiers = o => list(o,'identifiers',x=>need(object(x) && string(x.scheme) && string(x.value),'External identifier requires scheme/value'));
  for (const r of graph.resources) {
    need(object(r) && string(r.id) && string(r.type) && !ids.has(r.id), 'Unique graph resource id/type required'); ids.add(r.id);
    need(!own(r,'type_version') || string(r.type_version), 'Explicit type_version requires text');
    if (r.type === 'org.opensmell.molecule' && r.type_version === '0.1') {
      identifiers(r);
      need(!own(r,'smiles') || string(r.smiles), 'Molecule SMILES requires text when present');
      need(own(r,'smiles') || (r.identifiers || []).length > 0, 'Molecule requires chemical identifier'); continue;
    }
    if (r.type === 'org.opensmell.annotation' && r.type_version === '0.1') {
      ref(r.subject); scheme(r.scheme); need(object(r.data),'Annotation data requires object'); continue;
    }
    if (own(r,'type_version') || !['stimulus','observation_target','observation'].includes(r.type)) continue;
    identifiers(r);
    if (r.type === 'stimulus') {
      if (own(r,'source') && r.source !== null) ref(r.source);
      list(r,'conditions',c=>{need(object(c) && string(c.property) && own(c,'value'),'Condition property/value required'); need(!own(c,'unit') || c.unit === null || string(c.unit),'Condition unit requires text/null');});
    } else if (r.type === 'observation') {
      ref(r.stimulus); if (own(r,'target') && r.target !== null) ref(r.target);
      need(!own(r,'context') || object(r.context), 'Observation context requires object');
      list(r,'results',x=>{need(object(x) && object(x.data),'Result/data require objects');scheme(x.scheme);});
    }
  }
}
function validateObservationExport(doc) {
  if (!own(doc,EXPORT)) return;
  const c = doc[EXPORT];
  need(object(c) && c.version === '0.1' && object(c.selection) && object(c.source), 'Supported observation export convention required');
  const source = c.source, selection = c.selection, encoded = source.data;
  need(source.encoding === 'base64' && typeof encoded === 'string' && encoded.length <= 4*Math.ceil(2097152/3)
    && encoded.length % 4 === 0 && /^[A-Za-z0-9+/]*={0,2}$/.test(encoded), 'Bounded strict Base64 graph required');
  const raw = Buffer.from(encoded,'base64');
  need(raw.toString('base64') === encoded, 'Canonical Base64 graph required');
  need(raw.length <= 2097152 && number(source.byte_count,'graph byte_count',true) === raw.length && source.sha256 === sha(raw), 'Graph integrity mismatch');
  const graph = parse(raw); validateExportGraph(graph);
  for (const k of ['observation_id','odor_id']) need(string(selection[k]) && selection[k].trim() && Array.from(selection[k]).length <= 128, 'Explicit bounded export selection IDs required');
  const observation = graph.resources.find(r=>r.id === selection.observation_id);
  need(observation && observation.type === 'observation' && !own(observation,'type_version'), 'Select recognized Observation contract');
  const index = number(selection.result_index,'result index',true);
  const selected = (observation.results || [])[index];
  need(object(selected) && selected.scheme.id === 'org.opensmell.perceptual.measurements' && selected.scheme.version === '0.1', 'Select quantitative result0.1; no fallback');
  need(Array.isArray(selected.data.measurements) && selected.data.measurements.length > 0, 'Selected quantitative measurements required');
  for (const m of selected.data.measurements) {
    need(object(m) && string(m.property) && m.property.trim(), 'Selected measurement property required');
    const bounds = scale(m.scale), value = number(m.value,'source measurement.value'); unit(m);
    need(bounds.min <= value && value <= bounds.max, 'Selected source measurement outside scale');
  }
  // Compare every projected/context field before consuming.
  const context = Object.create(null);
  for (const k of Object.keys(selected)) if (!['scheme','data'].includes(k)) context[k] = selected[k];
  const expected = {opensmell:'0.1',odor:{id:selection.odor_id,
    representations:[{type:'perceptual',scheme:selected.scheme,data:selected.data,
      provenance:{source_graph_sha256:source.sha256,observation_id:selection.observation_id,result_index:selection.result_index,
        scope:'Explicit selected supplied result; no authenticated or inferred odor equivalence'},[RESULT_CONTEXT]:context}],
    metadata:{description:'Explicit projection of one supplied observation result; not inferred chemistry or presentation.'}},
    [EXPORT]:{version:'0.1',operation:'passive-result-selection',selection:{observation_id:selection.observation_id,result_index:selection.result_index,odor_id:selection.odor_id},
      source:{encoding:'base64',data:encoded,sha256:source.sha256,byte_count:source.byte_count},
      limits:['Caller odor ID is not a chemical identity or stimulus/participant equivalence claim.',
        'Only selected result is projected; exact entire graph retains context, other results and unknown data.',
        'No unit conversion, normalization, averaging, transport, execution or measured odor result is established.',
        'Integrity/content identifiers are not source authentication.']}};
  need(same(doc,expected), 'Core export differs from source graph/selection; re-export');
}

// Private shared projection/revalidation; public planner remains planCoreBytes.
async function _projectCoreSelection(coreInput, index) {
  const core = bytes(coreInput,CORE_LIMIT);
  need(Number.isSafeInteger(index) && index >= 0, 'Explicit representation index required');
  const doc = parse(core);need(object(doc), 'Core object required');
  validateObservationExport(doc);
  const inspection = await inspectCoreBytes(core);
  need(inspection.report.status !== 'rejected', 'Core envelope/quantitative content rejected');
  const selected = doc.odor.representations[index];
  need(object(selected) && selected.type === 'perceptual' && selected.scheme.id === 'org.opensmell.perceptual.measurements' && selected.scheme.version === '0.1', 'Select perceptual measurements0.1; no fallback');
  const measurements = selected.data.measurements;
  need(Array.isArray(measurements) && measurements.length > 0, 'Measurements required');
  for (const m of measurements) {
    need(object(m) && string(m.property) && m.property.trim(), 'Measurement property required');
    const {min,max} = scale(m.scale), v = number(m.value,'measurement.value');
    need(min <= v && v <= max, 'Measurement outside scale'); unit(m);
  }
  const digest = sha(core), subject = `urn:opensmell:core-perceptual-selection:${digest}:${index}`;
  const context = Object.create(null);
  for (const k of Object.keys(selected)) if (!['scheme','data'].includes(k)) context[k] = selected[k];
  const projection = {format:'org.opensmell.experimental.generic-resource-graph',version:'0.1',
    [SELECTION]:{version:'0.1',representation_index:index,source:{encoding:'base64',data:core.toString('base64'),sha256:digest,byte_count:core.length}},
    resources:[{id:subject,type:'org.opensmell.experimental.core-perceptual-representation',type_version:'0.1',core_odor_id:doc.odor.id,
      scheme:selected.scheme,data:selected.data,core_representation_context:context}]};
  return {core,selected,projection,subject};
}

async function planCoreBytes(coreInput, profileInput, options) {
  const profileRaw = bytes(profileInput,1048576), profile = parse(profileRaw);
  const {representationIndex:index,duration} = options || {};
  need(typeof duration === 'number' && Number.isFinite(duration) && duration > 0, 'Positive finite duration required');
  const {core,selected,projection,subject} = await _projectCoreSelection(coreInput,index);
  const measurements = selected.data.measurements;
  need(object(profile) && profile.format === 'org.opensmell.experimental.mapping-profile' && profile.version === '0.1' && profile.mapper === 'perceptual', 'Explicit perceptual mapping profile0.1 required');
  const policy = profile[POLICY];
  need(object(policy) && policy.version === '0.1' && policy.normalization === NORMALIZATION, 'Explicit quantitative normalization policy required');
  need(Array.isArray(policy.measurements) && policy.measurements.length > 0, 'Policy measurements required');
  const expected = new Map();
  for (const m of policy.measurements) {
    need(object(m) && string(m.property) && m.property.trim() && !expected.has(m.property), 'Unique nonblank policy properties required');
    scale(m.scale); unit(m); expected.set(m.property,m);
  }
  const caps = profile.capabilities;
  need(object(caps) && caps.protocol_version === '0.1' && caps.type === 'capabilities' && string(caps.device_id) && Array.isArray(caps.channels), 'Supplied capabilities required');
  const minDuration = number(caps.min_duration,'min_duration'), maxDuration = number(caps.max_duration,'max_duration');
  need(minDuration > 0 && minDuration <= maxDuration && minDuration <= duration && duration <= maxDuration, 'Duration outside supplied capabilities');
  const channels = new Map();
  for (const c of caps.channels) {
    need(object(c), 'Capability channel required');
    const id = number(c.channel,'channel',true), min = number(c.min_intensity,'min_intensity'), max = number(c.max_intensity,'max_intensity');
    need(!channels.has(id) && 0 <= min && min <= max && max <= 1, 'Invalid/duplicate capability channel'); channels.set(id,{min,max});
  }
  need(Array.isArray(profile.bindings) && profile.bindings.length > 0, 'Explicit bindings required');
  const properties = new Set(), used = new Set(), commands = [];
  for (const b of profile.bindings) {
    need(object(b) && Object.keys(b).every(k=>['property','channel'].includes(k)) && string(b.property) && !properties.has(b.property), 'Unique explicit property/channel bindings required');
    const id = number(b.channel,'binding channel',true);
    need(!used.has(id) && channels.has(id) && expected.has(b.property), 'Duplicate/unsupported binding or absent policy');
    properties.add(b.property); used.add(id);
    const candidates = measurements.filter(m=>m.property === b.property);
    need(candidates.length === 1, 'Each bound property requires exactly one measurement');
    const m = candidates[0], e = expected.get(b.property), ms = scale(m.scale), es = scale(e.scale);
    need(own(m,'unit') === own(e,'unit') && m.unit === e.unit, 'Unit/presence mismatch');
    need(ms.min === es.min && ms.max === es.max, 'Scale/policy mismatch');
    const intensity = (number(m.value,'value')-ms.min)/(ms.max-ms.min), cap = channels.get(id);
    need(Number.isFinite(intensity) && cap.min <= intensity && intensity <= cap.max, 'Intensity outside capability');
    commands.push({channel:id,intensity});
  }
  need(properties.size === expected.size, 'Policy properties must equal bindings');
  const artifact = {format:'org.opensmell.experimental.offline-plan',version:'0.1',status:'planned',execution:'not_attempted',capability_basis:'supplied_profile_not_live_device',
    source:{input:'explicit Core perceptual projection (Node lossless JSON serialization)',sha256:sha(encode(projection)),document:projection},
    profile:{input:'supplied profile',sha256:sha(profileRaw),document:profile},request:{resource_id:subject,duration},
    plan:{commands,duration,extra:{mapper:'org.opensmell.experimental.core-perceptual-channel-mapper',source_resource_id:subject,normalization:NORMALIZATION,policy_key:POLICY}},
    limitations:['Experimental Node quantitative-only planner; exact Core bytes/opaque numeric tokens retained.',
      'Interpreted fields use a conservative finite binary64/safe-range subset; no unit conversion or missing-value fill.',
      'Source digest identifies the Node projection serialization, not Python sorted JSON serialization or authentication.',
      'Supplied capabilities/policy; no transport, command acceptance, physical or olfactory result.']};
  const output = Buffer.from(encode(artifact)+'\n');
  need(output.length <= 8*1048576, 'Offline plan exceeds8MiB');
  return Uint8Array.from(output);
}
module.exports = {planCoreBytes,_projectCoreSelection};
