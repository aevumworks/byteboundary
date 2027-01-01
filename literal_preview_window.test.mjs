import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {literalWindow,inspectWindow} from "./literal_preview_window.mjs";
test("long paragraph, source exact, not a normalized copy",()=>{
 for(const ending of ["\n","\r\n","\n\r\n"]){
  const text="## Notes"+ending+ending+"background ".repeat(220)+ending+ending+"海棠🌌cobalt"+ending+"suffix";
  const w=literalWindow(text,"海棠🌌cobalt",37);
  assert(inspectWindow(text,"海棠🌌cobalt",37,w).matched);
  assert.equal(w.preview,"…"+text.slice(w.start,w.end)+(w.end<text.length?"…":""));
  assert(!inspectWindow(text,"海棠🌌cobalt",37,{...w,preview:w.preview+"x"}).matched);
 }
});
test("literal absence, minimum budget and malformed Unicode fail closed",()=>{
 assert.equal(literalWindow("abc","d",10).status,"unavailable");
 assert.equal(literalWindow("background ABC tail","ABC",4).status,"unavailable");
 assert.throws(()=>literalWindow("\ud800","x",10));
 assert(!inspectWindow("a😀b","😀",10,{status:"pass",start:2,end:3,preview:"…\ude00…"}).matched);
});
test("512 deterministic scalar-boundary controls preserve an exact literal",()=>{
 let seed=12345;const next=()=>((seed=Math.imul(seed,1664525)+1013904223|0)>>>0);
 const alphabet=["a","海","😀","\r\n","e\u0301","𐐷"," "];
 for(let i=0;i<512;i++){
  const prefix=Array.from({length:40},()=>alphabet[next()%alphabet.length]).join("");
  const suffix=Array.from({length:40},()=>alphabet[next()%alphabet.length]).join("");
  const text=prefix+"TARGET🌌"+suffix,budget=10+next()%26;
  const w=literalWindow(text,"TARGET🌌",budget);
  assert(inspectWindow(text,"TARGET🌌",budget,w).matched);
  assert(w.preview.isWellFormed());
 }
});
test("pinned source replay summary",()=>{
 const rows=JSON.parse(readFileSync(new URL("./linger-preview-observed.json",import.meta.url)));
 assert.equal(rows.length,54);
 assert.equal(rows.filter(x=>x.tokens>0).length,36);
 assert.equal(rows.filter(x=>x.tokens>0&&!x.originalContainsLiteral).length,24);
 assert(rows.every(x=>x.alternativeContainsLiteral&&x.alternativeLength<=x.limit));
});
