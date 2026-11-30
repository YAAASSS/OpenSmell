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

async function planCoreBytes(coreInput, profileInput, options) {
  const core = bytes(coreInput,CORE_LIMIT), profileRaw = bytes(profileInput,1048576);
  const {representationIndex:index,duration} = options || {};
  need(Number.isSafeInteger(index) && index >= 0, 'Explicit representation index required');
  need(typeof duration === 'number' && Number.isFinite(duration) && duration > 0, 'Positive finite duration required');
  const doc = parse(core), profile = parse(profileRaw);
  need(object(doc) && !own(doc,'org.opensmell.experimental.observation-core-export'), 'Observation-export consistency requires Python; revalidation is not bypassed');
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
