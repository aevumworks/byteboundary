# Exact first literal delimiter in a custom-delimited query string

[Node.js #68812](https://github.com/nodejs/node/issues/68812)
describes a missed multi-character equality delimiter when its prefix
overlaps preceding text. For a deliberately chosen first-literal
delimiter, `a-->b` with `->` means key `a-`, value `b`, not
key `a-->b` and an empty value.

The opt-in dependency-free parser splits on the explicit raw `&`
field separator, finds the first exact multi-character equality
delimiter, then decodes percent-encoded UTF-8 and plus-as-space.
Repeated keys retain value order. Empty fields are skipped and missing
delimiters yield empty values. The returned object has a null
prototype. The CLI returns sorted key/value pairs for comparing output
without object-key order ambiguity.

```js
import {parseLiteral} from "./literal_query_pairs.mjs";
console.log(parseLiteral("a-->b&a-->c","->"));
```

This is a selected local data format, not a general URL parser or
a complete replacement for Node's querystring compatibility behavior.
Only `&` field separation, explicit 2–8 character ASCII equality
delimiters (letters, digits, : > < = _ -), valid Unicode text and
strict valid percent-encoded UTF-8 are admitted. Native tolerant
malformed-escape handling, arbitrary custom pair separators, custom
decoders and more than 1,000 fields or 64 KiB text are unsupported.
No network calls or URL fetching.

CLI plan: array of [query, delimiter] pairs, pinned before reading.

```json
[["a-->b","->"],["xaba1&xaba2","aba"]]
```

```sh
node literal_query_pairs.mjs approved.json APPROVED_PLAN_DIGEST
```

Exit 0 gives parsed arrays; 2 means unavailable. No source file
is changed. The caller still decides what decoded fields mean.

## Actual native comparison

Actual Node v20.19.0 and v24.24.0, each 76 invented queries across seven
multi-character delimiters with overlapping prefixes, Unicode percent
encoding, plus, repeated keys and empty fields. The independent
brute-force first-occurrence oracle disagreed with native querystring
on 36 queries in each runtime. Explicit literal parsing matched every
case. [20.19.0 capture](literal-query-20-observed.json) ·
[24.24.0 capture](literal-query-24-observed.json).

```sh
node --test test_literal_query_pairs.mjs
node literal_query_native.mjs
```
