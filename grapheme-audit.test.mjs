import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync,writeFileSync,readFileSync,rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { auditGraphemes } from './grapheme-audit.mjs';

test('ASCII and distinct code points can be cut independently',()=>{
  const r=auditGraphemes(Buffer.from('A鹈🦤B'),3);
  assert.equal(r.partitions,7);
  assert.equal(r.independentMismatches,0);
  assert.equal(r.wholeGraphemes,4);
});
test('combining mark, flag and CRLF clusters reveal boundary changes',()=>{
  const r=auditGraphemes(Buffer.from('a\u0301🇨🇳\r\n'),3);
  assert.equal(r.codePoints,6);
  assert.equal(r.wholeGraphemes,3);
  assert.equal(r.partitions,16);
  assert.equal(r.independentMismatches,12);
  assert.deepEqual(r.firstMismatch,[1]);
});
test('literal BOM and empty text are explicit controls',()=>{
  assert.equal(auditGraphemes(Buffer.from('\ufeffa')).codePoints,2);
  assert.equal(auditGraphemes(Buffer.alloc(0)).partitions,1);
});
test('invalid UTF-8 and over-budget inputs are refused',()=>{
  assert.throws(()=>auditGraphemes(Buffer.from([0xe4,0xb8])));
  assert.throws(()=>auditGraphemes(Buffer.alloc(1025)));
  assert.throws(()=>auditGraphemes(Buffer.from('a'.repeat(65)),3));
  assert.throws(()=>auditGraphemes(Buffer.alloc(0),4));
});
test('CLI exits 0/1/2, never emits source text or writes input',()=>{
  const dir=mkdtempSync(join(tmpdir(),'grapheme-audit-'));
  try {
    const path=join(dir,'text.txt');
    const cli=fileURLToPath(new URL('./grapheme-audit.mjs',import.meta.url));
    for (const [bytes,code] of [[Buffer.from('plain'),0],[Buffer.from('Z秘密a\u0301'),1],[Buffer.from([0xff]),2]]) {
      writeFileSync(path,bytes);
      const proc=spawnSync(process.execPath,[cli,path],{encoding:'utf8'});
      assert.equal(proc.status,code,proc.stderr);
      assert.ok(!proc.stdout.includes('秘密'));
      assert.deepEqual(readFileSync(path),bytes);
    }
  } finally { rmSync(dir,{recursive:true,force:true}); }
});
