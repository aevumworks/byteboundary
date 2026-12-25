import test from 'node:test';
import assert from 'node:assert/strict';
import {auditCarry} from './grapheme-budget-audit.mjs';

test('ordinary, combining and emoji chunks agree when completed',()=>{
  for(const x of ['ABC','a\u0301Z','🇨🇳🇯🇵','👩‍💻','\r\n','각'])
    assert.equal(auditCarry([...x]).matched,true);
});
test('budget outcomes never claim a partial match',()=>{
  const long=[...'a'+'\u0301'.repeat(511)+'Z'];
  assert.equal(auditCarry(long).status,'pending_limit');
  const work=auditCarry(long,{maxPendingUnits:1024,maxWorkUnits:1000});
  assert.equal(work.status,'work_limit');
  assert.equal(work.matched,null);
  assert.ok(work.submittedSegmentUnits<=1000);
  assert.equal(auditCarry(['hello'],{maxChunkUnits:4}).status,'chunk_size_limit');
  assert.equal(auditCarry(['12','34'],{maxSourceUnits:3}).status,'source_size_limit');
  assert.equal(auditCarry(['a','b'],{maxChunks:1}).status,'chunk_count_limit');
});
test('reference segmentation is included in the work cap',()=>{
  assert.equal(auditCarry(['abc'],{maxWorkUnits:5}).status,'work_limit');
  assert.equal(auditCarry(['abc'],{maxWorkUnits:6}).matched,true);
});
test('ambiguous UTF-16 and invalid budgets are refused',()=>{
  assert.throws(()=>auditCarry(['\ud800']));
  assert.throws(()=>auditCarry(['x'],{maxPendingUnits:99999}));
});
