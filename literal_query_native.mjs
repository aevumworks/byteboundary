import qs from "node:querystring";
import crypto from "node:crypto";
import {parseLiteral,entries} from "./literal_query_pairs.mjs";

// Independent brute-force character comparison for the first separator.
function oracle(text,eq){
 const map=new Map();
 for(const field of text.split("&")){
  if(field==="")continue;
  let pos=-1;
  for(let i=0;i<=field.length-eq.length;i++){
   let match=true;
   for(let j=0;j<eq.length;j++)if(field[i+j]!==eq[j]){match=false;break;}
   if(match){pos=i;break;}
  }
  const dec=s=>decodeURIComponent(s.replace(/\+/g," "));
  const k=dec(pos<0?field:field.substring(0,pos)),v=dec(pos<0?"":field.substring(pos+eq.length));
  if(!map.has(k))map.set(k,[]);
  map.get(k).push(v);
 }
 return [...map].sort(([a],[b])=>a<b?-1:a>b?1:0).map(([k,v])=>[k,v.length===1?v[0]:v]);
}
const records=[];
for(const eq of ["->","aba","aab","::","=:","007","abab"]){
 const values=["word","%E4%B8%AD%E6%96%87","one+two",""];
 for(let overlap=0;overlap<eq.length;overlap++){
  for(const value of values){
   const k="key"+eq.slice(0,overlap);
   const text=k+eq+value+"&"+k+eq+"second&"+eq+"blank-key&alone";
   const expected=oracle(text,eq);
   const native=entries(qs.parse(text,"&",eq));
   const fixed=entries(parseLiteral(text,eq));
   const matches=JSON.stringify(native)===JSON.stringify(expected);
   if(JSON.stringify(fixed)!==JSON.stringify(expected))throw Error("explicit literal mismatch");
   records.push({eq,overlap,text,matches,expected,native});
  }
 }
}
const wrong=records.filter(r=>!r.matches);
console.log(JSON.stringify({node:process.version,cases:records.length,native_mismatches:wrong.length,explicit_mismatches:0,records_sha256:crypto.createHash("sha256").update(JSON.stringify(records)).digest("hex"),example:wrong[0]||null},null,2));
