import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import test from 'node:test';
const cases=[['composed','e\u0301 é é','é'],['ligature','ﬃ fi ffi','fi'],['full-ligature','ﬃ ffi','ffi'],['reorder','a\u0315\u0300 a\u0300\u0315','à'],['reorder-whole','a\u0315\u0300 a\u0300\u0315','à\u0315'],['hangul','가 가','가'],['width','Ａ A Ａ','A'],['emoji','🦤e\u0301 🦤é','é'],['isolated-part','e\u0301','e']];
test('V8 native normalization and byte lengths independently agree on all fixed original spans',()=>{
 const observed=JSON.parse(readFileSync(new URL('./observed-normalization-spans.json',import.meta.url)));
 for(const [name,text,q] of cases)for(const form of ['NFC','NFKC']){
  const a=Array.from(text),needle=q.normalize(form),whole=text.normalize(form),spans=[];
  for(let i=0;i<a.length;i++)for(let j=i+1;j<=a.length;j++){
   const p=a.slice(0,i).join(''),s=a.slice(j).join(''),v=a.slice(i,j).join('').normalize(form);
   if(v===needle&&p.normalize(form)+v+s.normalize(form)===whole)spans.push([Buffer.byteLength(p),Buffer.byteLength(a.slice(0,j).join(''))]);
  }
  let hits=0;for(let at=whole.indexOf(needle);at>=0;at=whole.indexOf(needle,at+1)){hits++;}
  const ref=observed.cases.find(r=>r.case===name&&r.form===form);assert.deepEqual(spans,ref.spans);assert.equal(hits,ref.normalized_hits);assert.equal(hits-spans.length,ref.unmapped_hits);
 }
});
