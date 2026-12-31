# Exact edit delivery receipt

A text editor may lose carriage returns, Unicode bytes, or other significant
content while returning successfully. This read-only checker validates the
**delivered artifact** against a hash-pinned source and independently approved
list of byte replacements. It never runs edits, rewrites inputs, or publishes
files. It hashes and compares the approved prefix/replacement/suffix segments
without assembling a replacement file, reports a first differing byte offset
and hashes, and rejects ambiguous/overlapping ranges or stale source pins.

Plan JSON:
```json
{"source_sha256":"<64 lowercase hexadecimal digits>","edits":[{"start":0,"end":1,"replacement_hex":"42"}]}
```
Ranges are zero-based, half-open source-byte intervals. The caller approves
them independently of the received artifact; the plan's own exact SHA-256
must be provided separately. At most 4 MiB each for source, candidate, plan and
expected output, and at most 64 ordered edits.

```sh
python -S -B byte_edit_receipt.py source.txt received.txt plan.json --require-plan-sha256 APPROVED_SHA256
```
Exit 0: exact match; 1: different; 2: unavailable/invalid evidence.

[OpenAI Agents SDK issue #7162](https://github.com/openai/openai-agents-python/issues/7162)
reports literal CR preservation; reporter and another contributor have a
candidate already. The separate local-only acceptance experiment uses the
official v0.30.0 standalone `apply_diff.py` with verified Git blob ID, not
an installed SDK or live API. In 32 synthetic uniquely targeted ordinary text
edits, 8 native results match the independently approved exact bytes and 24
differ; all 32 independent controls match. Nothing is written by the checker.
This is an acceptance measurement, not a proposed patch for the SDK.
