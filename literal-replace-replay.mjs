import { pathToFileURL } from "node:url";
import { LiteralReplaceStream } from "./stream-literal-replace.mjs";

function* strings(alphabet, depth, prefix = "") {
  yield prefix;
  if (depth) for (const ch of alphabet) yield* strings(alphabet, depth - 1, prefix + ch);
}

function* splits(text) {
  const masks = 1 << Math.max(0, text.length - 1);
  for (let mask = 0; mask < masks; mask++) {
    const parts = [];
    let start = 0;
    for (let i = 1; i < text.length; i++) {
      if (mask & (1 << (i - 1))) { parts.push(text.slice(start, i)); start = i; }
    }
    parts.push(text.slice(start));
    yield parts;
  }
}

export function replay() {
  const alphabet = ["a", "b", "🦤", "\ud83e", "\udda4"];
  const scenarios = [["aa", "x"], ["aba", ""], ["ab", "$&"], ["🦤", "🦤x"],
                     ["\ud83e", "H"], ["b", "bb"]];
  let words = 0, layouts = 0, naiveFailures = 0, onlineFailures = 0, maxCarry = 0;
  for (const source of strings(alphabet, 4)) {
    words++;
    for (const [search, replacement] of scenarios) {
      const expected = source.replaceAll(search, () => replacement);
      for (const chunks of splits(source)) {
        layouts++;
        const naive = chunks.map(x => x.replaceAll(search, () => replacement)).join("");
        const stream = new LiteralReplaceStream(search, replacement);
        const actual = chunks.map(x => stream.write(x)).join("") + stream.finish();
        naiveFailures += Number(naive !== expected);
        onlineFailures += Number(actual !== expected);
        maxCarry = Math.max(maxCarry, stream.pendingHighWater);
        if (stream.pendingHighWater > search.length - 1) throw new Error("carry exceeds bound");
      }
    }
  }
  return {node:process.version,words,layouts,naiveFailures,onlineFailures,maxCarry};
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) console.log(JSON.stringify(replay()));
