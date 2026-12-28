# Check the decoded instruction text, not just the saved bytes

[Gemini CLI issue #31067](https://github.com/google-gemini/gemini-cli/issues/31067)
documents UTF-16 Markdown loaded as UTF-8 in the memory discovery and
import paths. Windows PowerShell's older text defaults are one way to
encounter this. Replacing the plain read with a BOM-aware reader helps,
but a BOM-aware permissive decoder is not a malformed-text rejection policy.

An actual pinned helper replay uses the Google Gemini CLI source at
[65067659](https://github.com/google-gemini/gemini-cli/tree/65067659da4db7a7f354379b7aa118b3cf2b749a).
It checks three exact upstream UTF-8 read sites, then executes the native
Node read and the actual extracted readFileWithEncoding function including
its original buffer/identity and BOM helpers on nineteen invented files.
No full CLI run, API request, real agent instruction file, or Windows
machine is involved.

Of ten well-formed policy-approved cases, the plain UTF-8 read preserves
three and the BOM-aware helper preserves all ten. Nine malformed or
policy-rejected cases can return text from the helper: partial UTF-16/32
units, invalid Unicode, unsupported legacy bytes or literal NUL. The new
strict policy accepts all ten positive cases and refuses all nine negatives.
A legitimately encoded U+FFFD is preserved; it is not rejected just
because a malformed decoder can also generate that character. One initial
BOM is stripped, a subsequent literal U+FEFF and CRLF are unchanged.

```sh
node instruction-text-receipt.mjs AGENTS.md
node instruction-text-receipt.mjs AGENTS.md --require-text-sha256 APPROVED_UTF8_DIGEST
```

The local read-only command accepts UTF-8 (with or without initial BOM),
and UTF-16/32 with an explicit initial BOM. It uses strict scalar decoding,
rejects NUL under this narrow instruction-file policy, and returns raw
and decoded UTF-8 digests without printing the text. Optional
`--require-raw-sha256` and `--require-text-sha256` compare independently
approved digest values. Exit 0 means this bounded exact read passes the
selected policy; 2 means unavailable, invalid or pin mismatch. It cannot
infer a BOMless legacy encoding, prove application use of the same bytes,
or identify every mislabelled file. A BOMless byte sequence which happens
to be valid UTF-8 can be ambiguous; use the independent text pin when
known. It does not normalize text, parse imports, execute instructions or
write files. Inputs are limited to 8 MiB and should be settled.

See [normalized native fixture observations](observed-gemini-instruction-encoding.json).
This is independent verification, not an upstream patch or a claim of
changed Gemini CLI behavior.
