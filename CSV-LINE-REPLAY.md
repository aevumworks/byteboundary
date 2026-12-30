# Correct UTF-8 is not enough for correct CSV fields

A valid text decoder may still feed the CSV parser the wrong line
source. The [Python csv reader documentation](https://docs.python.org/3/library/csv.html#csv.reader)
specifies a line iterable and recommends disabling newline translation
when opening a CSV file. The distinction matters for multiline fields
and Unicode characters interpreted differently by generic splitting.

## Native CPython 3.12.16 experiment

The authored 68-byte UTF-8 input contains a header, four data records,
a quoted CRLF inside Chinese/English text, an escaped quote and comma,
and unquoted U+2028 and U+0085 inside two ordinary fields. The independently
declared expected result is five rows and ten unchanged fields.

For every 2,211 possible two-cut layout with three nonempty byte chunks,
actual `TextIOWrapper(BufferedReader(RawIOBase), encoding="utf-8", newline="")`
feeding `csv.reader(strict=True)` matches those expected fields exactly.
This includes cuts inside multibyte characters and CRLF.

Apply four different text-line policies to the identical fully decoded
input, then feed the actual CPython CSV parser:

| Input line source | Parsed rows (including header) | Field shape matches | Exact fields match |
| --- | ---: | --- | --- |
| Preserve physical line endings | 5 | Yes | Yes |
| Universal-newline translation | 5 | Yes | No — one CRLF inside a field becomes LF |
| Python splitlines() | 7 | No | No |
| splitlines(keepends=True) | 7 | No | No |
| split on LF only | 6 | No | No |

Generic Unicode line splitting treats U+2028/U+0085 as separators even
though the CSV grammar in this fixture preserves them as field text.
Splitting on LF also retains only the CR inside the quoted CRLF, and
adds a final empty row when the file terminates with LF. Deliberate
newline normalization can be appropriate; it is not exact text
preservation. This reproduces documented library semantics, not an
upstream defect.

## Compare a file under different policies

```sh
python csv_boundary_audit.py example.csv
python -m unittest test_csv_boundary_audit -v
```

The command is a local diagnostic on strict UTF-8 up to 2 MiB,
using the standard comma/quote CSV dialect and Python's parser
field-size limit. The reference preserves newline characters and
treats a UTF-8 BOM as literal text. It outputs only row/field counts,
parse success, shape equality and changed-cell counts when rows align
by index; it does not emit original field values. Exit 0 means all four
tested policies agree with the reference on this file, exit 1 means at
least one differs (not that the original CSV is invalid), and exit 2
means the comparison could not be made. It does not establish schema,
identities, numeric types or content correctness.

### One alternate policy at a time

The comparison retains the native reference but streams each alternate
parser to completion. It constructs only one alternate line source at
a time and never retains an entire second parsed table. A late parser
error still returns `parsed: false`, even if earlier rows differed.
Different-cell counts remain available only when the complete row shapes
match.

Local Python 3.12 calibration with the same full reports:

| Input | Median before / after (s) | Peak extra Python allocation, before / after |
| --- | ---: | ---: |
| 80,000 quoted CRLF data rows | 0.617 / 0.193 | 58,758,468 / 19,668,955 bytes |
| 30,000 repeated mixed Unicode / quoted-newline groups | 0.464 / 0.366 | 88,374,305 / 27,808,063 bytes |

These are local synthetic measurements, not a universal performance
guarantee. The 389 materialized native-parser oracle comparisons
exercise CR/LF/CRLF records, quoted multiline and Unicode line separators,
empty and escaped fields, and missing terminal newlines. The reference
and a single alternate line source can still require memory proportional
to the capped input.
