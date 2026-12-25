// Pinned Unicode 17 normalization test: compare whole vs per-chunk normalization.
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';

const SHA='5019ffd530751a741900c849c0e010332f142a3612234639bd200b82138a87db';
if (process.argv.length!==3) throw new Error('usage: node normalization-cut-replay.mjs NormalizationTest-17.txt');
const raw=readFileSync(process.argv[2]);
if(createHash('sha256').update(raw).digest('hex')!==SHA) throw new Error('expected pinned Unicode 17.0.0 file');
const forms=['NFC','NFD','NFKC','NFKD'];
const totals=Object.fromEntries(forms.map(form=>[form,{whole:0,wholeMismatches:0,cuts:0,
  independentMismatches:0,renormalizedMismatches:0,sourceCuts:0,sourceIndependentMismatches:0}]));
let rows=0,maxCodePoints=0;
function parse(field) {
  return field.trim().split(/\s+/).map(code=>{
    if(!/^[0-9A-F]{4,6}$/.test(code)) throw new Error('bad fixture code point');
    return String.fromCodePoint(parseInt(code,16));
  }).join('');
}
for(const line of raw.toString('utf8').split(/\r?\n/)) {
  const body=line.split('#',1)[0].trim();
  if(!body||body.startsWith('@')) continue;
  const fields=body.split(';');
  if(fields.length!==6 || fields[5].trim()) throw new Error('expected five columns');
  const cols=fields.slice(0,5).map(parse);
  rows++;
  for(let column=0;column<5;column++) {
    const source=cols[column],cps=[...source];
    maxCodePoints=Math.max(maxCodePoints,cps.length);
    // Official invariant for each input column; c4/c5 are compatibility forms.
    const expected=[cols[column<=2?1:3],cols[column<=2?2:4],cols[3],cols[4]];
    forms.forEach((form,i)=>{
      const t=totals[form];
      t.whole++;
      if(source.normalize(form)!==expected[i]) t.wholeMismatches++;
      for(let cut=1;cut<cps.length;cut++){
        const left=cps.slice(0,cut).join(''),right=cps.slice(cut).join('');
        const split=left.normalize(form)+right.normalize(form);
        const bad=split!==expected[i];
        t.cuts++;
        t.independentMismatches+=Number(bad);
        t.renormalizedMismatches+=Number(split.normalize(form)!==expected[i]);
        if(column===0){t.sourceCuts++;t.sourceIndependentMismatches+=Number(bad);}
      }
    });
  }
}
console.log(JSON.stringify({node:process.version,icu:process.versions.icu,unicode:process.versions.unicode,
  rows,inputColumns:5,maxCodePoints,totals},null,2));
