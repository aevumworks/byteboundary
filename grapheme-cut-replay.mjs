// Compare whole-text grapheme segmentation with segmentation after code-point cuts.
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';

const SHA = 'e2d134d2c52919bace503ebb6a551c1855fe1a1faec18478c78fff254a1793ec';
if (process.argv.length !== 3) throw new Error('usage: node grapheme-cut-replay.mjs GraphemeBreakTest-17.txt');
const raw = readFileSync(process.argv[2]);
if (createHash('sha256').update(raw).digest('hex') !== SHA) throw new Error('expected pinned Unicode 17.0.0 GraphemeBreakTest');
const segmenter = new Intl.Segmenter('en', {granularity:'grapheme'});
const segments = text => [...segmenter.segment(text)].map(x=>x.segment);
const equal = (a,b) => a.length===b.length && a.every((v,i)=>v===b[i]);

function parse(line) {
  const text = line.split('#',1)[0].trim();
  if (!text) return null;
  const fields = text.split(/\s+/);
  if (fields.length % 2 !== 1 || fields[0] !== '÷' || fields.at(-1) !== '÷') throw new Error('bad test boundaries');
  const cps = [], expected = [], breaks = [0];
  let current = '';
  for (let i=1;i<fields.length;i+=2) {
    if (!/^[0-9A-F]{4,6}$/.test(fields[i]) || !['÷','×'].includes(fields[i+1])) throw new Error('bad test token');
    const cp = String.fromCodePoint(parseInt(fields[i],16));
    cps.push(cp);
    current += cp;
    if (fields[i+1] === '÷') {
      expected.push(current); breaks.push(cps.length); current='';
    }
  }
  return {cps, expected, breaks};
}

// Experimental carry-last policy; the pending cluster may grow without bound.
function carryLast(chunks) {
  let carry = '';
  const out = [];
  for (const next of chunks) {
    const parts = segments(carry+next);
    carry = parts.pop() ?? '';
    out.push(...parts);
  }
  if (carry) out.push(carry);
  return out;
}

const totals = [0,1,2].map(cuts=>({cuts,partitions:0,independentMismatches:0,
  carryLastMismatches:0,cutInsideOfficialCluster:0,boundaryPredictionDisagreements:0}));
let rows=0,wholeMismatches=0,maxCodePoints=0;
for (const line of raw.toString('utf8').split(/\r?\n/)) {
  const fixture=parse(line);
  if (!fixture) continue;
  rows++;
  const {cps,expected,breaks}=fixture;
  maxCodePoints=Math.max(maxCodePoints,cps.length);
  const full=segments(cps.join(''));
  if (!equal(full,expected)) wholeMismatches++;
  function check(cuts) {
    const bounds=[0,...cuts,cps.length];
    const chunks=bounds.slice(1).map((right,i)=>cps.slice(bounds[i],right).join(''));
    if (chunks.join('')!==cps.join('')) throw new Error('code point preservation violated');
    const t=totals[cuts.length];
    t.partitions++;
    const mismatch=!equal(chunks.flatMap(segments),expected);
    const inside=cuts.some(i=>!breaks.includes(i));
    t.independentMismatches+=Number(mismatch);
    t.carryLastMismatches+=Number(!equal(carryLast(chunks),expected));
    t.cutInsideOfficialCluster+=Number(inside);
    t.boundaryPredictionDisagreements+=Number(mismatch!==inside);
  }
  check([]);
  for (let i=1;i<cps.length;i++) {
    check([i]);
    for (let j=i+1;j<cps.length;j++) check([i,j]);
  }
}
console.log(JSON.stringify({node:process.version,icu:process.versions.icu,unicode:process.versions.unicode,
  rows,wholeMismatches,maxCodePoints,totals},null,2));
