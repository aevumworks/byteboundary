# A tag handoff can silently collapse distinct labels

[Linkwarden #1970](https://github.com/linkwarden/linkwarden/issues/1970)
describes generated uppercase acronyms being recased after generation.
We executed only the ordinary JavaScript title-case function from
the reported revision, with the exact worker length check, over a
new invented label roster. We did **not** start Linkwarden or call
an AI provider, database or external model.

The actual Node 24 replay of 24 labels changed 11 positions and
made nine pairs of distinct original labels identical. Examples:
REST API / Rest Api, HTML / Html, PostgreSQL / Postgresql and
iOS App / IoS App. All 24 positions pass with verbatim delivery.
An independent pairwise oracle agrees on 500 seeded rosters. Repeated
occurrences of an already-identical label are not reported
as distinct-label collisions. This shows a possible loss of identity
before storage, not a claim about the database's deduplication policy.

For an imported tag list whose literal names and order have already
been approved, prepare a JSON file such as:

```json
{"approved":["REST API","Rest Api"],"delivered":["Rest Api","Rest Api"]}
```

```sh
node tag_case_receipt.mjs tags.json
```

The no-dependency reader returns 0 for exact matches, 1 for an
observable mismatch, and 2 for unavailable/invalid input. It
reports changed positions and groups of distinct approved labels
that were delivered identically. A length mismatch is reported
without guessing correspondences. Explicitly approved
normalization belongs in the approved roster instead. Text is
not rewritten, and no existing tags are edited or merged.

The limited contract is positional correspondence between two
ordered string arrays, not an unordered set, automatic alias
matching or a full Linkwarden import check. Use actual captured
handoff inputs and outputs; do not infer them from database counts.

[Actual capture](tag-case-observed.json). Reproduce the source
check and 24-label experiment with Node 24:

```sh
curl -fsSL https://raw.githubusercontent.com/linkwarden/linkwarden/8691bf1b45dd0b3e4e1f1944b6876e75b06995a7/packages/lib/utils.ts -o utils.ts
curl -fsSL https://raw.githubusercontent.com/linkwarden/linkwarden/8691bf1b45dd0b3e4e1f1944b6876e75b06995a7/apps/worker/lib/autoTagLink.ts -o autoTagLink.ts
node tag_case_native.mjs utils.ts autoTagLink.ts
node --test tag-case-receipt.test.mjs
```

The replay rejects mismatched upstream source hashes and extracts
only the pinned pure string helper and the known mapping.
