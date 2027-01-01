# AST Batch: compare an approved roster of Python refactor outputs

A syntax check can pass even when a source rewrite changes its
abstract syntax tree. For a deliberately syntax-preserving edit
(formatting, serialization or round-trip conversion), run this
self-contained read-only review before accepting a delivered batch.

[Download ast-batch.pyz](examples/ast-batch/ast-batch.pyz).
No install; Python 3.10+ is sufficient. No network call, no source
execution, no AI API, no automatic edits.

```sh
python ast-batch.pyz --demo
```

The invented demonstration returns one match, one structural change
and one missing file, so its expected exit is 1.

For actual files, make an approved manifest next to the files.
Each row has an explicit pair ID, relative original/delivered child
paths and the original SHA-256 (computed independently before
the transformation). Example schema:

```json
[
  {"id":"module-a", "original":"before/a.py", "delivered":"after/a.py",
   "original_sha256":"<replace with actual 64 lowercase hex digits>"}
]
```

```sh
python ast-batch.pyz plan.json
```

Exit 0 means every declared pair preserves the approved AST; 1
means at least one structural change, changed original, missing file,
unavailable evidence or byte budget issue. Invalid manifests return 2.
Path names may include spaces and Unicode. The receipt exposes
file hashes, structural paths and types rather than source text.
It reviews up to 100 explicitly named pairs and 16 MB aggregate
source bytes. Distinct child paths only; no symlinks, directory
enumeration or inferred identities. Use trusted local manifests and
files; this is not a sandbox for hostile concurrent filesystem access.

Structural equality is not runtime equivalence and this tool is
inappropriate for transformations intentionally changing the AST.
It checks declared pairs, not an unlisted project roster.
See the [80 synthetic and 70 actual module comparisons](PYTHON-AST-RECEIPT.md).
The download is deterministic source-only ZIP_STORED,
SHA-256 `529ff54e9d3e032077ee8d908ab8301c5884a039dedfb0c82d087ad677622005`.
Build with `python build_ast_batch.py out.pyz`.
