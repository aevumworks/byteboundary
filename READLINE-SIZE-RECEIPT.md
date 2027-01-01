# Text read mocks should honor the actual call boundary

[CPython #165314](https://github.com/python/cpython/issues/165314)
reports that unittest.mock_open.readline(size) can yield a whole line.
An upstream patch already exists, so this is a separate non-invasive
test-evidence checker.

Python 3.12.16 and 3.13.5 each executed 30 invented traffic-free text
traces (six sources and five ordered read/readline patterns). Actual
files opened with explicit UTF-8/newline LF and real io.StringIO
matched the independent literal cursor oracle on all 114 calls per
runtime. mock_open differed in 13/30 traces, 42/114 calls per runtime.
Partial lines, zero-length requests, Unicode codepoints, CRLF and
EOF are included. Actual fixture bytes were unchanged by reading.

```sh
python -S -B readline_size_receipt.py source.txt observed-trace.json
```

The trace is a JSON object with ordered `calls`, each
`{"operation":"readline","size":2}` or `read` with size -1 or
a bounded nonnegative integer, and an equally long `observed` list
of actual text returns. The independent source is UTF-8 as stored;
newline LF means CRLF is retained in returned text. The receipt
returns mismatching call indices and sizes, without reprinting text.
It does not implement arbitrary seeks, universal-newline translation,
write mode, byte streams or test execution; use actual file handles
where these guarantees matter.

[3.12 native captures](readline-size-312-observed.json) ·
[3.13 native captures](readline-size-313-observed.json).
Replay with pinned runtime `python readline_size_native.py`.
