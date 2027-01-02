# ByteBoundary

[Literal query pairs](LITERAL-QUERY-PAIRS.md): preserve the first multi-character delimiter against actual native overlap behavior.

[Exact literal filename receipt](LITERAL-FILENAME-RECEIPT.md): distinguish Unicode smart-case matches from independently approved exact UTF-8 names.

[Terminal heading display-width receipt](TERMINAL-HEADING-RECEIPT.md) checks CJK and ASCII failure headings in actual terminal columns and produces an exact-width plain separator.
[JUnit XML label preflight](JUNIT-LABEL-PREFLIGHT.md) checks suite/class prefixes before running tests and detects collisions in proposed visible substitutions.
[![Text boundary verification](https://github.com/aevumworks/byteboundary/actions/workflows/verify.yml/badge.svg)](https://github.com/aevumworks/byteboundary/actions/workflows/verify.yml)

**Same bytes. Same encoding. The text changes when you move a chunk boundary.**

ByteBoundary audits raw text inputs *before* line parsing or normalization.
It enumerates all zero-, one-, or two-cut partitions within a work budget
and compares three ways to decode them against the same whole-input decoder
and error policy.

| Implementation pattern | What the control isolates |
| --- | --- |
| Fresh decode on each chunk | Loss of decoder state or reapplying the initial BOM policy |
| One incremental decoder, with a final empty decode | Correct preservation of state plus EOF handling |
| One incremental decoder, but no EOF flush | Silent omission of the terminal replacement/error |

## Literal OCR box search

[Find single-character Chinese text locally](OCR-BOX-SEARCH.md), with exact original box IDs and Unicode offsets; no OCR service or account needed.

## Gettext translator-note acceptance

[Compare approved message-context and extracted translator notes](GETTEXT-NOTE-RECEIPT.md) using actual PO files; correct message counts do not prove translator context survived.

## Verify the research locally

Use Python 3.12 and Node.js 24; no third-party package install is required
for the main test suites or the file digest replay.

```sh
python -B -m unittest discover -v
node --test *.test.mjs
python -B decomposition_digest_replay.py
```

The [verification workflow](.github/workflows/verify.yml) exercises the
offline suites and million-byte digest replay on Linux and Windows. The two HTTPX/HTTPX-SSE fixtures require optional packages and are the explicitly allowed offline skips; the decomposition and digest tests must execute without skips.
A separate Linux job downloads the official pinned Unicode 15.0 source,
checks its SHA-256 and the native database version, then requires the
complete conformance replay to equal the archived zero-mismatch results.
Network/source unavailability prevents that evidence from being claimed.
[Hosted evidence](https://github.com/aevumworks/byteboundary/actions/runs/51998696115): Linux and Windows each executed 37/39 Python tests (two declared optional skips), all seven new required tests without skips, all 28 Node tests, and the million-byte replay. The separate Unicode 15 job completed 576,086 cuts with no mismatches.

## Try it in under a minute

Use Python 3 (tested on 3.12.16). The core check needs no packages,
jq or Node. On Windows, substitute `py -3` for `python3` if needed.

```sh
git clone https://github.com/aevumworks/byteboundary.git
cd byteboundary
python3 -B byteboundary.py --file examples/utf8.txt --encoding utf-8 --max-parts 3
```

The 9-byte [sample](examples/utf8.txt) contains `A鹈🦤B` with no newline.
Look at `outcomes`: decoding each piece independently changes the text
in **30 of 37** partitions. The first bad cut, `[2]`, splits 鹈. Keeping
one decoder across chunks and flushing at EOF (`stream`) gives **0 of 37**.

Replace the path with a short raw excerpt from your own input. If only
`independent` fails, check whether your code restarts decoding per chunk.
If only `stream_without_eof` fails, check the final flush. If `stream`
itself differs, compare with the uncut case and record the runtime and
codec before blaming the caller. These are controlled comparisons, not
evidence of how an unobserved application behaves.

## Source launcher byte preflight

[Read-only launch contract](LAUNCHER-TEXT-RECEIPT.md): distinguish UTF-8 BOM and CRLF first-line delivery from actual interpreter execution. Try the two supported env-shebang checks without executing the supplied source.

## Tokenizer input coverage

[Tokenizer coverage receipt](TOKEN-COVERAGE-RECEIPT.md): separately verify regex coverage and exact decoded bytes. Two actual tiktoken releases preserved all 96 native inputs, but the educational capture-group route silently changed 35 and raised errors on 15 per version. Uses a synthetic local vocabulary only.

## Sharing a report without excerpts

```sh
python3 -B byteboundary.py --file examples/utf8.txt --encoding utf-8 --max-parts 3 --summary
```

Share the JSON only after checking it. `--summary` keeps the encoding,
error policy, byte length, partition counts, first failing cut offsets and
decode statuses. It omits the decoded text, raw bytes, input hash, exact
mismatched characters, source path and detailed file/decode errors.
The example still reports **30 of 37** independent-decoding mismatches
and **0 of 37** with the flushed stream.

This is not anonymization: size, offsets and counts can still reveal
properties of the input. It does not sanitize the command line, argument
errors or terminal logs. Share a synthetic example when that metadata is
sensitive. Without `--summary`, the detailed report is unchanged and may
contain the full decoded input.

## If a file exceeds the work budget

| `--max-parts` | Partitions tested | Maximum input |
| --- | --- | ---: |
| 3 | Uncut, every single cut and every pair of cuts | 431 bytes |
| 2 (default) | Uncut and every single cut | 6,324 bytes |
| 1 | Uncut only; no test of chunk boundaries | 262,144 bytes |

The CLI exits with code 2, no JSON report, and a limit for the requested
mode. It never drops cut coverage automatically. For a 432-byte file,
choose `--max-parts 2` only if single cuts are enough, or use an excerpt
of up to 431 bytes to retain two-cut coverage. Above 6,324 bytes, take a
shorter raw excerpt to test any boundaries. If the source is well-formed,
choose excerpt endpoints at character boundaries to avoid introducing an
unintended decoding error. Cut offsets in the report are relative to the
excerpt.

## Exact controls

```sh
python3 -B -m unittest -q
python3 -B byteboundary.py --hex "41 e9 b9 88 f0 9f a6 a4 42" --max-parts 3
python3 -B byteboundary.py --hex "41 e4 b8" --errors strict --max-parts 3
```

- An original four-code-point UTF-8 string with one three-byte and one
  four-byte character has 37 partitions up to three chunks. Fresh decoders
  disagree in 30; one incremental decoder plus finalization disagrees in
  zero. For well-formed UTF-8 under the preserving codec and fixed policy,
  only code-point boundaries are safe. There are three interior boundaries
  of that kind: `C(3,0)+C(3,1)+C(3,2)=7` matching partitions, independently
  predicted by counting boundaries.
- For the incomplete tail `41 e4 b8`, strict whole decoding rejects.
  Every independent decode also rejects (four partitions; we do not
  equate error positions), while forgetting EOF on a stateful decoder
  incorrectly succeeds **four times**. Replacement mode instead needs to
  emit a final replacement character. The future-ASCII control detects
  whether the tail was terminal rather than already resolved by later bytes.
- The ASCII CRLF, literal U+FFFD, mid-stream BOM, UTF-16LE surrogate,
  and GB18030 fixtures separate different phenomena. Seeing U+FFFD by itself
  is not proof that transport corrupted text; an original can already
  contain that valid character.

## How to read the report

The first counterexample minimizes the **number of cuts**, then their
lexicographic offsets on the fixed input. This is not a claim of shortest
input bytes. Offsets count bytes from zero, text mismatch offsets count
Unicode code points, and the disjoint masks show where multiple fault
models are compatible with the same partition. A policy comparison
counts strict failure versus acceptance and exact decoded text; it does
not claim error position or partial output equality.

Input is synthetic or a local raw file you choose. The tool runs offline;
use `--summary` rather than sharing the default detailed report on private data.
Pick encoding and error policy explicitly; no encoding guessing, network transport,
MIME parsing, rewriting, line-ending normalization, escaping, or
streaming memory/timing measurement. It does not diagnose arbitrary
applications solely from a corrupt final string. The experiment concerns
sanctioned decoder behavior, not any security property.
[Python incremental decoder contract](https://docs.python.org/3/library/codecs.html#incrementaldecoder-objects)
and [WHATWG TextDecoder](https://encoding.spec.whatwg.org/#interface-textdecoder)
already specify the underlying mechanisms. The contribution is a
bounded, reproducible, comparable failure audit rather than a new codec.

## Production decoder replays

- **jq 1.7:** for a generated, well-formed UTF-8 input ending in
  `öZ`, the actual `jq -jRs '.'` command preserves bytes with 4093,
  4095, or 4096 ASCII bytes before it. At 4094 it replaces the single
  two-byte character with two U+FFFDs. No payload or private messages
  are needed. This is the known [jq #3389](https://github.com/jqlang/jq/issues/3389)
  raw-slurp boundary behavior, replayed on the installed version. It was
  [fixed upstream](https://github.com/jqlang/jq/pull/3421); this is not
  a claim about the latest release or every jq mode.
- **CPython 3.12.16:** on the truncated initial BOM prefixes `EF` and
  `EF BB`, the actual incremental `utf-8-sig` decoder returns empty
  **even with explicit finalization** under both tested policies, while
  the whole decoder rejects in strict mode or returns U+FFFD in
  replace mode. The ordinary UTF-8 decoder agrees with whole decoding
  when flushed, and a complete `EF BB BF` BOM is correctly skipped by
  the stateful signature-aware decoder. This is a runtime-specific
  whole/stream divergence, not proof someone forgot the flush. Report
  this separate condition before attributing any discordance to chunking.
  [Jim-Gregor already reported the same incremental-decoder behavior](https://github.com/python/cpython/issues/160309#issuecomment-7513442842).
  This replay checks that case, **not** the original issue's
  `codecs.StreamReader.read()` path.
- **Node TextDecoder:** separate WHATWG calibration enumerates every
  interior single cut (excludes the uncut reference), exercising both
  default BOM removal at stream start and fatal decoding. The counts
  are not expected to match Python's separate codec policies.

```sh
python3 -B calibration.py | diff -u observed-calibration.json -
python3 -B replay_backends.py --jq jq | diff -u observed-backends.json -
node whatwg-compare.mjs | diff -u observed-whatwg.json -
```

Report versions are part of the evidence. A new runtime yielding different
results is something to investigate, not something the replay hides.

An independent short-input replay (`python3 -B exhaustive_short.py`)
enumerates every byte string of length zero through two, with every possible
single cut and the uncut form, under each codec and policy. On CPython
3.12.16 it gives **6 differences in 525,316 comparisons**, all the two
truncated BOM prefixes above, counting their applicable partitions and both
policies. The count is not an estimate of errors in ordinary text.

## Node readable-stream contract, including EOF

A public report of UTF-8 text changing at stream chunk boundaries
([Gemini CLI #31029](https://github.com/google-gemini/gemini-cli/issues/31029))
motivated a separate experiment with Node's ordinary in-memory streams.
It does not run Gemini CLI or exercise a filesystem service. No private
files, sandbox changes, credentials, or model calls are involved.

```sh
node node-stream-replay.mjs | diff -u observed-node-stream.json -
```

Node v24.24.0, nine short synthetic fixtures, every zero-, one- and
two-cut partition (including uncut): 143 trials. The reference is whole
`Buffer.toString('utf8')`, preserving BOMs and replacing malformed bytes.
The [StringDecoder documentation](https://nodejs.org/docs/latest-v24.x/api/string_decoder.html)
and [Readable.setEncoding documentation](https://nodejs.org/docs/latest-v24.x/api/stream.html#readablesetencodingencoding)
describe the state-preserving operations used here.

| Method | Mismatches / 143 |
| --- | ---: |
| `Buffer.toString` independently on each chunk | 98 |
| `StringDecoder.write` with `end()` | 0 |
| `StringDecoder.write` without `end()` | 6 |
| Actual `PassThrough.setEncoding('utf8')`, collecting through end | 0 |
| WHATWG `TextDecoder`, `ignoreBOM:true`, with final decode | 0 |

Six no-EOF mismatches occur on truncated terminal sequences, including
an incomplete initial BOM; complete multilingual text is preserved by
both finalized stateful approaches. The `ignoreBOM:true` option is needed
here because the whole Buffer reference retains U+FEFF, unlike the earlier
WHATWG default-BOM calibration. These are finite synthetic observations,
not a measured application failure rate, strict-validation guarantee,
or a universal chunking proof. The real application report already has
an independently proposed fix; this experiment does not duplicate it.

## Count partitions exactly for large, well-formed UTF-8 files

The exhaustive audit is necessary for runtime-specific behavior, malformed
bytes, and codec-specific policies. For strictly valid plain UTF-8, the
fresh-decoder matching count has a simpler closed form. Run:

```sh
python3 utf8_cut_count.py --file examples/utf8.txt --max-parts 3
```

Let N be the number of bytes and C the number of Unicode code points.
A cut between code points preserves the characters under independent
decoding. A cut inside a character causes strict rejection, removes
that character with ignore, or emits replacement characters with
replace. Even splitting an encoded U+FFFD produces multiple replacements.
Therefore all matching cut sets use only the max(C−1,0) code-point
boundaries. All cuts use the max(N−1,0) interior byte gaps. For up to
three parts, sum the binomial coefficients for zero, one and two cuts;
the difference is the exact independent mismatch count.

The new command validates UTF-8 strictly with bounded-size incremental
reads, then calculates these counts. It neither enumerates partitions
nor empirically tests another decoder. It refuses invalid UTF-8,
including incomplete tails, rather than extrapolating. It treats a
literal BOM as text (plain UTF-8, not utf-8-sig). It does not predict
runtime bugs, missing-EOF behavior, or other codecs; use the exhaustive
audit for those investigations. Its report contains counts, not text,
hashes or paths. Counts alone are not anonymization.

A real input: the [Chinese SheetRelink README at commit 73fac60](https://github.com/aevumworks/sheetrelink/blob/73fac60b9fdb3a0c2c3b4ffa9a0de21ce84e6d70/README.zh-CN.md)
(3,254 bytes, 1,545 code points, SHA-256
`21a291335cb94d8d8649cb1d4c18a1c5d8a628a99405f90b1d9d7b834f61cf21`):

| Coverage | Partitions | Matching | Mismatching |
| --- | ---: | ---: | ---: |
| Up to one cut (formula and actual exhaustive replacement decoding agree) | 3,254 | 1,545 | 1,709 |
| Up to two cuts (formula only; exhaustive budget exceeded) | 5,292,632 | 1,192,741 | 4,099,891 |

A synthetic 900,000-byte input, repeating the example 100,000 times,
gives exactly 404,999,550,001 possible partitions through two cuts,
of which 324,999,750,000 mismatch under fresh decoding. The count
does not depend on iterating that many cases.

The regression independently compares the formula with actual decoding
on all 43 zero-, one- and two-code-point strings over six representative
characters, including U+FFFD and U+FEFF, for three cut limits and all
three policies: 387 comparisons. This checks the finite control set;
it is not a benchmark of arbitrary applications.

## Separate line-framing replay: delayed CRLF

Even after correct decoding, line framing can depend on delivery timing.
In a fixed synthetic Node 24.24.0 PassThrough stream, the same UTF-8 bytes
for two CRLF-terminated lines produce two line events when written together,
but three (including an empty line) when CR and LF arrive 250 ms apart
with the default readline setting. With `crlfDelay: Infinity` the delayed
case emits two lines; control inputs preserve a genuine empty line and
two CR-only terminated lines. This is documented
[readline behavior](https://nodejs.org/api/readline.html#readlinecreateinterfaceoptions),
not decoder corruption or a Node defect. Infinity is appropriate for a
byte stream whose protocol defines CRLF as one delimiter, not necessarily
an interactive terminal that needs time-dependent CR handling.

```sh
node node-readline-crlf.mjs
node --test node-readline-crlf.test.mjs
```

The replay uses only local synthetic input, records exact byte hex and
line events, and is separate from the exhaustive decoder partition audit.
No assertion is made about any network protocol or application parser.

## Correct UTF-8 decoding does not establish correct grapheme segmentation

A downstream text processor may start a fresh grapheme segmenter for
each already-decoded chunk. All code points and their order may be
preserved while the resulting user-perceived character boundaries change.

Use the official [Unicode 17.0.0 grapheme break test file](https://www.unicode.org/Public/17.0.0/ucd/auxiliary/GraphemeBreakTest.txt)
locally (SHA-256
`e2d134d2c52919bace503ebb6a551c1855fe1a1faec18478c78fff254a1793ec`):

    node grapheme-cut-replay.mjs GraphemeBreakTest-17.txt

The replay does not bundle the upstream test file. Node 24.24.0 with
ICU 78.3/Unicode 17.0, `Intl.Segmenter('en', {granularity:'grapheme'})`,
matched all 766 whole-text reference rows. Then every interior
code-point position, and every pair of such positions, is used as a cut.
The concatenated code-point sequence is identical in each test.

| Cuts | Partitions | Fresh per-chunk segmentation mismatches | Carry-last mismatches |
| --- | ---: | ---: | ---: |
| 0 | 766 | 0 | 0 |
| 1 | 1,224 | 599 | 0 |
| 2 | 602 | 539 | 0 |

Across all 2,592 partitions, the independent prediction based on the
official break markers disagreed with the actual fresh-chunk mismatch
indicator zero times: the mismatch occurred precisely when at least
one cut was inside an official cluster. This is a finite corpus result,
not a general proof of every tailored grapheme algorithm.

The experimental carry-last control re-segments the concatenation of
the pending last cluster and the next chunk, emits all but the new last
cluster, and flushes that pending cluster at EOF. It passed all these
short cases (maximum 14 code points); it is not guaranteed for other
data or implementations, and pending memory is not bounded by a
constant number of code points. For example, a separate synthetic base
letter followed by 4,096 combining acute marks formed one cluster of
4,097 code points (8,193 UTF-8 bytes) on this runtime.
Do not treat this as a production streaming implementation or a UI
rendering result. Grapheme clusters are segmentation units, not font
glyphs. See [UAX #29](https://www.unicode.org/reports/tr29/) for the
underlying Unicode segmentation specification.

### Audit a short UTF-8 excerpt of your own

    node grapheme-audit.mjs excerpt.txt 3

The optional final argument selects the maximum number of pieces (1,
2 or 3; default 2). It tests all code-point partitions of the strictly
decoded text within that limit. It does not test cuts inside encoded
bytes: the original byte decoder audit does that. No characters,
source path or hash are emitted. It compares the ordered grapheme
segments against the same runtime's whole-text segmentation, not
against an independent Unicode oracle for arbitrary input.

The report counts tested partitions and mismatches, and records the
first failing cut offsets in **code points**, starting from zero.
Exit 0 means no differences found, 1 means at least one difference,
and 2 means the audit cannot be completed. A literal UTF-8 BOM is
retained. Inputs are capped at 1,024 bytes and respectively 256, 128
or 64 code points; exceeding a limit is an error, never silent
sampling. A one-piece run is only a no-cut control.

A local invented excerpt containing a letter plus combining mark,
a two-code-point flag and CRLF has six code points and three
grapheme clusters. With up to three pieces, twelve of sixteen
partitions change the fresh-chunk segmentation, despite preserving
all the original code points. The separate original multilingual
four-code-point sample passes all seven partitions.

    node --test grapheme-audit.test.mjs

The command reads but never changes the supplied file. Counts and
offsets may be sensitive. This is a diagnostic for the source text
and runtime selected, not a general guarantee about a UI, streaming
chunker, or external application.

## Normalizing each chunk can also change the reconstructed text

Even when every cut preserves complete Unicode code points, normalizing
chunks separately and concatenating them is not generally the same as
normalizing the whole text. This is a known property of normalization
forms; see [UAX #15, concatenation of normalized strings](https://www.unicode.org/reports/tr15/#Concatenation).

The independent reference is the official
[Unicode 17.0.0 NormalizationTest file](https://www.unicode.org/Public/17.0.0/ucd/NormalizationTest.txt)
(SHA-256
`5019ffd530751a741900c849c0e010332f142a3612234639bd200b82138a87db`).
It is not bundled in the repository.

    node normalization-cut-replay.mjs NormalizationTest-17.txt

Node 24.24.0, ICU 78.3, Unicode 17.0. The 20,034 test rows
contain five input columns each. For each of four forms, all 100,170
whole-input cases matched the appropriate official comparison column.
We then evaluated every single interior code-point cut across all
five columns, including repeated strings (104,877 cuts per form).
The source-column-only counts are separately retained in the report.

| Form | Independently normalized chunks differ | Concatenation normalized again differs |
| --- | ---: | ---: |
| NFC | 60,199 / 104,877 | 0 |
| NFD | 7,316 / 104,877 | 0 |
| NFKC | 60,198 / 104,877 | 0 |
| NFKD | 7,373 / 104,877 | 0 |

For example, an ASCII letter followed by a combining acute accent
can be split between the base and mark. NFC on the two separate
pieces may keep both code points, while whole-text NFC composes them.
This matters if the exact normalized output feeds hashing or identity
comparison. Normalizing the full concatenation again is a control,
not a bounded-memory streaming implementation, and may be the wrong
operation if byte or name preservation is the actual contract.
The corpus purposefully exercises normalization boundaries; its
135,086 differences over 419,508 cut/form observations do not
estimate the rate in ordinary text, and whole-column agreement is
not full Unicode conformance certification. The tool never changes
the source file.

## The opposite direction: encoding JavaScript text chunks

A producer can split a JavaScript string before UTF-8 encoding, even when
there is no byte decoder involved. A cut between the two UTF-16 code units
of an emoji changes the bytes when each piece is encoded independently.
The [WHATWG TextEncoderStream contract](https://encoding.spec.whatwg.org/#interface-textencoderstream)
preserves a pending high surrogate between writes, unlike independent
TextEncoder calls.

    node node-text-encoder-stream.mjs
    node --test node-text-encoder-stream.test.mjs

Actual Node 24.24.0, seven invented strings, every zero-, one- or two-cut
partition at UTF-16 code-unit boundaries. Reference: whole Buffer UTF-8
encoding. The source strings, not byte streams, are split in this replay.

| Fixture | Partitions | Independent TextEncoder mismatch | TextEncoderStream mismatch |
| --- | ---: | ---: | ---: |
| ASCII | 4 | 0 | 0 |
| Mixed Chinese and emoji | 11 | 4 | 0 |
| Two emoji | 7 | 5 | 0 |
| Literal replacement plus emoji | 7 | 3 | 0 |
| Literal BOM plus emoji | 7 | 3 | 0 |
| Isolated surrogates plus emoji | 11 | 4 | 0 |
| Terminal high surrogate | 2 | 0 | 0 |
| Total | 49 | 19 | 0 |

All 19 mismatches coincide with a cut inside a surrogate pair. The
separate regression tests all 49 short concatenations over a small
alphabet (including isolated surrogates), plus empty intervening chunks
and terminal-surrogate finalization. The native stream is read
concurrently with writes to respect backpressure.

For applications that render streamed text and independently encode the
same pieces for persistence, hashing or forwarding, compare the delivered
bytes rather than only the joined JavaScript string. This complements
the earlier [UTF-16LE decoder emission experiment](UTF16-EMISSIONS.md):
the source here is already JavaScript text. Isolated surrogates are
replaced in the whole reference too, so agreement is **not** proof of
lossless preservation of malformed UTF-16. For a contract requiring
only valid Unicode strings, validate that separately. These are finite
API behavior controls, not an estimate of application failures or
an upstream bug report.

## SSE delivery is a separate boundary from decoding text or parsing JSON

An actual in-memory response replay with HTTPX 0.28.1 and HTTPX-SSE 0.4.3
checks a two-event UTF-8 fixture containing a Chinese character, emoji,
Unicode NEL (U+0085), line separator (U+2028), CRLF and multiline data.
For each of six suffixes, try every possible two-chunk byte cut, including
cuts inside multibyte characters and CRLF. No live server or AI API is used.

| Final data line ending | Sync/async byte cuts each | Final event dispatched |
| --- | ---: | --- |
| EOF directly after complete JSON | 96 | no |
| Single LF | 97 | no |
| LF LF | 98 | yes |
| CRLF CR | 99 | yes |
| CRLF CRLF | 100 | yes |
| CR CR | 98 | yes |

All 588 sync and 588 async cases preserve the first completed event,
including both Unicode separator characters, and agree with the fixture's
independent expected final-event membership. A complete JSON value on the
last data line is not enough to conclude that an SSE event was dispatched.

A separate negative control reads the complete same stream via HTTPX's
**general-purpose** `response.iter_lines()`. Its Unicode line splitting
separates NEL and U+2028, introducing an extra empty line inside the first
SSE data field in all 100 two-chunk layouts. Correct Unicode decoding
alone therefore cannot make a generic line reader a protocol-specific SSE
parser. These are distinct delimiter contracts, not a reported HTTPX
or HTTPX-SSE bug.

```sh
python -m unittest test_sse_boundary -v
```

Optional replay dependencies: `httpx==0.28.1`, `httpx-sse==0.4.3`.
This checks the actual installed synchronous and asynchronous response
parsers on trusted synthetic chunks, not real network transport, reconnection,
application tool completion, cancellation, or production failure rates.

### CSV field preservation after decoding

[CSV line-source replay](CSV-LINE-REPLAY.md) compares the actual Python
CSV parser on identical decoded text under different line-source
policies. All 2,211 byte-cut layouts preserve the authored fields when
stream state and physical line endings are retained; generic newline
translation can still change a field without changing row count.


### Default lowercase can depend on future scalar values

The [Unicode case mapping FAQ](https://unicode.org/faq/casemap_charprop.html)
explains context-dependent Greek sigma casing. Even when decoded
chunks end at complete Unicode scalar boundaries, lowercasing each
chunk separately can change the resulting text. This differs from
the earlier decoding, normalization, and grapheme-boundary problems.

The optional [stateful lowercase stream](stream-lowercase.mjs)
implements default JavaScript lowercase with a deferred final-sigma
decision. It retains the last non-case-ignorable character's cased
state, defers a capital sigma when the preceding context is cased,
and buffers subsequent case-ignorable scalars until a non-ignorable
scalar or EOF resolves that decision. Case-ignorable has precedence
even for characters that are also cased. It exposes a bounded
pending context rather than claiming arbitrary inputs can be handled
with constant memory and no output delay.

```js
import { LowercaseStream } from "./stream-lowercase.mjs";
const s = new LowercaseStream();
const lower = s.write("AΣ") + s.write("\u0301A") + s.finish();
// lower === "aσ\u0301a", same as whole-string toLowerCase()
```

```sh
node lowercase-cut-replay.mjs
node --test lowercase-stream.test.mjs
```

Actual Node 24.24.0, ICU 78.3 (Unicode 17.0): all 66,429 words of
length 1–5 over nine authored scalars (ASCII A, Σ, σ, ς, U+0345,
combining acute, apostrophe, space, emoji), and all 1,000,359
partitions along scalar boundaries. Independently lowercased chunks
differed from whole-string lowercase in 108,952 layouts; the stateful
stream differed in zero. Independent CPython 3.12.16 (Unicode 15.0)
and Node whole-string outputs over the selected words had identical
SHA-256 when encoded as one UTF-8 JSON string per line:
`de79fed6fbeb503891c1586063775e5afb4c0448ebf66dc32531e185fedad776`.
These are finite controls, not a performance or all-Unicode conformance
claim. A stress control delayed 20,000 combining marks until the next
cased character; the explicit pending limit rejects overflow instead
of guessing.

Supply chunks that are already well-formed UTF-16 at scalar boundaries.
Each write accepts at most 1,000,000 UTF-16 units and the default
pending limit is 65,536 case-ignorable scalars (configurable up to
1,000,000). Call finish once. On any input error, discard the partial
output of that run; the stream closes and cannot be reused. Locale-
sensitive mapping, case folding, title casing, normalization and
UTF-16 surrogate-pair repair are separate problems and not implemented
here. This does not replace a full Unicode casing library.

### Literal replacement across chunk boundaries

A decoded chunk can split a multicharacter delimiter even when no byte
decoding error occurs. Independently replacing a marker in each chunk
can miss a match, and overlapping patterns make buffering only the
last character insufficient.

```js
import { LiteralReplaceStream } from "./stream-literal-replace.mjs";
const stream = new LiteralReplaceStream("END", "!");
const result = stream.write("aE") + stream.write("N") +
               stream.write("Db") + stream.finish();
// a!b
```

The stream implements nonoverlapping literal JavaScript replacement
on UTF-16 code units, equivalent to
`whole.replaceAll(search, () => replacement)` for accepted inputs.
It retains at most search.length - 1 logical pending code units; use
finish once to emit a partial final marker. The replacement is literal
(including dollar signs), not a regular expression or substitution
template. It deliberately works at JavaScript code-unit boundaries,
including split surrogate pairs, and is not a Unicode decoder.
Caller must decode bytes before using it and handle outgoing encoding
separately. The pending length is not a heap or performance measurement.

```sh
node literal-replace-replay.mjs
node --test literal-replace-stream.test.mjs
```

Actual Node 24.24.0: 781 authored input strings of length 0–4 over
five tokens (a, b, dodo emoji and its two individual surrogate code
units), six literal search/replacement pairs and all code-unit
partitions of each string. Across 67,866 combinations, independent
chunk replacement differed from the native whole-string callback in
7,013; the stateful stream differed in zero. Explicit controls cover
overlap, dollar literals, replacement containing its own search,
split surrogate pairs, truncated final markers and empty replacement.
A long marker retains 4,095 logical units of context, not the entire
input. The nonempty search and the replacement are each bounded to
4,096 units (empty replacement is allowed); write chunks to 65,536 units and
per-write output to 8 Mi code units. On refusal discard partial output
from the run. These finite controls establish replacement behavior
for the selected native cases, not general regex, normalization,
privacy filtering, Unicode well-formedness, or application accuracy.

## Streaming Base64: complete transport does not imply complete binary payload

When an existing service streams **one continuous standard Base64 string**,
network chunk boundaries need not align with its four-character quanta.
Decoding each chunk independently with native Node `Buffer.from(chunk,
"base64")` may silently lose or change binary bytes even when every ASCII
character reaches the receiver. For separately encoded independent
messages, use their actual message boundaries instead.

```sh
node base64-cut-replay.mjs
node --test stream-base64.test.mjs
```

On Node 24.24.0, ten deterministic binary fixtures of 0–9 bytes were
encoded using native Buffer. We enumerated every partition of the
resulting short ASCII strings:

| Method | Layouts | Incorrect decoded bytes |
| --- | ---: | ---: |
| Decode each chunk independently | 6,553 | 6,503 |
| Stateful strict decoder | 6,553 | 0 |

The reusable [Base64DecodeStream](stream-base64.mjs) retains at most
three ASCII characters between calls. Use `write(chunk)` for each
chunk and require a successful `finish()` before accepting the complete
payload; the decoded prefixes returned earlier are provisional.

```js
import { Base64DecodeStream } from "./stream-base64.mjs";
const decoder = new Base64DecodeStream();
const decoded = Buffer.concat([
  decoder.write("Y"),
  decoder.write("WJj"),
  decoder.finish()
]);
console.log(decoded.toString("utf8")); // abc
```

The strict profile supports the standard alphabet, complete quanta and
canonical required final padding. It rejects nonzero unused pad bits,
incomplete final groups, whitespace, URL-safe spelling, and extra data
after padding. This intentionally differs from permissive native Buffer
decoding. All 65,792 canonical padded terminal quanta (one- or two-byte
payloads) were accepted; all 200,448 otherwise identical nonzero
unused-bit alternatives were rejected. Four chunk widths on a separate
256 KiB+2-byte fixture reproduced the source exactly, with at most
three retained characters and explicit empty chunks.

These are bounded synthetic byte-level checks, not a proof of any
particular service's framing, payload completeness, digest authenticity,
network performance, or model audio behavior. Stage and validate the
whole decoded payload when partial bytes cannot be safely consumed.

## Two independent boundaries in percent-encoded form components

After a parser has separated a form field, its ASCII encoded value can still
split in the middle of either a percent escape or a multi-byte UTF-8 character.
Decoding each chunk independently with native `URLSearchParams` can silently
produce the wrong text even though decoding the complete value is correct.
For example, `%E9%B9%88` is 鹈 when decoded together; decoding
`%E9%B9` and `%88` separately loses that character.

```sh
node form-component-replay.mjs
node --test stream-form-component.test.mjs
```

Observed on Node 24.24.0, using ten valid fixtures and every partition into one
to three nonempty chunks (plus the empty value):

| Method | Partitions | Wrong text |
| --- | ---: | ---: |
| Independent native URLSearchParams values per chunk | 268 | 215 |
| Strict streaming component decoder | 268 | 0 |

The whole native form value and whole `decodeURIComponent` (after replacing
literal plus signs with spaces) agree for every valid fixture. Nine malformed
fixtures across 157 partitions are rejected by the strict streaming decoder.
The replay also inserts empty writes and covers literal plus, percent, NUL,
BOM, and encoded field delimiters.

```js
import {FormComponentDecoder} from './stream-form-component.mjs';
const d = new FormComponentDecoder();
const pieces = [d.write('%E'), d.write('9%B9'), d.write('%88'), d.finish()];
console.log(pieces.join('')); // 鹈
```

The decoder carries at most two pending ASCII characters from the percent escape
and the native UTF-8 decoder's incomplete byte sequence. It recognizes only an
already-separated ASCII component using letters, digits, `._~*+%-`; it is **not**
a URL, query, or full form-body parser. It deliberately rejects malformed escapes
and UTF-8 rather than implementing URLSearchParams' forgiving behavior. Field
delimiters must be handled before decoding, and emitted text is provisional until
finish succeeds: no atomic output, security validation, normalization, or
untrusted-form admission policy is claimed. A failed stream must be discarded.

## Stream explicit HTML character references without decoding fragments independently

Even correctly decoded Unicode chunks can split an HTML character reference.
For example, Python's native `html.unescape("&notin;")` is ∉, but unescaping
`"&not"` and `"in;"` independently yields different text. A reference may
also expand to multiple code points, such as `&NotEqualTilde;`.

```sh
python -B stream_html_refs.py
python -B -m unittest test_stream_html_refs -v
```

Actual CPython 3.12.16 replay enumerates every semicolon-terminated name
from the native HTML5 entity table, at every interior two-chunk cut:

| Method | Named references | Partitions | Different from whole native decoding |
| --- | ---: | ---: | ---: |
| Independent native unescape on each chunk | 2,125 | 16,129 | 16,129 |
| Strict reference streaming decoder | 2,125 | 16,129 | 0 |

This is a finite **reference-level** stress test, not a rate estimate for
ordinary text or arbitrary streaming traffic. Mixed Unicode, numeric
references, a multi-code-point entity and literal reference-looking output
also agree across up to three nonempty chunks and inserted empty writes.

```python
from stream_html_refs import ReferenceDecoder
decoder = ReferenceDecoder()
pieces = [decoder.write("A &no"), decoder.write("tin; B"), decoder.finish()]
assert "".join(pieces) == "A ∉ B"
```

The narrow decoder accepts already-separated plain-text content with explicit
semicolon-terminated named references and numeric references (at most eight
decimal or hexadecimal digits). A literal ampersand must be encoded as
`&amp;`. It carries at most 31 pending reference characters, preserves
ordinary Unicode and uses Python's native numeric unescape semantics
(including replacement and legacy mappings). It rejects unknown,
semicolonless, incomplete or overlong references. It decodes only once:
`&amp;lt;` becomes literal `&lt;`, not `<`. It does not implement the
forgiving HTML tokenizer, attribute-context rules, markup parsing or
sanitization, and must not be used as a security boundary. Output pieces
are provisional until finish succeeds; a failed stream must be discarded.

## Complete decompressed output is not proof of complete gzip delivery

The native incremental gzip decoder can emit every original byte before it
has received and validated the member's final integrity trailer. A caller
that treats output length, a content hash or `flush()` alone as completion
can silently accept truncated delivery.

```sh
python -B gzip_boundary_audit.py
python -B -m unittest test_gzip_boundary_audit -v
# Check a bounded single-member file without emitting its contents:
python -B gzip_boundary_audit.py input.gz
```

Native CPython 3.12.16 replay (zlib runtime reported as 1.4): a synthetic
1,200-byte UTF-8 payload compresses to 44 bytes. All 44 proper prefixes
are incomplete. Nine prefixes (35 through 43 bytes) still return the
entire original payload from `decompress()+flush()` with `eof == False`.
GNU gzip independently returns the full 1,200 bytes for 35- and 43-byte
prefixes but exits nonzero. A pipeline must not ignore that producer status.

The strict receipt accepts no truncated prefixes, and all 45 two-chunk
partitions (including edge cuts) of the complete member produce the same
SHA-256. It independently rejects every mutated trailer byte in the
fixture. It checks native gzip EOF and emits a digest only after validation.

The tool is a deliberately narrow, bounded **single-member** verifier;
it rejects concatenated members and all trailing bytes, including padding,
and enforces separate 16 MiB maximum compressed and expanded byte budgets
(adjust down as needed). It does not authenticate origin or replace an
expected digest. A valid member may still contain the wrong payload.
No plaintext is printed. Invoke against trusted local inputs.

## Exact streamed decomposition with an explicit carry budget

Unlike normalizing chunks independently, NFD/NFKD can be streamed over
Unicode scalar text by decomposing each scalar with the native Unicode
database, retaining consecutive nonzero canonical-combining-class
characters, and stably ordering them before the next class-zero
character or end of stream. This is decomposition and canonical ordering,
not the composition phase of NFC/NFKC; see Unicode
[UAX #15](https://www.unicode.org/reports/tr15/).

```python
from stream_decompose import DecompositionStream

stream = DecompositionStream("NFD", max_nonstarters=4096)
out = stream.feed("a\u0301") + stream.feed("\u0323") + stream.finish()
```

The retained nonstarter limit applies after decomposition expansion.
If a later lower-class mark must reorder across a run longer than the
budget, the stream refuses rather than flushing a wrong prefix or
inserting new text. A failed stream cannot be resumed. Earlier emitted
chunks are provisional until finish succeeds: a delivery caller must
stage or discard them as appropriate. Chunk size and returned output
buffers remain caller-controlled; the limit bounds retained
**nonstarter carry**, not total process memory. This is not Unicode
Stream-Safe Text Process (which may insert CGJ), a UTF-8 decoder,
an NFC/NFKC implementation, or grapheme segmentation.

### Native conformance replay

Actual CPython 3.12.16 / Unicode database 15.0.0:
[official Unicode 15.0.0 NormalizationTest.txt](https://www.unicode.org/Public/15.0.0/ucd/NormalizationTest.txt)
with 19,074 rows and five source columns. Compare every two-chunk cut
(including empty prefix/suffix) to the file's expected NFD/NFKD columns.

| Form | Input strings | Cuts | Mismatches | Maximum retained nonstarters |
| --- | ---: | ---: | ---: | ---: |
| NFD | 95,370 | 288,043 | 0 | 5 |
| NFKD | 95,370 | 288,043 | 0 | 5 |

The finite corpus does not imply a universal five-code-point carry
bound. A synthetic counterexample contains 4,096 acute accents followed
by a dot below; independent chunk normalization differs from whole NFD.
A 4,096 budget refuses and a 4,097 budget returns exact native NFD.
Raw [observations](observed-stream-decomposition.json) include the data
digest; the data file is not bundled. The replay requires a matching
native Unicode database and exact source bytes.

```sh
python -B decomposition_corpus_replay.py NormalizationTest-15.txt
python -B -m unittest test_stream_decompose -v
```

### Compare delivered text without rewriting or publishing it

The standard-library digest CLI checks two selected quiet local UTF-8
files, keeping both raw and NFD/NFKD byte counts and SHA-256 digests:

```sh
python decomposition_digest.py approved.txt received.txt --form NFD
```

Exit 0 means normalized length and digest match, 1 means they differ,
and 2 means an unavailable review (invalid UTF-8, incomplete final
scalar, I/O failure, or a declared resource budget exceeded).
Raw and normalized digest equality are reported separately. A raw mismatch
is still a raw mismatch even when the chosen normalized identity agrees.
NFKD is an explicitly different policy that can erase compatibility
distinctions (for example ligature versus separate letters); do not use
it as a universal identifier policy. Both modes preserve literal BOM,
line endings and character case except changes defined by the chosen
decomposition.

The CLI streams strict UTF-8 into the bounded decomposition state,
finalizes both before returning any digest, and detects ordinary changes
to the opened file's metadata during reading. Default/maximum budgets:
64 MiB raw input per file, 256 MiB normalized output per file, read chunks
65,536 bytes (maximum 1 MiB), retained decomposed nonstarters 4,096
(maximum 65,536). No normalized text or partial receipt is emitted,
and neither file is rewritten. It is a snapshot check for trusted quiet
regular files, not cryptographic proof of provenance, equivalence across
normalization database versions, or a general security sanitizer.

The [synthetic delivery replay](decomposition_digest_replay.py) writes
two temporary files of 1,250,000 and 1,450,000 bytes. With read chunks
of 17 and 65,536 bytes, their raw digests differ while their NFD digests
agree exactly with the independently normalized byte sequence; repeating
both reads with 4,096-byte chunks preserves the digest.
[Recorded result](observed-decomposition-digest.json).

```sh
python -B decomposition_digest_replay.py
python -B -m unittest test_decomposition_digest -v
```


## Bounded streaming composition: a class-zero boundary can still compose

NFC and NFKC need an additional check beyond the decomposition stream.
For example, the Hangul scalars U+1100 U+1161 can combine with the
following U+11A8 even though the latter has canonical combining class
zero. Independently normalizing these pieces does not yield the whole
string's NFC.

```python
from stream_compose import CompositionStream
stream = CompositionStream("NFC", max_retained_scalars=64)
pieces = [stream.feed("\u1100"), stream.feed("\u1161"),
          stream.feed("\u11a8"), stream.finish()]
assert "".join(pieces) == "\uac01"
```

The composition stream first decomposes each input scalar with native
NFD or NFKD. It keeps the unresolved decomposed segment, including a
starter if present. At a class-zero candidate boundary it checks whether
native NFC of the normalized left segment plus the new scalar changes
that concatenation. If it does, the scalar remains in the retained
segment rather than emitting the left side. Otherwise the left side
is emitted. At end of input it composes the remaining segment.

The positive carry limit counts **all retained decomposed scalars**,
not only nonstarters, after expansion. A budget of 2 refuses the
three-scalar Hangul composition in the example; 3 accepts it.
Long combining runs may also refuse. Prior emitted pieces remain
provisional until successful finish. This is a scalar-text interface,
not UTF-8 decoding, total memory bound, grapheme segmentation, or a
new Unicode normalization implementation independent of the runtime
database. It does not silently truncate, insert CGJ, or emit a
successful completion after failure.

Actual Unicode 15.0 conformance data (same independently pinned
[NormalizationTest.txt](https://www.unicode.org/Public/15.0.0/ucd/NormalizationTest.txt)
and CPython 3.12.16 as the decomposition replay):

| Form | Inputs across five columns | Two-chunk cuts | Mismatches | Max retained scalars |
| --- | ---: | ---: | ---: | ---: |
| NFC | 95,370 | 288,043 | 0 | 6 |
| NFKC | 95,370 | 288,043 | 0 | 6 |

All 19,074 corpus rows were tested, including empty-prefix/suffix cuts;
two complete replays produced byte-identical [observations](observed-stream-composition.json).
The regression also checks every partition of short mixed cases,
4,000 seeded mixed-script chunk sequences, Hangul budget rejection,
and a late lower-class mark after 4,096 marks. These are finite
conformance and stress observations, not a claim of exhaustive proof
for every possible input, Unicode version or memory layout.

```sh
python -B -m unittest test_stream_compose -v
python -B composition_corpus_replay.py NormalizationTest-15.txt
```

The new corpus replay uses the already pinned 15.0 normalization data;
the Unicode conformance CI checks the exact archived result without
downloading the data in the ordinary offline suite.


### Apply all four normalization policies to a local UTF-8 delivery

The existing digest receipt now accepts NFC/NFKC as well as NFD/NFKD.
Choose the normalization policy independently; raw byte identity remains
a separate result, and compatibility equivalence is not authorization
to replace text that the application must preserve.

```sh
python -B decomposition_digest.py approved.txt received.txt --form NFC --max-retained-scalars 4096
python -B decomposition_digest.py approved.txt received.txt --form NFKC --max-retained-scalars 4096
```

For NFC/NFKC, the new flag counts all retained decomposed scalars
(including starters), not just nonstarters. It defaults to 4,096,
is bounded to 1–65,536, and is refused for NFD/NFKD. The old
`--max-nonstarters` option remains limited to NFD/NFKD, including a
zero carry budget, and is refused for composition. The receipt
reports observed `max_retained_scalars` for composition and retains
the old `max_retained_nonstarters` field and old NFD/NFKD output.
Other input/output/chunk bounds and exit semantics are unchanged.
Malformed or incomplete UTF-8, invalid budget, and carry overflow
produce exit 2 without partial digests. The CLI does not rewrite files,
and the digest only becomes available after successful finalization.

Actual CPython 3.12.16 native file replay, 50,000 repetitions of a
fictional UTF-8 string containing a decomposed Hangul syllable, late
combining marks, a compatibility ligature, CJK, emoji, BOM and CRLF:

| Policy | Reference raw bytes | Delivery raw bytes | Raw match | Normalized match |
| --- | ---: | ---: | --- | --- |
| NFC | 1,600,000 | 1,300,000 | no | yes |
| NFKC | 1,600,000 | 1,300,000 | no | yes |

Each delivery was generated by the whole-string native normalization
under that stated policy. Even with equal output byte lengths, the
NFC and NFKC normalized hashes differ. The actual files were read at
17 and 65,536-byte chunks, then independently at 4,096 bytes. Both
policies matched the native expected SHA-256 with at most three
retained scalars in this fixture. Two complete replays produced
byte-identical [evidence](observed-composition-digest.json); the earlier
NFD replay remains byte-for-byte compatible. This is local synthetic
evidence, not an assurance of semantic interchangeability of texts.

```sh
python -B composition_digest_replay.py
python -B -m unittest test_decomposition_digest -v
```

## XML can parse after canonicalization while QName values lose their binding

[Python ElementTree canonicalization](https://docs.python.org/3.12/library/xml.etree.elementtree.html#xml.etree.ElementTree.canonicalize)
documents explicitly QName-aware attributes and prefix rewriting.
[XML Schema](https://www.w3.org/TR/xmlschema11-1/) uses QName-valued
`xsi:type` declarations. A syntactically well-formed XML document can
therefore still lose the selected attribute's namespace identity.

```sh
python -S -B xml_qname_receipt.py approved.xml delivery.xml
```

The default selection is `{http://www.w3.org/2001/XMLSchema-instance}type`;
use `--attribute '{urn:example}name'` only for a field known independently
to contain a QName. This compares expanded identities under the in-scope
namespace bindings, alongside expanded element names and depth in preorder.
Identical element structure is required before reporting ordinal-by-ordinal
differences. It does not compare other attributes or text, check XML
signatures, validate an arbitrary schema, or infer which fields contain QNames.
Only UTF-8 XML 1.0 ≤1 MiB, up to 10,000 elements and depth 64, no DTD
or custom entities, and an ASCII QName lexical subset are supported (unsupported
selected values are not treated as successes). The exact selected values are
not echoed. Exit 0 means selected expanded values match, 1 means different,
2 means review unavailable.

```sh
python -S -B xml_qname_replay.py
# Optional independent schema replay with lxml 6.1.1:
python -B xml_qname_replay.py --schema
```

The [six-case observation](observed-xml-qname-schema.json) uses invented
XML and XSD, actual CPython 3.12 ElementTree canonicalization and independent
lxml schema validation. All six XML files parse. The two canonicalizations
without QName-awareness drop a prefix used only in the attribute value:
both schema validation and the receipt reject them. QName-aware
canonicalization with and without prefix rewriting preserves the selected
expanded identity and schema validity. Changing to another declared type
keeps the document schema-valid but the receipt detects the changed identity.
The test also checks local namespace rebinding, default namespaces,
structure mismatch, missing attributes, and refusal of DTD input.
This is a selected-value acceptance check, not a general XML losslessness
or canonical signature verification claim.

## Successful gzip decoding does not establish the intended member sequence

The [multi-member receipt](gzip_members_receipt.py) is independent of
the preceding strict single-member checker. CPython's documented
[`gzip.decompress`](https://docs.python.org/3.12/library/gzip.html)
supports concatenated members;
[`zlib.decompressobj`](https://docs.python.org/3.12/library/zlib.html)
exposes native EOF and unused input at a boundary.

Actual CPython 3.12 replay: three independently compressed shards
containing 600, zero and 1,100 bytes produce a 95-byte gzip file.
Plain `zlib.decompress(raw,31)` returns the first 600 bytes without
raising; native `gzip.decompress` returns all 1,700 bytes.
The receipt verifies all three native integrity trailers, records
each compressed offset and expanded digest, and agrees across all
96 two-chunk cuts plus one-byte transport chunking. A prefix cut
at a complete member boundary is itself valid gzip; the independently
approved member count refuses it. An extra empty member leaves the
aggregate decoded hash unchanged but fails the approved count.
Python's gzip decoder also accepts zero padding; this explicit strict
policy rejects it and other trailing bytes, as well as trailer
corruption and incomplete members.

```sh
python -B gzip_members_receipt.py received.gz --expected-members 3
python -S -B -m unittest test_gzip_members_receipt -v
```

Supply `--expected-sha256` for an independently approved decoded
digest if available. Exit 0 means the native member sequence is
complete under the strict policy and supplied expectations match;
1 means a valid sequence differs from its expectation; 2 means
invalid or unavailable evidence. No digest is emitted for a
truncated, corrupted or budget-exceeded member sequence.
The CLI reads 64 KiB chunks, caps compressed and expanded totals
at 16 MiB each and member count at 1,024 (adjust down as needed);
the caller's chunks determine intermediate buffer size when
using the library. No decoded content is printed or written.
The member records contain exact half-open compressed offsets and
decoded hashes, but do not authenticate origin, prove intended
member boundaries without independent expectations, or provide
a general compression-format validator. The native decoder
difference is expected API behavior, not a zlib defect.

### Same complete decoded bytes and member count can still hide a changed boundary

[Ordered source-shard manifest](gzip_member_manifest.py) compiles
an independent expectation from explicitly approved **uncompressed**
shards, in the order they must be delivered. It verifies the
received gzip using the complete-member receipt, followed by each
member's ordered length and SHA-256, aggregate digest and count.

```sh
python gzip_member_manifest.py compile approved-1.bin approved-empty.bin approved-3.bin > approved-members.json
python gzip_member_manifest.py verify approved-members.json received.gz
python -S -B -m unittest test_gzip_member_manifest -v
```

Actual three-shard gzip controls preserve the same aggregate decoded
bytes and member count in every case:

| Delivery | Member manifest |
| --- | --- |
| Original independent compression | match |
| Recompressed with another level and gzip timestamp | match |
| Move the empty member to the end | different: members 2, 3 |
| Move the final byte of shard 1 into shard 2 | different: members 1, 2 |

All four decompress natively to the exact same bytes. The stricter
ordered ledger accepts recompression rather than checking compressed
byte equality. A separate actual GNU gzip 1.13 producer emits three
members, including an empty member, that match a manifest compiled
from the original shards. Linux CI explicitly executes that native
producer control, while both operating systems execute the standard
library cases.

The JSON report lists only ordinal differences and aggregate/count
matches; no names or decoded bytes. Trusted source files and manifest
must belong to the same independently approved snapshot. Compilation
reads source bytes once in caller-selected order, does not infer their
intended ordering, does not authenticate a manifest, and cannot
guarantee the sources remain unchanged afterward.
Verify exits 0 on match, 1 on a valid different delivery, 2 when
evidence is unavailable. The strict native member and byte limits
continue to apply. Recompression is intentionally permitted because
only ordered decoded shard identity is the declared contract.

### Literal match-count delivery across Unicode and binary columns

[Arrow #56396](https://github.com/apache/arrow/issues/56396) reports a
UTF-8 empty-match counting discrepancy. On actual PyArrow 25.0.1 and
27.0.0, `arrow_literal_count_replay.py` checks 288 counts per version
(12 rows, six literal patterns, four column types). Both versions give
14 wrong counts: seven Unicode rows each for string and large_string
with an empty pattern. Binary and nonempty literal cases agree with
the stated contract. See the two archived `observed-arrow-literal-count-*.json`
files. These are literal, case-sensitive, non-overlapping counts; they
do not establish regex, grapheme, normalization or locale semantics.

Use the dependency-free acceptance check on your own exported counts.
The source is an independently approved UTF-8 JSON object, e.g.
`{"unit":"codepoint","pattern":"","rows":[{"id":"r1","text":"日本"}]}`.
The producer result is a JSON array, e.g. `[{"id":"r1","count":3}]`.
For a byte-based contract use `"unit":"utf8-byte"` instead (expected 7).
Null source values must have null outputs. Supply the independently
recorded source SHA-256:

```sh
python literal_count_receipt.py source.json counts.json --source-sha256 APPROVED_SHA256
```

Exit 0 means exact row identity and counts; 1 means a mismatch; 2 means
invalid input or an incorrect source pin. The report does not echo text
or identifiers. Both files are read only, capped at 4 MiB each. This
does not validate how the producer obtained its input or guarantee
privacy of count/digest metadata.

## Strict instruction-file intake

The [instruction text receipt](INSTRUCTION-TEXT-RECEIPT.md) distinguishes
raw bytes and exact decoded UTF-8 text for BOM-marked UTF-16/32 and UTF-8.
Ten positive and nine negative invented files calibrate actual pinned
Gemini CLI decoding helpers, including incomplete code units, legitimate
replacement characters and ambiguous imports. The read-only command refuses
invalid text and optionally checks independent raw/text pins.

### Case-insensitive search positions are not original byte positions

Python's [default Unicode casefold](https://docs.python.org/3.12/library/stdtypes.html#str.casefold)
can expand a scalar (for example, sharp s into two letters), changing
both lengths and match boundaries. An index in the transformed string
is not an index into the original source.

Nine original fixtures, CPython 3.12 / Unicode 15.0, contain 22 folded
hits. Naively using folded code-point offsets to slice the source finds
only eight valid slices. Eighteen hits are exact whole-scalar original
substrings; four land inside an expanded scalar and are explicitly
reported separately. UTF-8 byte spans are half-open and overlapping
matches are retained. The reference checks every short substring
independently over an 11-character alphabet and nine queries.

```sh
python -S -B -m unittest test_casefold_span_receipt
python -B casefold_span_replay.py
python -S -B casefold_span_receipt.py source.txt query.txt --require-source-sha256 SHA256
```

Read-only, bounded exact literal matching under Python default casefold,
not locale-sensitive casing, normalization, regex, grapheme boundaries,
or edit authorization. Source and query hashes plus Unicode version
identify a capture; no source text is emitted. A result can legitimately
have zero spans and exits 0 if the search completed, 2 if unavailable.

### A normalized search result is not automatically an editable original span

The [normalization span receipt](normalization_span_receipt.py) binds each complete whole-text NFC or NFKC match to original byte boundaries only when normalizing the left prefix, matched original span, and right suffix separately gives exactly the whole normalized text. A compatibility ligature `ﬃ` contains a normalized `fi` match but no whole original scalar span for just `fi`. Likewise canonical combining-mark reordering can make a normalized `à` appear before a mark that preceded the combining grave in the original. That partial match has no separable contiguous original span under this contract. The tool does not infer edit permission or modify text.

```sh
python -S -B normalization_span_receipt.py approved.txt query.txt --form NFC --require-source-sha256 HEX
python -S -B normalization_span_replay.py
python -O -S -B -m unittest test_normalization_span_receipt
node --test normalization-span-native.test.mjs
```

On nine original fixtures × both normalization forms, 34 normalized hits include 3 unmapped hits (one partial ligature, two canonical-reordering cases). All 31 admitted original spans are independently checked. The CPython exhaustive independent oracle covers 9,840 short-string/query/form combinations; a separate V8 normalization and Buffer byte-length oracle checks all 18 fixed captures. No regex matching, editing, grapheme safety, streaming or general locale semantics are implied. In particular this is not an isolated-substring search: a raw `e` before an acute combining mark need not survive as a separate `e` in whole-text NFC. The bounded algorithm uses at most 1,024 Unicode scalars, 16 KiB source bytes, 1 KiB nonempty query, and 4,096 normalized hits. It reports zero-based half-open UTF-8 spans, raw source and query digests, normalization form and runtime Unicode version. Exit 0 means a report exists (even zero mapped spans), 2 unavailable. Retain approved source bytes independently. [Recorded results](observed-normalization-spans.json).

[Literal file-hit roster](LITERAL-FILE-ROSTER.md): compare selected files and returned hits across search backends.

### Keep only the normalized match endpoints

The same separability contract can avoid retaining normalized copies of
every prefix and suffix. Search the whole normalized string first. Only
the match endpoints can admit original boundaries; when both cuts
are independently separable and the normalized middle equals the
query, the complete concatenation is already established. Unmapped
hits and exact ordering are unchanged, including overlaps and
compatibility expansions. The original scalar and byte budgets remain.

```sh
python -S -B normalization_span_memory_replay.py
```

A direct previous-source versus new-source comparison on Python 3.12.16
at 1,024 scalars produced identical complete reports for five fixtures.
The measured traced allocation peaks fell from 1,357,709 to 2,740
bytes for an absent query and from 4,551,842 to 56,742 for a sparse
astral-text query. Dense overlapping matches dropped from 1,438,415
to 375,494 bytes. These are local function-allocation measurements,
not process RSS or guaranteed timings. The optional replay compares
the materialized-cut oracle against the optimized implementation
on deterministic original strings; it does not require file access
or assert a timing threshold.

[Added-token ID identity](TOKENIZER-ADDED-IDENTITY.md): 576 actual synthetic
Python configuration round-trips distinguish unchanged token declarations
from actual encoding IDs, with twelve fresh processes per version.

## Exact token-ID delivery

[Token-ID roster review](TOKEN-ID-ROSTER-REVIEW.md) compares approved query text and ordered token IDs with a pinned read-only file receipt; it does not execute a tokenizer.

## Literal replacement budgets

[ASCII literal replacement count acceptance](LITERAL-REPLACE-BUDGET.md): 288 native calls, zero-count results compared separately from unlimited replacements.

- [Calendar date + weekday receipt](WEEKDAY-DATE-RECEIPT.md): independently validate a redundant weekday token without silently shifting the approved date.

## Exact tag handoff

[Tag-case receipt](TAG-CASE-RECEIPT.md) checks explicit ordered approved labels against delivered labels and reports distinct-label collisions. Native string conversion from Linkwarden #1970 changes 11 of 24 invented labels and collapses nine pairs; no server or database was run.

[Literal evidence window for memory search](LINGER-PREVIEW-WINDOW.md): preserve exact source span and UTF-16 budget even with CRLF or a long paragraph.

- [Stable ElementTree text/tail snapshots](ELEMENT-TEXT-SNAPSHOT.md): preserve actual checkpoint strings without copying an entire XML tree.

- [Raw POSIX filename handoff receipt](RAW-PATH-RECEIPT.md): independent byte-roster comparison catches invalid UTF-8 filename collisions even when counts and paths appear valid.

- [Explicit Ruff configuration gate](RUFF-SCOPE-GATE.md): pinned file/config groups catch false-clean mixed-directory lint runs.

- [Dormant suppression comment receipt](NOQA-DORMANT-RECEIPT.md): detect unintended removal of expressly protected nested suppression comments before accepting a source edit.
