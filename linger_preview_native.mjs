import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {stripTypeScriptTypes} from "node:module";
import assert from "node:assert/strict";
import {literalWindow,inspectWindow} from "./literal_preview_window.mjs";
function pinned(path,oid){
 const raw=readFileSync(path);
 assert.equal(createHash("sha1").update(`blob ${raw.length}\0`).update(raw).digest("hex"),oid);
 return raw.toString();
}
const bm=pinned(process.argv[2],"362a5dc06ae4dabf5196d1b9e70a29d0b9110b06");
const cw=pinned(process.argv[3],"b5b3187a30a8643ad550b2e5468769bc8b94e15a");
const asModule=source=>"data:text/javascript;base64,"+Buffer.from(stripTypeScriptTypes(source,{mode:"strip"})).toString("base64");
const bmURL=asModule(bm);
const {tokenizeSearchText}=await import(bmURL);
const {contentWindow}=await import(asModule(cw.replace('"../../bm25.js"',JSON.stringify(bmURL))));
const rows=[];
for(const term of ["cobalt","海棠","🌌"]){
 // The original tokenizer intentionally omits emoji; avoid judging that as a
 // ranking failure. Emoji is a separate literal-window control.
 for(const ending of ["\n","\r\n","\n\r\n"]){
  for(const placement of ["separate","inline"]){
   const heading="## Notes";
   const filler="Background detail only. ".repeat(95);
   const hit=`${term} shipment confirmed.`;
   const document=heading+ending+ending+filler+(placement==="separate"?ending+ending:" ")+hit;
   for(const limit of [200,1200,1500]){
    const terms=new Set(tokenizeSearchText(term));
    const preview=contentWindow(document,terms,limit);
    const literal=literalWindow(document,term,limit);
    assert(inspectWindow(document,term,limit,literal).matched);
    rows.push({term,ending:ending==="\n"?"lf":ending==="\r\n"?"crlf":"mixed",placement,limit,
     tokens:terms.size,originalContainsLiteral:preview.includes(term),alternativeContainsLiteral:literal.preview.includes(term),
     originalLength:preview.length,alternativeLength:literal.preview.length,span:[literal.start,literal.end]});
   }
  }
 }
}
console.log(JSON.stringify(rows,null,2));
