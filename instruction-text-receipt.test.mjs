import {test} from 'node:test';
import assert from 'node:assert/strict';
import {decodeInstruction,readInstruction,sha256} from './instruction-text-receipt.mjs';
import {mkdtempSync,writeFileSync,readFileSync,rmSync} from 'node:fs';
import {join} from 'node:path';
import {tmpdir} from 'node:os';

test('BOM-aware exact text; literal replacement, CRLF and interior BOM preserved',()=>{
    const text='A\r\n中文😀\uFFFD\uFEFF',plain=Buffer.from(text);
    const a=decodeInstruction(plain),b=decodeInstruction(Buffer.concat([Buffer.from('fffe','hex'),Buffer.from(text,'utf16le')]));
    assert.equal(a.text,text);assert.equal(b.text,text);
    assert.equal(a.receipt.textSha256,b.receipt.textSha256);
    assert.notEqual(a.receipt.rawSha256,b.receipt.rawSha256);
    assert.equal(decodeInstruction(Buffer.from('efbbbfefbbbf78','hex')).text,'\uFEFFx');
});
test('refuse malformed, partial and nul rather than substituting',()=>{
    for(const hex of ['e228a1','fffe4100ff','feff0041ff','fffe00d8','fffe000000001100','0000feff00000041ff','41004200','e9','410042'])
        assert.throws(()=>decodeInstruction(Buffer.from(hex,'hex')));
});
test('independent pin and read only local file',()=>{
    const dir=mkdtempSync(join(tmpdir(),'instruction-test-'));
    try{
        const p=join(dir,'data.md'),bytes=Buffer.from('😀 中文');writeFileSync(p,bytes);
        const got=readInstruction(p,sha256(bytes),sha256(bytes));
        assert.equal(got.rawSha256,sha256(bytes));
        assert.throws(()=>readInstruction(p,'0'.repeat(64)));
        assert.throws(()=>readInstruction(p,undefined,'0'.repeat(64)));
        assert.deepEqual(readFileSync(p),bytes);
    }finally{rmSync(dir,{recursive:true,force:true});}
});
