# Literal evidence spans for long memory-search previews

A ranked result can contain the query in indexed text but omit it from the
visible snippet. The offline helper produces an exact contiguous slice of the
original text containing a specified literal evidence term, with optional
ellipsis markers and an explicit UTF-16 code-unit budget. Its source offsets
exclude the markers. An independent check rejects changed text, bad spans,
missing literals, surrogate-pair cuts and budget overflow. It is an
evidence-span utility, not a BM25/tokenization replacement, heading policy,
rank change, or automatic patch to a memory database.

## Actual Linger source replay

[Linger issue 2168](https://github.com/simplexai-labs/linger/issues/2168)
reports omitted paragraphs with CRLF. The exact public commit
[04b08a01d](https://github.com/simplexai-labs/linger/tree/04b08a01da0ca2b2b519cdc07c99a90f95be0c0b)
functions contentWindow and tokenizeSearchText were executed in Node 24
using source Git-blob pins. We supply synthetic long text directly; there is
no database, chunkSource execution, or full Personal Knowledge route.

54 controls: three literal terms (Latin, Han, emoji), three newline patterns,
two placements (separate paragraph or same long paragraph), three preview
budgets. 36 controls produce actual search terms. Original preview contains
the literal in 12 and omits it in 24: both LF and CRLF long same-paragraph
matches are hidden, and the CRLF separate-paragraph case is hidden too.
The emoji has no query tokens here; its 18 cases are literal-window controls
only, not ranking failures. All 54 independent literal spans passed the
original source-slice and budget checks. The original document and offsets
are untouched. The source reporter is working on the CRLF boundary fix;
this is not a competing upstream PR or a proposed replacement for the
original snippet's heading semantics.

```sh
node --test literal_preview_window.test.mjs
curl -fL https://raw.githubusercontent.com/simplexai-labs/linger/04b08a01da0ca2b2b519cdc07c99a90f95be0c0b/apps/node-services/src/bm25.ts -o upstream-bm25.ts
curl -fL https://raw.githubusercontent.com/simplexai-labs/linger/04b08a01da0ca2b2b519cdc07c99a90f95be0c0b/apps/node-services/src/memory/search/content-window.ts -o upstream-window.ts
node linger_preview_native.mjs upstream-bm25.ts upstream-window.ts
```
[Observed results](linger-preview-observed.json). Tests also include 512
deterministic mixed Unicode controls. The exact literal contract is separate
from a normalized tokenizer match; absent or over-budget literals are
unavailable rather than guessed.
