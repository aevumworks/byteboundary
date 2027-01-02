import {test} from "node:test";
import assert from "node:assert/strict";
import {parseLiteral,entries} from "./literal_query_pairs.mjs";
import {mkdtempSync,writeFileSync,rmSync,readFileSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {createHash} from "node:crypto";
import {spawnSync} from "node:child_process";
test("first literal occurrence and repeated decode",()=>{
 assert.deepEqual(entries(parseLiteral("a-->b&a-->c&->%E4%B8%AD+z&alone","->")),[["","中 z"],["a-",["b","c"]],["alone",""]]);
});
test("strict selected profile",()=>{
 for(const [text,eq] of [["a->%ZZ","->"],["a->%FF","->"],["a->\ud800","->"],["a=b","="],["a&&b","&&"]])assert.throws(()=>parseLiteral(text,eq));
});
test("pinned cli preserves source",()=>{
 const dir=mkdtempSync(join(tmpdir(),"query-receipt-"));
 try{
  const plan=join(dir,"plan.json"),raw=Buffer.from(JSON.stringify([["a-->b","->"]]));
  writeFileSync(plan,raw);const sha=createHash("sha256").update(raw).digest("hex");
  const run=spawnSync(process.execPath,["literal_query_pairs.mjs",plan,sha],{encoding:"utf8"});
  assert.equal(run.status,0);assert.deepEqual(JSON.parse(run.stdout),[[["a-","b"]]]);
  assert.equal(spawnSync(process.execPath,["literal_query_pairs.mjs",plan,"0".repeat(64)]).status,2);
  assert.deepEqual(readFileSync(plan),raw);
 }finally{rmSync(dir,{recursive:true,force:true});}
});
