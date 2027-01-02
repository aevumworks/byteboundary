# Inline code spacing, measured from actual PDF glyphs

[Pandoc #12309](https://github.com/jgm/pandoc/issues/12309) reports repeated spaces
lost in highlighted inline code nested inside LaTeX arguments. Both native
Pandoc 3.1.11.1 and 3.15, with XeTeX from TeX Live 2025 and DejaVu Sans Mono,
produced 16 invented code rows. On each version six rows lost the requested
relative inter-glyph spacing: emphasized and linked highlighted code with
2, 4 or 8 spaces all had the same A-to-B distance as one space.
Bare highlighted code and unhighlighted emphasized code retained the
relative spacing. The measured distances are from PyMuPDF 1.26.6 glyph
origins, not synthesized text extraction spaces.

Reproduce on a machine with Pandoc, XeLaTeX, the named font and PyMuPDF:

```sh
python -S -B inline_code_spacing.py --fixture > fixture.md
pandoc fixture.md --pdf-engine=xelatex -V 'monofont=DejaVu Sans Mono' -o fixture.pdf
python -B inline_code_spacing.py fixture.pdf
```

The command returns 0 when the prescribed relative spacing matches, 1 for
mismatch, 2 for unavailable/invalid fixture. It measures actual letter origins,
including when the reader splits widely separated glyphs into separate lines.
It calibrates against each context's one-space reference, so it is a targeted
relative-spacing acceptance test, not proof of absolute font metrics, arbitrary
document fidelity, line wrapping, or every glyph. The expected roster is exactly
16 A/B pairs ordered by page and baseline. The fixture contains no user data.

The two local result files `inline-code-spacing-pandoc-3111.json` and
`inline-code-spacing-pandoc-315.json` record normalized glyph distances.
The independent core checks run without a PDF reader:

```sh
python -S -B -m unittest test_inline_code_spacing
```

On these same two local versions the explicit `--no-highlight` workaround
passed all 16 relative-spacing probes per version:

```sh
pandoc fixture.md --no-highlight --pdf-engine=xelatex -V 'monofont=DejaVu Sans Mono' -o safe.pdf
python -B inline_code_spacing.py safe.pdf
```

This intentionally removes syntax highlighting; it is not a patch preserving
the original formatting. The two `inline-code-spacing-safe*.json` files record
the actual workaround results.

## Keep highlighting outside the affected contexts

For the tested LaTeX-only emphasis and link cases, the opt-in Lua filter
removes inline code classes only inside Emph or Link nodes. It leaves bare
highlighted code, strong-only code, standalone code blocks and HTML output
unchanged in the actual two-version scope probes. On both versions all 16
relative-spacing rows passed in actual XeLaTeX PDFs (32 total). This is a
selective workaround, not upstream syntax-highlighting repair: all classes
on code in the targeted nesting are dropped, including custom code classes.
It does not promise preservation of arbitrary LaTeX attributes or other command
argument contexts. Use only when that styling tradeoff is acceptable.

```sh
pandoc fixture.md --lua-filter=inline_code_nested_latex.lua --pdf-engine=xelatex -V 'monofont=DejaVu Sans Mono' -o selective.pdf
python -B inline_code_nested_native.py --pandoc pandoc --pdf selective.pdf
```

The two `inline-code-selective-*.json` capture exact native scope checks
and measured relative glyph spacing.
