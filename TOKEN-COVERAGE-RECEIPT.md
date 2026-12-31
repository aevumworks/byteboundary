# Tokenizer coverage receipt: byte identity versus regex coverage

Educational tokenizer examples can lose parts of an otherwise fully covered
string when a regular expression contains capturing groups. The source
coverage and exact decoded bytes are separate checks; token counts or a
training success do not prove that a tokenizer preserved its input.

This offline experiment builds a **local synthetic vocabulary**, including
all 256 individual bytes and six small merges. No hosted model, API, production
tokenizer vocabulary, or private data is used. Motivation:
[OpenAI tiktoken #687](https://github.com/openai/tiktoken/issues/687).

Six complete-coverage patterns × sixteen synthetic strings, including
whitespace, Chinese, Hebrew/RTL text, combining marks and emoji,
were evaluated on released tiktoken 0.13.0 and 0.14.0 with regex 2026.12.32.
Each version yielded the same results:

| Route | Exact | Wrong bytes without error | Raised error |
|---|---:|---:|---:|
| Educational encode | 46 | 35 | 15 |
| Native Encoding.encode_ordinary | 96 | 0 | 0 |
| Explicit per-full-match educational BPE | 96 | 0 | 0 |

The full-match control checks exact source coverage with independently
supplied character spans, and byte identity after decoding. On the training
sample, the nested-single pattern learned the same ranks as the noncapturing
control but still lost bytes on seven encoding inputs. Other capture patterns
changed the training ranks or raised exceptions. Successful training is not
sufficient evidence of extraction correctness.

Run `python -S -B -m unittest test_token_coverage_receipt` for the independent
receipt tests, or install a pinned tiktoken version plus regex 2026.12.32 in an
isolated environment and run `python -B tiktoken_coverage_replay.py`.
The two observed JSON files record exact experimental totals.

The receipt uses Python character offsets (not byte or grapheme offsets) and
rejects malformed, overlapping, out-of-order and zero-width spans. It reports
gaps and byte differences independently. It does not certify token IDs,
token counts, tokenizer compatibility or training quality on arbitrary data.

The returned report includes lengths and SHA-256 digests; it is not anonymized.
Share synthetic reports rather than receipts of sensitive text.
