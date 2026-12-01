"use strict";
// Node-only, passive Core quantitative planning. Original number tokens are
// retained in the projection; only explicitly interpreted fields become Number.
const {createHash} = require('node:crypto');
const {inspectCoreBytes, CORE_LIMIT} = require('./reader.cjs');
const SELECTION = 'org.opensmell.experimental.core-perceptual-selection';
const POLICY = 'org.opensmell.experimental.core-perceptual-policy';
const NORMALIZATION = 'value-minus-min-over-range';
const own = (o,k) => Object.prototype.hasOwnProperty.call(o,k);
class NumericToken { constructor(raw) { this.raw = raw; } }
const object = x => x !== null && typeof x === 'object' && !Array.isArray(x) && !(x instanceof NumericToken);
const string = x => typeof x === 'string' && x.length > 0;
function need(ok, message) { if (!ok) throw new Error(message); }
const sha = raw => createHash('sha256').update(raw).digest('hex');
function bytes(input, limit) {
  need(input instanceof Uint8Array && input.byteLength <= limit, `Bytes required within ${limit}`);
  return Buffer.from(input);
}
function parse(raw) {
  const text = new TextDecoder('utf-8', {fatal:true,ignoreBOM:true}).decode(raw);
  need(!text.startsWith('\ufeff'), 'Planning requires UTF-8 JSON without BOM');
  JSON.parse(text); // Syntax only, never use its rounded object for interpretation.
  let pos = 0;
  const space = () => { while (/\s/.test(text[pos] || 'x')) pos++; };
  function quoted() {
    const start = pos++;
    while (text[pos] !== '"') { if (text[pos] === '\\') pos++; pos++; }
    pos++; return JSON.parse(text.slice(start,pos));
  }
  function value(depth) {
    need(depth <= 64, 'JSON nesting exceeds64 levels'); space();
    if (text[pos] === '{') {
      pos++; space(); const result = Object.create(null);
      while (text[pos] !== '}') {
        const key = quoted(); space(); pos++;
        need(!own(result,key), 'Duplicate JSON key'); result[key] = value(depth+1); space();
        if (text[pos] !== ',') break; pos++; space();
      }
      pos++; return result;
    }
    if (text[pos] === '[') {
      pos++; space(); const result = [];
      while (text[pos] !== ']') { result.push(value(depth+1)); space(); if (text[pos] !== ',') break; pos++; space(); }
      pos++; return result;
    }
    if (text[pos] === '"') return quoted();
    const start = pos; while (pos < text.length && !/[\s,\]}]/.test(text[pos])) pos++;
    const token = text.slice(start,pos);
    if (/^-?\d/.test(token)) {
      need(token.length <= 4300, 'Numeric token exceeds supported length');
      if (/[.eE]/.test(token)) need(Number.isFinite(Number(token)), 'Overflowed JSON exponent');
      return new NumericToken(token);
    }
    return JSON.parse(token);
  }
  return value(0);
}
function encode(x) {
  if (x instanceof NumericToken) return x.raw;
  if (Array.isArray(x)) return '['+x.map(encode).join(',')+']';
  if (object(x)) return '{'+Object.keys(x).map(k=>JSON.stringify(k)+':'+encode(x[k])).join(',')+'}';
  return JSON.stringify(x);
}
function number(x, name, integer = false) {
  need(x instanceof NumericToken, `${name} requires a JSON number`);
  const n = Number(x.raw);
  need(Number.isFinite(n) && Math.abs(n) <= Number.MAX_SAFE_INTEGER, `${name} exceeds safe interpreted numeric range`);
  need(n !== 0 || !/[1-9]/.test(x.raw.split(/[eE]/)[0]), `${name} underflows binary64`);
  if (integer) need(/^-?\d+$/.test(x.raw) && Number.isSafeInteger(n) && n >= 0, `${name} requires a nonnegative integer token`);
  return n;
}
function scale(x) {
  need(object(x), 'Explicit scale required');
  const min = number(x.min,'scale.min'), max = number(x.max,'scale.max');
  need(min < max, 'Scale requires min<max'); return {min,max};
}
function unit(x) { need(!own(x,'unit') || x.unit === null || (string(x.unit) && x.unit.trim()), 'Invalid unit'); }

const EXPORT = 'org.opensmell.experimental.observation-core-export';
const RESULT_CONTEXT = 'org.opensmell.experimental.observation-result-context';
// Compare the Python JSON value model: integers remain exact, floats use
// binary64, and integer/float tokens remain distinct (as in Python dumps).
function same(a,b) {
  if (a instanceof NumericToken || b instanceof NumericToken) {
    if (!(a instanceof NumericToken && b instanceof NumericToken)) return false;
    const ai = /^-?\d+$/.test(a.raw), bi = /^-?\d+$/.test(b.raw);
    return ai === bi && (ai ? BigInt(a.raw) === BigInt(b.raw) : Object.is(Number(a.raw),Number(b.raw)));
  }
  if (Array.isArray(a) || Array.isArray(b)) return Array.isArray(a) && Array.isArray(b) && a.length === b.length && a.every((v,i)=>same(v,b[i]));
  if (object(a) || object(b)) return object(a) && object(b) && Object.keys(a).length === Object.keys(b).length && Object.keys(a).every(k=>own(b,k) && same(a[k],b[k]));
  return a === b;
}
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

async function planCoreBytes(coreInput, profileInput, options) {
  const core = bytes(coreInput,CORE_LIMIT), profileRaw = bytes(profileInput,1048576);
  const {representationIndex:index,duration} = options || {};
  need(Number.isSafeInteger(index) && index >= 0, 'Explicit representation index required');
  need(typeof duration === 'number' && Number.isFinite(duration) && duration > 0, 'Positive finite duration required');
  const doc = parse(core), profile = parse(profileRaw);
  need(object(doc), 'Core object required');
  validateObservationExport(doc);
  const inspection = await inspectCoreBytes(core);
  need(inspection.report.status !== 'rejected', 'Core envelope/quantitative content rejected');
  const selected = doc.odor.representations[index];
  need(object(selected) && selected.type === 'perceptual' && selected.scheme.id === 'org.opensmell.perceptual.measurements' && selected.scheme.version === '0.1', 'Select perceptual measurements0.1; no fallback');
  need(object(profile) && profile.format === 'org.opensmell.experimental.mapping-profile' && profile.version === '0.1' && profile.mapper === 'perceptual', 'Explicit perceptual mapping profile0.1 required');
  const policy = profile[POLICY];
  need(object(policy) && policy.version === '0.1' && policy.normalization === NORMALIZATION, 'Explicit quantitative normalization policy required');
  need(Array.isArray(policy.measurements) && policy.measurements.length > 0, 'Policy measurements required');
  const expected = new Map();
  for (const m of policy.measurements) {
    need(object(m) && string(m.property) && m.property.trim() && !expected.has(m.property), 'Unique nonblank policy properties required');
    scale(m.scale); unit(m); expected.set(m.property,m);
  }
  const measurements = selected.data.measurements;
  need(Array.isArray(measurements) && measurements.length > 0, 'Measurements required');
  for (const m of measurements) {
    need(object(m) && string(m.property) && m.property.trim(), 'Measurement property required');
    const {min,max} = scale(m.scale), v = number(m.value,'measurement.value');
    need(min <= v && v <= max, 'Measurement outside scale'); unit(m);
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
  const digest = sha(core), subject = `urn:opensmell:core-perceptual-selection:${digest}:${index}`;
  const context = Object.create(null);
  for (const k of Object.keys(selected)) if (!['scheme','data'].includes(k)) context[k] = selected[k];
  const projection = {format:'org.opensmell.experimental.generic-resource-graph',version:'0.1',
    [SELECTION]:{version:'0.1',representation_index:index,source:{encoding:'base64',data:core.toString('base64'),sha256:digest,byte_count:core.length}},
    resources:[{id:subject,type:'org.opensmell.experimental.core-perceptual-representation',type_version:'0.1',core_odor_id:doc.odor.id,
      scheme:selected.scheme,data:selected.data,core_representation_context:context}]};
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
module.exports = {planCoreBytes};
