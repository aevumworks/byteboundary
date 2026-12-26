import { test } from "node:test";
import assert from "node:assert/strict";
import { LiteralReplaceStream } from "./stream-literal-replace.mjs";
import { replay } from "./literal-replace-replay.mjs";

test("actual whole-string native replacement matches all finite code-unit partitions", () => {
  const report = replay();
  assert.equal(report.words, 781);
  assert.equal(report.layouts, 67866);
  assert.ok(report.naiveFailures > 0);
  assert.equal(report.onlineFailures, 0);
  assert.equal(report.maxCarry, 2);
});
test("cross-chunk overlap, surrogate pair and literal dollar replacement", () => {
  for (const [search, replacement, chunks] of [
    ["aba", "$&", ["a", "b", "", "aba", "ba"]],
    ["🦤", "bird", ["\ud83e", "\udda4", "🦤", "\ud83e"]],
    ["aa", "aa", ["a", "aaa", "a"]],
    ["END", "", ["E", "N", "D", "EN"]],
    ["a", "", ["", "a", "b", "a"]]
  ]) {
    const stream = new LiteralReplaceStream(search, replacement);
    assert.equal(chunks.map(x => stream.write(x)).join("") + stream.finish(),
                 chunks.join("").replaceAll(search, () => replacement));
    assert.throws(() => stream.finish());
  }
});
test("bounded carry and refusal on expansion budget", () => {
  const search = "a".repeat(4095) + "z";
  const s = new LiteralReplaceStream(search, "!");
  let result = "";
  for (let n = 0; n < 20; n++) result += s.write("a".repeat(1000));
  result += s.write("z") + s.finish();
  assert.equal(result, ("a".repeat(20000) + "z").replaceAll(search, () => "!"));
  assert.equal(s.pendingHighWater, 4095);
  const b = new LiteralReplaceStream("a", "x".repeat(4096));
  assert.throws(() => b.write("a".repeat(3000)), RangeError);
  assert.throws(() => b.finish());
  assert.throws(() => new LiteralReplaceStream("", "x"));
});
