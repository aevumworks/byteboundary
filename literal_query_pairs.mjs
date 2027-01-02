/** Explicit first literal multi-character delimiter with strict UTF-8 decoding. */
import fs from 'node:fs';
import crypto from 'node:crypto';
import {pathToFileURL} from 'node:url';

const LIMIT=65536;
export function parseLiteral(input,eq){
  if(typeof input!=="string" || !input.isWellFormed() || Buffer.byteLength(input,"utf8")>LIMIT || typeof eq!=="string" || !/^[A-Za-z0-9:><=_-]{2,8}$/.test(eq)){
    throw Error("bounded string and explicit literal delimiter required");
  }
  const fields=input.split("&");
  if(fields.length>1000)throw Error("field budget");
  const out=Object.create(null);
  const decode=s=>decodeURIComponent(s.replaceAll("+"," "));
  for(const field of fields){
    if(!field)continue;
    const i=field.indexOf(eq);
    const key=decode(i<0?field:field.slice(0,i));
    const value=decode(i<0?"":field.slice(i+eq.length));
    if(!Object.hasOwn(out,key))out[key]=value;
    else if(Array.isArray(out[key]))out[key].push(value);
    else out[key]=[out[key],value];
  }
  return out;
}
export function entries(obj){
  return Object.entries(obj).sort(([a],[b])=>a<b?-1:a>b?1:0);
}
function main(args){
  if(args.length!==2)throw Error("usage: node literal_query_pairs.mjs approved.json SHA256");
  const fd=fs.openSync(args[0],"r");let raw;
  try{const data=Buffer.alloc(LIMIT+1);let n=0;while(n<data.length){const got=fs.readSync(fd,data,n,data.length-n,null);if(!got)break;n+=got;}raw=data.subarray(0,n);}finally{fs.closeSync(fd);}
  if(raw.length>LIMIT||crypto.createHash("sha256").update(raw).digest("hex")!==args[1])throw Error("plan size or digest");
  const plan=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(raw));
  if(!Array.isArray(plan)||plan.length<1||plan.length>128)throw Error("plan is an explicit request array");
  const output=plan.map(row=>{
    if(!Array.isArray(row)||row.length!==2)throw Error("request pair shape");
    return entries(parseLiteral(row[0],row[1]));
  });
  console.log(JSON.stringify(output));
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url){
  try{main(process.argv.slice(2));}catch(err){console.error(err.message);process.exitCode=2;}
}
