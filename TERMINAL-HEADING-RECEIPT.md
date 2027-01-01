# Terminal heading display width for plain CJK titles

[pytest #15838](https://github.com/pytest-dev/pytest/issues/15838) reports failure headings overflowing the terminal with Chinese test names. Actual pytest 8.4.2 and 9.2.0 on Linux executed six isolated failing-test sessions per version: three explicit column widths (60, 80, 120) and color off/on. Each produced five headings (ASCII, Chinese, Japanese, Korean, mixed). All six ASCII headings per version fit; all 24 headings containing wide characters overflow, by 1–4 columns. The independent wcwidth 0.2.14 check agreed with the restricted Unicode-cell witness for every heading. All 60 independently fitted separator controls are exactly the specified width. This is not a claim about the actual Windows terminal or arbitrary grapheme shaping.

Measure a single captured underscore separator with its explicit title:

```sh
python -S -B terminal_heading_receipt.py heading.txt --title test_订单状态 --columns 80
```

Exit 0 fits, 1 exceeds, 2 unavailable. The reader accepts single printable ASCII and unambiguous narrow/wide Unicode letters/numbers and strips bounded SGR color escapes; other controls, ambiguously wide characters, combining marks, and emoji are unavailable. It does not interpret cursor movement or infer a terminal's actual Unicode settings.

Produce an exact-width plain replacement without changing pytest or rewriting logs:

```sh
python -S -B terminal_heading_receipt.py --fit --title test_订单状态 --columns 80
```

If the title itself cannot fit with separators, no output is generated. Re-run native checks in a separate environment with pytest and wcwidth.

```sh
python -S -B -m unittest test_terminal_heading_receipt
python -B terminal_heading_native.py
```
