import assert from 'node:assert/strict';
import {FormComponentDecoder} from './stream-form-component.mjs';
import {pathToFileURL} from 'node:url';

export function* partitions(s) {
  yield [s];
  for (let i=1;i<s.length;i++) {
    yield [s.slice(0,i),s.slice(i)];
    for(let j=i+1;j<s.length;j++) yield [s.slice(0,i),s.slice(i,j),s.slice(j)];
  }
}
export function decodeParts(parts) {
  const decoder = new FormComponentDecoder();
  return parts.map(p=>decoder.write(p)).join('') + decoder.finish();
}
export function replay() {
  const valid = ['plain','one+two','%2B%20+','A%E9%B9%88B','%F0%9F%A6%A4',
    '%EF%BB%BFx','%26%3D','%25%00','x%41y',''];
  const rows = valid.map(encoded => {
    const expected = decodeURIComponent(encoded.replaceAll('+',' '));
    assert.equal(new URLSearchParams('v='+encoded).get('v'), expected);
    const row = {encoded, partitions:0, fresh_wrong:0, strict_stream_wrong:0};
    for (const parts of partitions(encoded)) {
      row.partitions++;
      row.fresh_wrong += Number(parts.map(p=>new URLSearchParams('v='+p).get('v')).join('') !== expected);
      row.strict_stream_wrong += Number(decodeParts(parts) !== expected);
      assert.equal(decodeParts(parts.flatMap(p=>['',p,''])),expected);
    }
    assert.equal(row.strict_stream_wrong,0);
    return row;
  });
  const invalid=['%','%2','%GG','%E9','%C0%AF','%ED%A0%80','%F4%90%80%80','%80','A%F0%9F'];
  let rejected=0;
  for(const encoded of invalid) {
    assert.throws(()=>decodeURIComponent(encoded.replaceAll('+',' ')));
    for(const parts of partitions(encoded)) {
      assert.throws(()=>decodeParts(parts)); rejected++;
    }
  }
  return {node:process.version,rows,totals:rows.reduce((a,r)=>({partitions:a.partitions+r.partitions,
    fresh_wrong:a.fresh_wrong+r.fresh_wrong,strict_stream_wrong:a.strict_stream_wrong+r.strict_stream_wrong}),
  {partitions:0,fresh_wrong:0,strict_stream_wrong:0}),invalid_partitions_rejected:rejected};
}
if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href)
  console.log(JSON.stringify(replay(),null,2));
