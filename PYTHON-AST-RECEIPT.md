# Structural review for Python source round trips

[CPython #165331](https://github.com/python/cpython/issues/165331)
reports that `ast.unparse` can change a tuple-valued single
`with` item into multiple context items. The issue already has
an upstream PR; this is an independent non-executing review tool.

Python 3.12.16 and 3.13.5 each parsed and unparsed 40 invented source
cases (20 ordinary with statements and the same forms in async
functions). Both actual runtimes showed 8 structural differences
per 40 cases, including some one-element tuple forms where only
checking the count of with items would miss the change. The check
compared the complete AST structure and agreed with independent
`ast.dump` equality in all 80 observations. These are syntax tests,
not runtime tests: tuple context expressions are intentionally never
executed and may be semantically invalid at runtime.

```sh
python -S -B python_ast_receipt.py original.py transformed.py
```

The receipt requires two explicit bounded UTF-8 source files and the
same Python runtime for parsing both. It compares node types, field
values and ordered lists, including type comments. Source position
attributes are ignored, except fields that are themselves part of
the AST schema (e.g. TypeIgnore lineno). It reports hashes,
difference count and up to 20 structural paths without printing the
original code or literal values. It does not execute either file,
interpret instructions in source comments, or assert that structural
equality proves runtime equivalence in arbitrary environments.
Syntax errors and unsupported inputs fail the review explicitly.

[Python 3.12 captures](python-ast-312-observed.json) ·
[Python 3.13 captures](python-ast-313-observed.json).
Replay with each runtime using `python python_ast_native.py`.

## Real standard-library source trial

The synthetic counterexample is not evidence that ordinary Python
source frequently changes. A separate explicitly enumerated roster
of 36 standard-library module names was inspected on each local
runtime without importing or executing the modules. 35 Python source
modules were available per runtime; `math` is an extension and was
unavailable. Actual parsed source totals:

| Runtime | Available files | Source bytes | AST nodes | Mismatches |
| --- | ---: | ---: | ---: | ---: |
| 3.12.16 | 35 | 1,223,720 | 133,141 | 0 |
| 3.13.5 | 35 | 1,223,554 | 133,012 | 0 |

This is a useful negative control: the checker detected the 16
designed structural changes but did not flag any of these 70 actual
module round trips. The source sets are bounded and not random; no
general failure rate is estimated. Captures retain only module names,
source SHA-256, counts and structural outcomes rather than source
text. Local installation differences may change hashes or node
counts; the native replay checks consistency against ast.dump and
does not require identical files to these local installations.
Run `python python_ast_stdlib_study.py`.

[3.12 source study](python-ast-stdlib-312.json) ·
[3.13 source study](python-ast-stdlib-313.json).
CI uses Ubuntu 24.04 because the pinned 3.13.5 binary is not
available in the official setup-python manifest for Ubuntu 26.04.

For an install-free batch of pinned source pairs, use [AST Batch](AST-BATCH-QUICKSTART.md).
