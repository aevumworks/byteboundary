import assert from 'node:assert/strict';
import test from 'node:test';
import {replay} from './node-utf16-emissions.mjs';

test('valid UTF-16LE fixture: concatenation is not the per-emission UTF-8 contract',()=>{
  const {rows,witness}=replay();
  assert.equal(rows.reduce((n,r)=>n+r.partitions,0),400);
  for(const row of rows) {
    assert.equal(row.joinedMismatch,0);
    assert.equal(row.joinedTranscodeMismatch,0);
    assert.equal(row.textDecoderJoinedMismatch,0);
    assert.equal(row.textDecoderEmissionMismatch,0);
    assert.equal(row.unpairedEmission,row.emissionMismatch);
  }
  // The known native runtime observation is not a universal invariant:
  // if a new runtime fixes emission boundaries the replay may return zero.
  assert.equal(rows.find(r=>r.name==='bmp').emissionMismatch,0);
  const observed=rows.reduce((n,r)=>n+r.emissionMismatch,0);
  if (process.version==='v24.24.0'||process.version==='v22.24.0') {
    assert.equal(observed,228);
    assert.equal(witness.stringDecoderEmissions.join(''),'A🦤B');
    assert.equal(witness.stringDecoderTranscoded,'A��B');
  }
});
