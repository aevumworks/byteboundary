import { test } from "node:test";
import assert from "node:assert/strict";
import { Base64DecodeStream } from "./stream-base64.mjs";
import { replay,partitions } from "./base64-cut-replay.mjs";

test("native Buffer controls at all finite ASCII partitions",()=>{
  const result=replay();
  assert.equal(result.layouts,6553);
  assert.ok(result.naiveFailures>0); assert.equal(result.onlineFailures,0);
  assert.equal(result.maxCarry,3);
});
test("reject malformed and noncanonical sequences at every partition",()=>{
  for(const value of ["A","AA","AAA","AA=","A===","AAAA=","AB==","AAB=","AA==A","AA==AA==","A A=","AA-=","AA=_","AAA\n","====","AAAA\u{1f921}"]){
    for(const chunks of partitions(value)){
      const decoder=new Base64DecodeStream();
      assert.throws(()=>{ chunks.map(s=>decoder.write(s)); decoder.finish(); },undefined,value);
      assert.throws(()=>decoder.finish());
    }
  }
});
test("bounded pending state on a large known byte stream, including empty chunks",()=>{
  const bytes=Buffer.alloc(256*1024+2);
  for(let i=0;i<bytes.length;i++) bytes[i]=(i*71)%256;
  const encoded=bytes.toString("base64");
  for(const size of [3,5,4093,65536]){
    const decoder=new Base64DecodeStream(), parts=[];
    for(let i=0;i<encoded.length;i+=size){
      parts.push(decoder.write(encoded.slice(i,i+size)),decoder.write(""));
    }
    parts.push(decoder.finish()); assert.deepEqual(Buffer.concat(parts),bytes);
    assert.ok(decoder.pendingHighWater<=3);
  }
});
test("exhaust every padded terminal quantum and all nonzero unused-bit alternatives",()=>{
  const alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
  let accepted=0,rejected=0;
  for(const bytes of [1,2]){
    const bits=bytes===1?4:2;
    for(let n=0;n<2**(bytes*8);n++){
      const payload=bytes===1?Buffer.from([n]):Buffer.from([n>>8,n&255]);
      const encoded=payload.toString("base64");
      const index=bytes===1?1:2;
      const char=alphabet.indexOf(encoded[index]);
      const decoder=new Base64DecodeStream();
      assert.deepEqual(Buffer.concat([decoder.write(encoded.slice(0,3)),
        decoder.write(encoded.slice(3)),decoder.finish()]),payload);
      accepted++;
      for(let tail=1;tail<2**bits;tail++){
        const invalid=encoded.slice(0,index)+alphabet[char|tail]+encoded.slice(index+1);
        const s=new Base64DecodeStream();
        assert.throws(()=>s.write(invalid));
        rejected++;
      }
    }
  }
  assert.equal(accepted,65792); assert.equal(rejected,200448);
});
