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
