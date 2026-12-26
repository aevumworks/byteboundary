import { test } from "node:test";
import assert from "node:assert/strict";
import { LowercaseStream } from "./stream-lowercase.mjs";
import { replay } from "./lowercase-cut-replay.mjs";

test("native default lowercase agrees for all small scalar partitions", () => {
  const r = replay(5);
  assert.equal(r.onlineFailures, 0);
  assert.ok(r.naiveFailures > 0);
  assert.equal(r.words, 66429);
  assert.equal(r.layouts, 1000359);
  assert.equal(r.referenceSha256, "de79fed6fbeb503891c1586063775e5afb4c0448ebf66dc32531e185fedad776");
});
test("case-ignorable overlap and delayed EOF", () => {
  const paths = [["AΣ", "\u0345", "", "A"], ["\u0345Σ"], ["AΣ", "\u0301", " "],
                 ["AΣ", "\u0345"], ["A", "Σ", "'", "Σ"]];
  for (const chunks of paths) {
    const s = new LowercaseStream();
    assert.equal(chunks.map(x => s.write(x)).join("") + s.finish(),
                 chunks.join("").toLowerCase());
  }
});
test("long pending context and bounded failure", () => {
  const pending = "\u0301".repeat(20000);
  const s = new LowercaseStream({maxPending: 20000});
  assert.equal(s.write("AΣ"), "a");
  assert.equal(s.write(pending), "");
  assert.equal(s.pendingHighWater, 20000);
  assert.equal(s.write("A") + s.finish(), "σ" + pending + "a");
  const b = new LowercaseStream({maxPending: 1});
  b.write("AΣ");
  assert.throws(() => b.write("\u0301\u0301"), RangeError);
  assert.throws(() => b.finish());
  const malformed = new LowercaseStream();
  assert.throws(() => malformed.write("\ud83d"), TypeError);
});
