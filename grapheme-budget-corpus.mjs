// Independent expected cluster sequence from a pinned official Unicode corpus.
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {auditCarry} from './grapheme-budget-audit.mjs';
const raw=readFileSync(process.argv[2]);
assert.equal(createHash('sha256').update(raw).digest('hex'),
 'e2d134d2c52919bace503ebb6a551c1855fe1a1faec18478c78fff254a1793ec');
const segmenter=new Intl.Segmenter('en',{granularity:'grapheme'});
let rows=0,partitions=0,maxWork=0,maxPending=0;
for(const line of raw.toString('utf8').split(/\r?\n/)){
 const body=line.split('#',1)[0].trim();
 if(!body)continue;
 const tokens=body.split(/\s+/),cps=[],expected=[];
 let cluster='';
 for(let i=1;i<tokens.length;i+=2){
   const ch=String.fromCodePoint(Number.parseInt(tokens[i],16));
   cps.push(ch);cluster+=ch;
   if(tokens[i+1]==='÷'){expected.push(cluster);cluster='';}
 }
 assert.equal(cluster,'');
 const whole=cps.join('');
 assert.deepEqual([...segmenter.segment(whole)].map(s=>s.segment),expected);
 rows++;
 function run(cuts){
   const points=[0,...cuts,cps.length];
   const chunks=points.slice(1).map((right,i)=>cps.slice(points[i],right).join(''));
   const record=auditCarry(chunks);
   assert.equal(record.status,'complete');
   assert.equal(record.matched,true);
   maxWork=Math.max(maxWork,record.submittedSegmentUnits);
   maxPending=Math.max(maxPending,record.maxPendingUnitsObserved);
   partitions++;
 }
 run([]);
 for(let i=1;i<cps.length;i++){
   run([i]);
   for(let j=i+1;j<cps.length;j++)run([i,j]);
 }
}
console.log(JSON.stringify({node:process.version,icu:process.versions.icu,rows,partitions,maxWork,maxPending}));
