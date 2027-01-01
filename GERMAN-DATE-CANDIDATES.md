# Review explicit German dates in OCR text

[Paperless-ngx #15254](https://github.com/paperless-ngx/paperless-ngx/issues/15254)
reports dates such as `31. Okt. 2026` being missed despite correct OCR.
We extracted the exact DATE_REGEX from v3.6.3 (source Git blob
`07a9e24f0fdc27c2a8fccabf16f00c4283cf93e0`) via Python AST.
Using actual regex 2026.9.10 and dateparser 1.5.1 and pinned dependencies,
we passed each regex match to dateparser with the reported DMY,
German/English and Europe/Berlin settings. No full Paperless server,
OCR or document ingestion was run; filtering need not be applied
because every expected fixture is a valid past date at experiment time.

48 invented German dates cover each of 12 month abbreviations,
with/without trailing dot and ordinary/nonbreaking space.
The original regex/dateparser path yielded the expected date in
12/48 cases; 36 omitted dates. An independent narrowly scoped German
candidate scanner returned all 48 original source spans and exact
calendar dates. No invoice date was inferred or metadata changed.

```sh
python -S -B german_date_candidates.py extracted-text.txt
python -S -B -m unittest test_german_date_candidates
```

A candidate has zero-based Unicode codepoint start/end offsets
into the original UTF-8 document text, including existing CRLF.
Invalid named-month calendar dates are reported, not silently
normalized. Results are candidates for human review; multiple dates
(invoices, due dates, delivery dates) are not treated as interchangeable.
The bounded tool intentionally does not do OCR, normalize source
text, infer partial years or support arbitrary language calendars.

[Native comparison captures](german-date-observed.json).
Native replay requires a source file with the verified blob and
`dateparser==1.5.1 regex==2026.9.10 python-dateutil==2.9.0.post0
pytz==2025.2 tzlocal==5.3.1 six==1.17.0`.
`python german_date_native.py /path/to/regex_parser.py`.
