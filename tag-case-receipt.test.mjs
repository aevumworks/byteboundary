import {fileURLToPath} from "node:url";
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,mkdtempSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {spawnSync} from 'node:child_process';
import {receipt} from './tag_case_receipt.mjs';
const data=JSON.parse(readFileSync(new URL('./tag-case-observed.json',import.meta.url)));
test('native captured casing and grouped distinct input collisions',()=>{
  assert.deepEqual(receipt(data.approved,data.delivered),data.report);
  assert.deepEqual(receipt(data.approved,data.approved),data.unchanged);
  assert.equal(data.approved.length,24);
  assert.equal(data.report.changed.length,11);
  assert.equal(data.report.collisions.length,9);
  for(const c of data.report.collisions){
    assert.deepEqual(c.approved,[...new Set(data.approved.filter((_,i)=>data.delivered[i]===c.delivered))]);
  }
});
test('exact duplicates are not distinct-label collisions; reorder and length changes fail',()=>{
  assert.deepEqual(receipt(['API','API'],['API','API']),{ok:true,changed:[],collisions:[]});
  assert.equal(receipt(['AI','ML'],['ML','AI']).ok,false);
  assert.deepEqual(receipt(['AI'],[]),{ok:false,reason:'count-mismatch',approved:1,delivered:0});
  assert.equal(receipt(['é'],['e\u0301']).ok,false);
  assert.throws(()=>receipt(['\ud800'],['x']));
});
test('literal file command returns 0, 1, 2 without mutating input',()=>{
 const d=mkdtempSync(join(tmpdir(),'tagcase-'));
 try {
  const p=join(d,'in.json');
  for(const [a,b,status] of [[['AI'],['AI'],0],[['REST API'],['Rest Api'],1],[[''],['x'],2]]){
    const src=JSON.stringify({approved:a,delivered:b});writeFileSync(p,src);
    const r=spawnSync(process.execPath,[fileURLToPath(new URL('./tag_case_receipt.mjs',import.meta.url)),p],{encoding:'utf8'});
    assert.equal(r.status,status,r.stderr);assert.equal(readFileSync(p,'utf8'),src);
  }
 } finally {rmSync(d,{recursive:true,force:true});}
});

test('500 seeded rosters agree with independent pairwise identity checks',()=>{
  let seed=7291;
  const next=n=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)%n);
  const labels=['REST API','Rest Api','A','a','机器学习','é','e\u0301','𠀀','🌙','SQL','SQL '];
  for(let round=0;round<500;round++){
    const a=Array.from({length:next(20)},()=>labels[next(labels.length)]);
    const b=a.map(s=>next(3)===0?labels[next(labels.length)]:s);
    const r=receipt(a,b);
    const changed=a.flatMap((s,i)=>s===b[i]?[]:[{index:i,approved:s,delivered:b[i]}]);
    const collisions=[];
    for(let i=0;i<b.length;i++){
      if(b.indexOf(b[i])!==i)continue;
      const group=a.filter((s,j)=>b[j]===b[i]&&a.findIndex((t,k)=>t===s&&b[k]===b[i])===j);
      if(group.length>1)collisions.push({delivered:b[i],approved:group});
    }
    assert.deepEqual(r,{ok:changed.length===0,changed,collisions});
  }
});
