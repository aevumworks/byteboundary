# A no-match search can be an incomplete selection

The same file selection string has different meanings in ripgrep, Git
grep and GNU grep. A coding assistant that substitutes one backend for
another may silently omit legitimate source files. This is an ordinary
local search completeness concern. [Gemini CLI #31185](https://github.com/google-gemini/gemini-cli/issues/31185)
motivates the comparison; this experiment does not execute Gemini CLI or
claim to reproduce its fallback implementation.

A six-file synthetic checkout (five literal hits, one non-hit, including
a Chinese name with a space) has explicitly approved file sets for four
patterns. Native ripgrep 15.2.0, Git 2.56.1 and GNU grep 3.11 run twelve
searches. All four ripgrep captures match the declared scope; Git matches
two and GNU grep one. The brace pattern finds no matches in the latter
two native tools, despite five expected matches. This is a known
difference in selector languages, not a claim that the tools are broken.

```sh
python -S -B literal_file_roster_replay.py
python -O -S -B -m unittest test_literal_file_roster
python -S -B literal_file_roster.py plan.json observed.json --require-plan-sha256 APPROVED_PLAN_SHA256
```

The dependency-free receiving check uses an independently approved JSON
plan with a single-line case-sensitive `literal`, exact `selected` path
labels and a `texts` map (embedded trusted text keyed by path). The
observed JSON is a list of matched path labels. It reports missing and
extra hits without showing text and refuses ambiguous path labels or a
selected file missing from the plan. No filesystem path from evidence is
opened: paths are labels only. It does not implement a glob language,
inspect arbitrary repositories, prove non-hit files were traversed,
compare line positions, or infer permissions. Exit 0 = exact match set,
1 = disagreement, 2 = invalid input. [Recorded native comparisons](observed-literal-file-roster.json).
