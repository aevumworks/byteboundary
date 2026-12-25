// Quantify retained-cluster work in a controlled local segmentation replay.
import assert from 'node:assert/strict';
import { performance } from 'node:perf_hooks';

const segmenter = new Intl.Segmenter('en',{granularity:'grapheme'});
const segment = s => [...segmenter.segment(s)].map(x=>x.segment);

function carry(chunks, limit = Infinity) {
  let pending='', scannedUnits=0, maxPending=0, emitted=[];
  for (const chunk of chunks) {
    const input=pending+chunk;
    scannedUnits+=input.length;
    const parts=segment(input);
    pending=parts.pop()??'';
    const count=[...pending].length;
    maxPending=Math.max(maxPending,count);
    if(count>limit) return {status:'pending_limit_exceeded', scannedUnits,maxPending,emitted:emitted.length};
    emitted.push(...parts);
  }
  if(pending) emitted.push(pending);
  return {status:'complete',scannedUnits,maxPending,emitted:emitted.length,segments:emitted};
}

function summarize(result, expected) {
  const {segments,...rest}=result;
  return {...rest,exact:segments!==undefined&&JSON.stringify(segments)===JSON.stringify(expected)};
}

const rows=[];
for(const length of [64,128,256,512,1024,2048]) {
  // A single extended cluster with increasing count of combining marks.
  const source='a'+'\u0301'.repeat(length-1)+'Z';
  const chunks=[...source];
  const expected=segment(source);
  assert.equal(expected.length,2);
  const one=performance.now();
  const direct=carry(chunks);
  const elapsedMs=performance.now()-one;
  const groups=[];
  for(let i=0;i<chunks.length;i+=64)groups.push(chunks.slice(i,i+64).join(''));
  const batched=carry(groups);
  const bounded=carry(chunks,256);
  assert.deepEqual(direct.segments,expected);
  assert.deepEqual(batched.segments,expected);
  assert.equal(direct.maxPending,length);
  assert.equal(direct.scannedUnits,length*(length+1)/2+length+1);
  assert.equal(bounded.status,length<=256?'complete':'pending_limit_exceeded');
  rows.push({length,oneScalar:summarize(direct,expected),group64:summarize(batched,expected),
    pendingLimit256:summarize(bounded,expected),elapsedMs:Number(elapsedMs.toFixed(3))});
}
const ascii='A'.repeat(2048)+'Z', ordinary=carry([...ascii],256);
assert.deepEqual(ordinary.segments,segment(ascii));
assert.equal(ordinary.maxPending,1);
console.log(JSON.stringify({node:process.version,icu:process.versions.icu,rows,
  asciiControl:summarize(ordinary,segment(ascii))},null,2));
