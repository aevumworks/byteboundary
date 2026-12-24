// Offline, ordinary in-memory Node stream calibration; no filesystem service or sandbox.
import assert from 'node:assert/strict';
import {PassThrough} from 'node:stream';
import {StringDecoder} from 'node:string_decoder';
import {TextDecoder} from 'node:util';

const fixtures = [
  ['ascii', Buffer.from('plain'), 'plain'],
  ['multilingual', Buffer.from('A€中😀Z'), 'A€中😀Z'],
  ['initial_bom', Buffer.from('\uFEFFab'), '\uFEFFab'],
  ['two_boms', Buffer.from('\uFEFFA\uFEFFB'), '\uFEFFA\uFEFFB'],
  ['literal_replacement', Buffer.from('a\uFFFDb'), 'a\uFFFDb'],
  ['malformed_middle', Buffer.from([65,226,130,66]), 'A\uFFFDB'],
  ['truncated_tail', Buffer.from([65,226,130]), 'A\uFFFD'],
  ['truncated_bom', Buffer.from([239,187]), '\uFFFD'],
  ['empty', Buffer.alloc(0), ''],
];
function* splits(bytes) {
  yield [bytes];
  for (let i = 1; i < bytes.length; ++i) {
    yield [bytes.subarray(0,i), bytes.subarray(i)];
    for (let j = i+1; j < bytes.length; ++j)
      yield [bytes.subarray(0,i), bytes.subarray(i,j), bytes.subarray(j)];
  }
}
async function passThrough(parts) {
  const stream = new PassThrough();
  stream.setEncoding('utf8');
  return new Promise((resolve,reject) => {
    let text = '';
    stream.on('data', value => { assert.equal(typeof value, 'string'); text += value; });
    stream.on('end', () => resolve(text));
    stream.on('error', reject);
    for (const part of parts) stream.write(part);
    stream.end();
  });
}
const methods = ['fresh_chunks','decoder_end','decoder_no_end','set_encoding','whatwg_preserving_bom'];
const total = Object.fromEntries(methods.map(name=>[name,0]));
let trials=0;
const rows=[];
for (const [name,bytes,expected] of fixtures) {
  assert.equal(bytes.toString('utf8'),expected,name);
  const mismatches=Object.fromEntries(methods.map(key=>[key,0]));
  let count=0;
  for (const parts of splits(bytes)) {
    ++count;
    const decoder = new StringDecoder('utf8');
    const prefix = parts.map(b=>decoder.write(b)).join('');
    const td = new TextDecoder('utf-8',{ignoreBOM:true});
    const outcomes = {
      fresh_chunks: parts.map(b=>b.toString('utf8')).join(''),
      decoder_no_end: prefix,
      decoder_end: prefix + decoder.end(),
      set_encoding: await passThrough(parts),
      whatwg_preserving_bom: parts.map(b=>td.decode(b,{stream:true})).join('')+td.decode(),
    };
    for (const method of methods) if (outcomes[method] !== expected) ++mismatches[method];
  }
  const n = Math.max(0,bytes.length-1);
  assert.equal(count,1+n+n*(n-1)/2);
  for (const m of methods) total[m] += mismatches[m];
  trials+=count;
  rows.push({name,bytes:bytes.length,partitions:count,mismatches});
}
const report={node:process.version,reference:'whole Buffer.toString(utf8), replacement policy, BOM preserved',trials,mismatches:total,rows};
console.log(JSON.stringify(report,null,2));
assert.equal(total.decoder_end,0);
assert.equal(total.set_encoding,0);
assert.equal(total.whatwg_preserving_bom,0);
assert.ok(total.fresh_chunks>0);
assert.ok(total.decoder_no_end>0);
