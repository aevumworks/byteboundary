# Exact literal filename search can disagree with smart case

[fd #2280](https://github.com/sharkdp/fd/issues/2280) reports that
Unicode titlecase letters are treated as lowercase by smart-case
detection. For a workflow choosing exact literal names, a plausible
list of matches may therefore include other case variants.

Actual official fd 10.5.1 Linux binary, all 31 Unicode Titlecase_Letter
characters enumerated by Python 3.12's Unicode 15 database. Each
synthetic directory contained explicitly declared title/lower/upper
variants (deduplicated). All 31 default fixed-string queries returned
unexpected variants; all 31 explicit case-sensitive queries matched
the exact independent roster. [Actual results](literal-filename-observed.json).
This is selected literal search evidence, not a proposed general
smart-case rule change.

For an independently approved UTF-8 basename-fragment search on an
explicit file roster:

```json
{"literal":"ǅ","paths":["./Ǆ.txt","./ǅ.txt","./ǆ.txt"]}
```

```sh
fd --color never --type f --print0 --fixed-strings --case-sensitive 'ǅ' . > actual.paths
python -S -B literal_filename_receipt.py approved.json actual.paths --plan-sha256 APPROVED_DIGEST
```

The read-only receipt compares the actual NUL-delimited path roster
against exact codepoint substring matching on the basename, not a
normalized or case-folded form. Exit 0 matches, 1 differs, 2 unavailable.
It does not enumerate files, validate regex semantics, follow links,
or prove the approved roster covers the whole directory. Requires
unique UTF-8 relative paths with ./ prefix, 1 MiB input budget and
at most 4,096 approved paths. No files are edited.

```sh
python -S -B -m unittest test_literal_filename_receipt
python -B literal_filename_native.py /path/to/fd
```
