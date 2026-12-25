// Bounded, local segmentation audit. No characters are emitted in the report.
import { readFileSync, statSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const MAX_BYTES = 1024;
const LIMITS = {1:256,2:128,3:64};

export function auditGraphemes(bytes, maxParts=2) {
  if (!Buffer.isBuffer(bytes) || bytes.length>MAX_BYTES) throw new Error('expected at most 1024 bytes');
  if (!Number.isInteger(maxParts) || !Object.hasOwn(LIMITS,maxParts)) throw new Error('max-parts must be 1, 2 or 3');
  const text = new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(bytes);
  const cps = [...text];
  if (cps.length>LIMITS[maxParts]) throw new Error('code-point budget exceeded for selected partition count');
  const segmenter = new Intl.Segmenter('en',{granularity:'grapheme'});
  const seg = input => [...segmenter.segment(input)].map(x=>x.segment);
  const whole = seg(text);
  const equal = (a,b) => a.length===b.length && a.every((v,i)=>v===b[i]);
  let partitions=0,independentMismatches=0,firstMismatch=null;
  function check(cuts) {
    const bounds=[0,...cuts,cps.length];
    const chunks=bounds.slice(1).map((right,i)=>cps.slice(bounds[i],right).join(''));
    partitions++;
    if (!equal(chunks.flatMap(seg),whole)) {
      independentMismatches++;
      if (firstMismatch===null) firstMismatch=cuts;
    }
  }
  check([]);
  if (maxParts>=2) for (let i=1;i<cps.length;i++) check([i]);
  if (maxParts>=3) for (let i=1;i<cps.length;i++)
    for (let j=i+1;j<cps.length;j++) check([i,j]);
  return {node:process.version,icu:process.versions.icu,unicode:process.versions.unicode,
    locale:segmenter.resolvedOptions().locale,byteLength:bytes.length,codePoints:cps.length,
    wholeGraphemes:whole.length,maxParts,partitions,independentMismatches,firstMismatch};
}

if (process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) {
  try {
    if (process.argv.length<3 || process.argv.length>4 ||
        (process.argv[3]!==undefined && !/^[123]$/.test(process.argv[3]))) {
      throw new Error('usage: node grapheme-audit.mjs UTF8_FILE [1|2|3]');
    }
    const file=process.argv[2], stat=statSync(file);
    if (!stat.isFile() || stat.size>MAX_BYTES) throw new Error('expected a small regular file');
    const report=auditGraphemes(readFileSync(file),Number(process.argv[3]??2));
    console.log(JSON.stringify(report,null,2));
    process.exitCode=report.independentMismatches>0?1:0;
  } catch {
    console.error('Could not audit: check UTF-8, file size, code-point/partition budget and arguments.');
    process.exitCode=2;
  }
}
