// Bounded local audit of a declared sequence of well-formed string chunks.
// Not a general streaming segmenter; no partial output is accepted.
const defaults = Object.freeze({maxChunks:4096,maxChunkUnits:1024,
  maxSourceUnits:65536,maxPendingUnits:256,maxWorkUnits:200000});
const caps = Object.freeze({...defaults,maxPendingUnits:4096,maxWorkUnits:1000000});

export function auditCarry(chunks, options={}) {
  if(typeof options!=='object'||options===null||Array.isArray(options)||
      Object.keys(options).some(k=>!Object.hasOwn(defaults,k))) throw new Error('invalid budget');
  const limits={...defaults,...options};
  for(const [k,v] of Object.entries(limits))
    if(!Number.isSafeInteger(v)||v<1||v>caps[k]) throw new Error('invalid budget');
  let work=0,maxPending=0,sourceUnits=0;
  const report=(status,matched=null)=>({status,matched,sourceUnits,
    submittedSegmentUnits:work,maxPendingUnitsObserved:maxPending});
  if(!Array.isArray(chunks)) throw new Error('expected a declared chunk list');
  if(chunks.length>limits.maxChunks) return report('chunk_count_limit');
  // Check chunk and total budget before concatenating or segmenting.
  for(const chunk of chunks){
    if(typeof chunk!=='string') throw new Error('expected string chunks');
    if(chunk.length>limits.maxChunkUnits) return report('chunk_size_limit');
    if(!chunk.isWellFormed()) throw new Error('invalid UTF-16 input');
    if(sourceUnits+chunk.length>limits.maxSourceUnits) return report('source_size_limit');
    sourceUnits+=chunk.length;
  }
  const segmenter=new Intl.Segmenter('en',{granularity:'grapheme'});
  const segment=text=>[...segmenter.segment(text)].map(x=>x.segment);
  let pending='',emitted=[];
  for(const chunk of chunks){
    const length=pending.length+chunk.length;
    if(work+length>limits.maxWorkUnits) return report('work_limit');
    work+=length;
    const parts=segment(pending+chunk);
    pending=parts.pop()??'';
    maxPending=Math.max(maxPending,pending.length);
    if(pending.length>limits.maxPendingUnits) return report('pending_limit');
    emitted.push(...parts);
  }
  if(pending) emitted.push(pending);
  // The full-text reference consumes work budget too.
  if(work+sourceUnits>limits.maxWorkUnits) return report('work_limit');
  work+=sourceUnits;
  const expected=segment(chunks.join(''));
  const matched=emitted.length===expected.length&&emitted.every((s,i)=>s===expected[i]);
  return report('complete',matched);
}
