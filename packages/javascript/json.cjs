'use strict';
// Private lossless Node JSON boundary shared by planning and dossier verification.
const {createHash} = require('node:crypto');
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

module.exports={own,NumericToken,object,string,need,sha,bytes,parse,encode,number,scale,unit,same};
