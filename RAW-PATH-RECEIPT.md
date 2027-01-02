# Filename handoff without Unicode replacement

[fd #2266](https://github.com/sharkdp/fd/issues/2266) reports invalid
UTF-8 names being changed during color output. On Linux we tested the
checksum-verified release 10.5.1, not the issue's unreleased master.
Four invented directories contain 16 paths in total, including raw
invalid bytes, genuine UTF-8 replacement characters, nested folders,
newlines, and different Unicode normalization forms.

| Native fd 10.5.1 mode, all NUL-terminated | Exact rosters | Paths emitted |
|---|---:|---:|
| `--color=never -0` | 4/4 | 16 |
| `--color=never -0 --format '{}'` | 1/4 | 16 |
| `--color=always -0` (diagnostic removal of SGR only) | 1/4 | 16 |

Both lossy modes miss six original path identities. The row count is
unchanged. In one four-path roster every emitted path exists, but three
distinct invalid-byte names collide with the genuine replacement
character in another file's name. This is why existence and count
alone cannot accept a delivery. Do not generalize the format finding
to the later master version. Diagnostic color stripping here is only
valid for controlled names without ESC; never strip ANSI from arbitrary
filename bytes. Prefer raw no-color NUL output as bytes.

## Independent byte roster receipt

The approved roster consists of unique canonical hex strings for
explicit POSIX relative paths with `./` prefix. The actual output is
NUL-terminated bytes; no decoding to Unicode, path opening, traversal,
renaming or modification. Counts are compared as a multiset and
missing/extra/duplicate records are printed as hex. This accepts
byte-path identity on POSIX, not Windows invalid-name compatibility.

```sh
python -S -B raw_path_receipt.py raw-path-demo/plan.json raw-path-demo/raw.nul --plan-sha256 fc4decc65c72b30c581864a2b85a2fe7a3986383d89a80596f367182690bfc45
python -S -B raw_path_receipt.py raw-path-demo/plan.json raw-path-demo/format.nul --plan-sha256 fc4decc65c72b30c581864a2b85a2fe7a3986383d89a80596f367182690bfc45
```

The included NUL fixtures contain the sorted path byte records from
the actual capture, with order deliberately not part of the contract.
First exits 0, second 1; malformed inputs/pins exit 2. Three new
tests plus existing literal-filename checks; native capture repeat
is byte-compared by CI. No protected or real user file access.
