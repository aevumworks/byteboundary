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
