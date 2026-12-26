import { LowercaseStream } from "./stream-lowercase.mjs";
import { pathToFileURL } from "node:url";
import { createHash } from "node:crypto";

const ALPHABET = ["A", "Σ", "σ", "ς", "\u0345", "\u0301", "'", " ", "😀"];

function* words(length, prefix = []) {
  if (length === 0) { yield prefix; return; }
  for (const c of ALPHABET) yield* words(length - 1, [...prefix, c]);
}
function chunks(chars, mask) {
  const parts = [];
  let start = 0;
  for (let i = 1; i < chars.length; i++) {
    if (mask & (1 << (i-1))) { parts.push(chars.slice(start, i).join("")); start = i; }
  }
  parts.push(chars.slice(start).join(""));
  return parts;
}

// All code-point partitions of all words of length 1..maxLength over the alphabet.
export function replay(maxLength = 5) {
  if (!Number.isInteger(maxLength) || maxLength < 1 || maxLength > 5)
    throw new RangeError("bounded enumeration length 1..5");
  const referenceHash = createHash("sha256");
  let wordsCount = 0, layouts = 0, naiveFailures = 0, onlineFailures = 0;
  for (let n = 1; n <= maxLength; n++) for (const chars of words(n)) {
    wordsCount++;
    const reference = chars.join("").toLowerCase();
    referenceHash.update(JSON.stringify(reference) + "\n");
    for (let mask = 0; mask < (1 << (n-1)); mask++) {
      const parts = chunks(chars, mask);
      layouts++;
      if (parts.map(s => s.toLowerCase()).join("") !== reference) naiveFailures++;
      const stream = new LowercaseStream();
      const actual = parts.map(s => stream.write(s)).join("") + stream.finish();
      if (actual !== reference) onlineFailures++;
    }
  }
  return {node: process.version, unicode: process.versions.unicode,
          words: wordsCount, layouts, naiveFailures, onlineFailures,
          referenceSha256: referenceHash.digest("hex")};
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  console.log(JSON.stringify(replay(), null, 2));
}
