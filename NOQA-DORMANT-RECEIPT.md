# Preserve dormant suppression comments before accepting an autofix

[Ruff #32373](https://github.com/astral-sh/ruff/issues/32373)
reports an existing inline suppression being removed after the code
is temporarily commented out. Actual public Ruff 0.4.2 and 0.17.8
stdin autofix tests on eight invented snippets each, with/without
RUF100: 32 invocations, eight cleanup cases remove explicitly
protected nested dormant directives. All eight without cleanup
and all other controls preserve the selected comments (24 accepted).
This is a scoped acceptance policy, not a judgment that every
RUF100 diagnostic is incorrect. No original file was edited.

The standard-library receipt tokenizes Python and protects exact
full-line comment tokens containing a nested # noqa directive with a
caller-selected code. It does not infer whether a comment really
contains code, protect ordinary inline active directives, or recognize
a directive-looking string literal as a comment. Exact protected token
multiset counts must survive; other edits and comment positions are
not evaluated. The source is independently hashed before acceptance.
If an intentional change removes a protected directive, use a new
approved source policy rather than overriding a mismatch.

```sh
python -S -B noqa_dormant_receipt.py original.py candidate.py --source-sha256 APPROVED_HASH --code F401 --code BLE001
```

Exit 0 protected comments retained, 1 missing or changed protected
token, 2 invalid or unavailable input. Only token digests and counts
are emitted. Three offline tests and two pinned native captures.
