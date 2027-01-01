# Find an exact Han character inside an OCR box

[Immich #34673](https://github.com/immich-app/immich/issues/34673)
reports a recognized phrase returned for a multi-character query
but missed when shortened to one Han character. This standalone
experiment does not run Immich, OCR or its PostgreSQL ranking logic.
It examines an explicit alternative local **literal substring**
contract over independently supplied OCR text boxes.

Actual SQLite 3.55.0 with FTS5 `unicode61` and case-sensitive
`trigram` tokenizers was compared to an indexed literal path over
20 invented boxes, including repeated labels, same asset with
separate boxes, supplementary-plane Han characters, punctuation,
emoji-like/non-BMP symbols, and composed/decomposed text.

| Query | Exact literal boxes | unicode61 MATCH | trigram MATCH |
| --- | ---: | ---: | ---: |
| 卡 | 14 | 7 | 0 |
| 卡详 | 4 | 1 | 0 |
| 卡详情 | 3 | 1 | 3 |
| 详情 | 9 | 4 | 0 |

All 15 query results agreed with independent Python literal
substring and position checks; FTS results differ because those
tokenizers implement other search semantics. This does not describe
Immich's exact production results or the quality of OCR recognition.

## Try it without any dependency or account

```sh
python -S -B ocr_box_search.py ocr-box-demo.json --query 卡 --query 卡详情
python -S -B -m unittest test_ocr_box_search
```

The input JSON contains `{"boxes":[{"asset":"a","box":"1","text":"卡详情"}]}`.
The result returns the asset and box ID plus the zero-based first
Unicode codepoint offset of the literal hit. It never joins text
from separate boxes, even if both belong to the same asset.
Case, normalization, traditional/simplified character variations,
fuzzy matching and ranking are deliberately not altered. Input files
remain unchanged, and no upload, OCR API or network is invoked.

The implementation builds an in-memory SQLite posting table of
distinct codepoints per box. The rarest query character supplies
candidate boxes, and SQLite `instr` checks exact contiguous text
within each candidate. Repeated query characters or different
ordering do not create false hits. The bounded input has at most
10,000 boxes and 200,000 total characters; repeated calls to the
`BoxSearch` object reuse its index. 128 seeded mixed-script queries
over 1,000 invented boxes also matched the independent oracle.

On one local 10,000-box experiment with 73,771 postings, the index
built in 162 ms. Seven alternating query repetitions matched
every returned row and position. The 100-hit rare query took
0.099 ms median via postings versus 0.692 ms by a simple table scan;
the 10,000-hit common query was slower with postings (13.715 vs
10.072 ms). The benefit is for selective repeated queries. These
local measurements exclude index build from query timing and do
not justify a universal speed claim or a production search replacement.

[Actual FTS comparisons](ocr-box-native-observed.json) ·
[Local benchmark](ocr-box-benchmark-observed.json).
Replay those optional native studies:
```sh
python -S -B ocr_box_search_native.py
python -S -B ocr_box_search_benchmark.py
```
The first replay requires SQLite with FTS5/trigram; the actual
literal tool uses only standard SQLite tables and `instr`.

## Adaptive execution for repeated large-archive queries

The CLI now uses `AdaptiveBoxSearch`. It stores one immutable
frequency row per distinct codepoint, so rarest-character selection
no longer recounts long posting lists on every query. If the rarest
character occurs in at least half of the boxes, it scans the box
table instead of joining the dense postings. Both branches still
use SQLite `instr` and return the same original row order and
Unicode codepoint offset. The frequency table is built once; the
underlying SQLite connection is put in query-only mode afterward.
The original `BoxSearch` remains the baseline.

In one actual 10,000-box, 15-repetition experiment per query over
13 query shapes, both implementations returned exactly the same
records as an independent Python scan (390 measured searches).
Median query times in milliseconds:

| Query | Hits | Baseline | Adaptive |
| --- | ---: | ---: | ---: |
| 甲 | 1 | 0.0052 | 0.0054 |
| 丙 | 100 | 0.0721 | 0.0693 |
| 辛 | 7500 | 9.237 | 7.270 |
| 壬 | 10000 | 11.726 | 10.564 |
| 甲壬 (rare + common, noncontiguous) | 0 | 0.250 | 0.0064 |

The last case improves because the common character's count no
longer scans its entire posting. Several moderate-density cases
were slightly slower; the half-roster threshold is an empirical
heuristic, not a universal optimization guarantee. Build timings
were 182 and 176 ms respectively in this one run, not evidence
that the adaptive index builds faster. It has an extra bounded
frequency table. The test also exercises both actual SQL paths,
absent characters, noncontiguous queries, and 256 seeded
mixed-script searches over 800 boxes. Direct writes through the
adaptive test connection are rejected. These are synthetic OCR
text inputs; no OCR service, private archive or Immich instance
was accessed.

```sh
python -S -B -m unittest test_ocr_box_adaptive test_ocr_box_search
python -S -B ocr_box_adaptive_benchmark.py
```

[Measured timing sample](ocr-box-adaptive-observed.json).

## Native PostgreSQL predicate cross-check

A separate isolated PGlite 0.6.4 (PostgreSQL 19, WASM) replay
uses the exact tokenizer extracted from Immich v4.0.1
(blob `ac8a159a935aef40ee62e8830c6286d7af36d8b2`) and the real
`pg_trgm` strict-word-similarity operator at its observed 0.5
default threshold. It uses synthetic unaccented text only, omitting
Immich's unaccent wrapper; it does not run the production query
builder, server, permission filters, image OCR, or measure latency.

Across 23 invented phrases and seven queries, there are 161
comparisons. The four single BMP Han queries yield 92 comparisons:
17 literal positive matches, 13 missed by the native predicate,
and zero mismatch for the separate exact-containment control.
The other 69 comparisons retain their original predicate results.
This is evidence for a narrow literal-search mode on a supplied
authorized roster, not a recommendation to change authorization or
general search ranking. Supplementary-plane Han is outside this
particular Immich tokenizer range.

[Actual PostgreSQL observations](ocr-box-postgres-observed.json).
The optional replay uses Node 24 and the exact package version:
```sh
npm install --no-save --no-package-lock @electric-sql/pglite@0.6.4
curl -fsSL https://raw.githubusercontent.com/immich-app/immich/v4.0.1/server/src/utils/database.ts -o /tmp/immich-db.ts
node ocr_box_search_postgres.mjs /tmp/immich-db.ts
```
The source blob is checked before extracting the reviewed tokenizer.
