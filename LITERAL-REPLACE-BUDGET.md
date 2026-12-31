# Literal replacement count acceptance

[pandas #73397](https://github.com/pandas-dev/pandas/issues/73397)
highlights a discrepancy between zero allowed replacements and unlimited
replacement in case-insensitive literal mode. The reporter has expressed
interest in fixing the issue. This is an independent ordinary-data
acceptance study, not an upstream patch.

For nonempty ASCII patterns, seven synthetic inputs (including null),
six patterns, four budgets (-1, 0, 1, 2), two case choices, and three
pandas dtypes give 144 actual calls / 1,008 row results per version.

| Version | Calls | Differing calls | Differing row results |
| --- | ---: | ---: | ---: |
| pandas 2.2.3 | 144 | 15 | 33 |
| pandas 3.1.2 | 144 | 15 | 33 |

All discrepancies occurred at count 0 and case=False, across object,
string[python], and string[pyarrow]. Every other tested combination matched
the explicit reference. No input files or model data were used.
The reference uses non-overlapping ASCII literal search, applies count
0 as no edits, and preserves nulls. Empty patterns and non-ASCII case
folding semantics are outside the supported contract.

`python -S -B -m unittest test_literal_replace_budget` validates the
captured row details using a separate literal scanner that does not use
regular expressions. To repeat native observations with pandas, numpy
and pyarrow installed, run `python -B pandas_literal_budget_replay.py`.

## Accept an actual batch file

Prepare a reviewed UTF-8 JSON edit plan containing the source rows.
For example, a zero-edit control:

```json
{"pattern":"a","replacement":"X","count":0,"case":false,"rows":[{"id":"1","text":"AaAa"},{"id":"2","text":null}]}
```

The producer's recorded results are a separate JSON array:
`[{"id":"1","text":"AaAa"},{"id":"2","text":null}]`.

Compute the approved plan SHA-256 before handing it to the producer.
Use the reviewed hash, not a hash taken from the candidate run:

```sh
python -B literal_replace_file_review.py plan.json observed.json --source-sha256 EXPECTED_SHA256
```

Exit 0 means all explicitly ordered rows match the independent literal
policy, 1 means a difference and 2 means unavailable (wrong pin,
unsupported plan, invalid/duplicate rows, or missing file). Missing and
extra positions, text discrepancies and relative row order are separate.
The receipt does not expose text or row IDs. It reads at most 4 MiB per
file and accepts at most 4 MiB of expected ASCII text; it never writes
either input. A digest is not authentication and may itself be sensitive.

Scope: nonempty ASCII pattern, ASCII source/replacement, nullable
strings, integer budget -1 or nonnegative; case is explicit. A candidate
with different Unicode text is a discrepancy; this does not implement
Unicode case-folding rules or regex replacement.

`python -S -B -m unittest test_literal_replace_file_review` runs static
file controls, including finite budget, no-op, row order, null versus
empty, missing/extra/duplicate and invalid plans. In two native pandas
versions, `python -B pandas_literal_file_trials.py` produced 288 actual
source/output file pairs, with 258 accepted and 30 differing; receipt
positions matched the separate reference in every case. The tool accepts
the observed capture, not the authenticity of the external producer.
