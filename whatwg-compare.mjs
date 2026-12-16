// node whatwg-compare.mjs   (offline; no dependencies)
// Independent WHATWG TextDecoder calibration, not a browser or a Python test.
// Every interior cut appears once. Unsplit decoding is the reference, not a trial.
import assert from 'node:assert/strict';
import {TextDecoder, TextEncoder} from 'node:util';

const utf8 = s => new TextEncoder().encode(s);
const fixtures = [
  ['ascii', utf8('plain'), 'plain'],
  ['multilingual', utf8('A€中😀Z'), 'A€中😀Z'],
  ['initial_bom', utf8('\uFEFFab'), 'ab'],
  ['initial_and_later_bom', utf8('\uFEFFA\uFEFFB'), 'A\uFEFFB'],
  ['literal_replacement', utf8('a\uFFFDb'), 'a\uFFFDb'],
  ['malformed_middle', Uint8Array.of(65,226,130,66), 'A\uFFFDB', true],
  ['truncated_tail', Uint8Array.of(65,226,130), 'A\uFFFD', true],
];

function observe(run) {
  try { return run(); }
  catch (e) {
    if (e instanceof TypeError && e.code === 'ERR_ENCODING_INVALID_ENCODED_DATA') return null;
    throw e;
  }
}
// null denotes rejection. Equal rejections compare acceptance only, not error offsets.
function classify(ref, got) {
  if (ref === null) return got === null ? 'both_reject' : 'unexpected_accept';
  if (got === null) return 'unexpected_reject';
  return ref === got ? 'exact' : 'changed_text';
}
function run(parts, method, fatal) {
  const fresh = () => new TextDecoder('utf-8', {fatal}); // default ignoreBOM=false
  return observe(() => {
    if (method === 'independent') return parts.map(b => fresh().decode(b)).join('');
    const d = fresh();
    const prefix = parts.map(b => d.decode(b, {stream:true})).join('');
    return method === 'stream' ? prefix + d.decode() : prefix;
  });
}

const report = {node:process.version, encoding:'utf-8', ignoreBOM:false, modes:{}};
for (const fatal of [false,true]) {
  const counts = () => ({exact:0, both_reject:0, changed_text:0, unexpected_reject:0, unexpected_accept:0});
  const totals = {independent:counts(), stream:counts(), stream_without_eof:counts()};
  const rows = [];
  let cuts = 0;
  for (const [name, bytes, expected, invalid] of fixtures) {
    const ref = observe(() => new TextDecoder('utf-8',{fatal}).decode(bytes));
    assert.equal(ref, invalid && fatal ? null : expected, name);
    const differences = {independent:[], stream:[], stream_without_eof:[]};
    for (let i = 1; i < bytes.length; ++i) {
      ++cuts;
      const parts = [bytes.subarray(0,i), bytes.subarray(i)];
      for (const method of Object.keys(totals)) {
        const result = run(parts, method, fatal);
        const outcome = classify(ref, result);
        totals[method][outcome]++;
        if (ref !== result) differences[method].push(i);
        if (method === 'stream') assert.equal(result, ref, name + ' cut ' + i);
        if (name === 'initial_and_later_bom' && i === 4 && method === 'independent')
          assert.equal(result, 'AB'); // Valid cut, but a second decoder consumes the later U+FEFF.
        if (name === 'truncated_tail' && method === 'stream_without_eof') assert.equal(result, 'A');
      }
    }
    rows.push({name,hex:Buffer.from(bytes).toString('hex'),cuts:bytes.length-1,differences});
  }
  assert.equal(cuts,35);
  assert.equal(totals.stream_without_eof[fatal ? 'unexpected_accept' : 'changed_text'],2);
  report.modes[fatal ? 'fatal' : 'replacement'] = {cuts,totals,rows};
}
console.log(JSON.stringify(report,null,2));
