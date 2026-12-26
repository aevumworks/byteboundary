import { Base64DecodeStream } from "./stream-base64.mjs";
import { pathToFileURL } from "node:url";
export function* partitions(s){
  if(!s.length){ yield []; return; }
  for(let mask=0; mask<2**(s.length-1); mask++){
    const chunks=[]; let start=0;
    for(let i=1;i<s.length;i++) if(mask & (1<<(i-1))){
      chunks.push(s.slice(start,i)); start=i;
    }
    chunks.push(s.slice(start)); yield chunks;
  }
}
export function replay(){
  let layouts=0,naiveFailures=0,onlineFailures=0,maxCarry=0;
  for(let n=0;n<=9;n++){
    const bytes=Buffer.from(Array.from({length:n},(_,i)=>(i*113+n*17)%256));
    const text=bytes.toString("base64");
    for(const chunks of partitions(text)){
      layouts++;
      const naive=Buffer.concat(chunks.map(s=>Buffer.from(s,"base64")));
      if(!naive.equals(bytes)) naiveFailures++;
      const decoder=new Base64DecodeStream();
      const result=Buffer.concat([...chunks.map(s=>decoder.write(s)),decoder.finish()]);
      if(!result.equals(bytes)) onlineFailures++;
      maxCarry=Math.max(maxCarry,decoder.pendingHighWater);
    }
  }
  return {node:process.version,layouts,naiveFailures,onlineFailures,maxCarry};
}
if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href)
  console.log(JSON.stringify(replay(),null,2));
