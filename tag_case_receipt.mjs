// Exact, ordered tag handoff receipt. No tagging provider or database.
import { readFileSync, statSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

function roster(values) {
  if (!Array.isArray(values) || values.length > 10000) throw new Error('bounded tag roster required');
  for (const s of values) {
    if (typeof s !== 'string' || s.length === 0 || s.length > 256 ||
        s.includes('\0') || !s.isWellFormed()) throw new Error('invalid tag');
  }
  return values;
}
export function receipt(approved, delivered) {
  roster(approved); roster(delivered);
  if (approved.length !== delivered.length)
    return {ok:false, reason:'count-mismatch', approved:approved.length, delivered:delivered.length};
  const changed=[], groups=new Map();
  for (let i=0;i<approved.length;i++) {
    const before=approved[i], after=delivered[i];
    if (before!==after) changed.push({index:i,approved:before,delivered:after});
    if (!groups.has(after)) groups.set(after,new Set());
    groups.get(after).add(before);
  }
  const collisions=[...groups].filter(([,inputs])=>inputs.size>1)
    .map(([delivered,inputs])=>({delivered,approved:[...inputs]}));
  return {ok:changed.length===0,changed,collisions};
}
function main(args) {
  if(args.length!==1) throw new Error('provide one JSON handoff file');
  if(statSync(args[0]).size>1048576) throw new Error('input budget');
  const raw=readFileSync(args[0]);
  if(raw.length>1048576) throw new Error('input budget');
  const data=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw));
  if(!data || Object.keys(data).sort().join(',')!=='approved,delivered') throw new Error('explicit rosters required');
  const r=receipt(data.approved,data.delivered);
  console.log(JSON.stringify(r)); return r.ok?0:1;
}
if (process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) {
  try {process.exitCode=main(process.argv.slice(2));}
  catch {console.error('Tag receipt unavailable');process.exitCode=2;}
}
