import test from 'node:test';
import assert from 'node:assert/strict';
import {FormComponentDecoder} from './stream-form-component.mjs';
import {decodeParts,replay} from './form-component-replay.mjs';
test('native whole form control agrees with strict streaming across cuts',()=>{
  const r=replay();
  assert.ok(r.totals.fresh_wrong>0);
  assert.equal(r.totals.strict_stream_wrong,0);
  assert.ok(r.invalid_partitions_rejected>0);
});
test('field delimiters, raw Unicode and wrong types are outside accepted input',()=>{
  for(const value of ['a&b','a=b','鹈','a b',23,null]) {
    const d=new FormComponentDecoder();
    assert.throws(()=>d.write(value)); assert.throws(()=>d.finish());
  }
});
test('fatal errors invalidate subsequent operations; EOF checks both layers',()=>{
  for(const v of ['%','%1','%F0%9F']) {
    const d=new FormComponentDecoder(); d.write(v);
    assert.throws(()=>d.finish()); assert.throws(()=>d.write('x'));
  }
  const d=new FormComponentDecoder(); assert.equal(d.write('x'),'x');
  assert.throws(()=>d.write('%z')); assert.throws(()=>d.write('a'));
  assert.equal(decodeParts(['%EF','%BB','%BF','%00','+','%2B']),'\uFEFF\0 +');
});
