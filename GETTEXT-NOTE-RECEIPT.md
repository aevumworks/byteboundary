# Gettext extracted translator-note receipt

Localization tooling can preserve every message ID while dropping the
translator's context or associating it with a different message. Notes
may contain terminology, case, formatting or product-specific instructions.
A successful catalog export is not evidence that those notes survived.

[Jinja issue #2288](https://github.com/pallets/jinja/issues/2288) reports
that the Jinja Babel extractor removes the translator tag even when
Babel's strip-comment option is disabled. Independent synthetic tests
used Jinja 3.1.5/Babel 2.17.0 and Jinja 3.1.6/Babel 2.19.0. Each pair
executed 16 actual extraction-to-PO-to-parser cases (four Unicode notes,
two extractors, two policies). Four cases per pair lost the requested
tag; all were Jinja with stripping disabled. Both Python policies and
Jinja's explicit strip policy matched.

## Apply to a trusted local PO catalog

Prepare an independently approved JSON list keyed by message ID and
explicit context. For example:

```json
[{"ids":["Open"],"context":"verb","auto_comments":["Translators: command"]},
 {"ids":["Open"],"context":"adjective","auto_comments":["Translators: state"]}]
```

```sh
python gettext_note_receipt.py approved.json delivered.po --require-approved-sha256 APPROVED_FILE_HASH
```

The receipt requires exact context, singular ID or singular/plural ID
pair, and ordered extracted-comment text. It reports missing and extra
messages, plus changed note lists. PO translator-authored comments
are not treated as extracted notes. No normalization, translation or
automatic tag rewriting occurs. A message can have an empty note list.

Exit 0 = match, 1 = different, 2 = unavailable or outside scope.
The result covers Babel's parsed active catalog, not duplicate raw PO
entries, obsolete entries, headers, translation strings or syntax of
arbitrary catalog implementations. Inputs are trusted local files at
most 4 MiB, 10,000 messages; these limits are not a security sandbox.

Seven actual CLI controls per version verify exact, lost tag, swapped
context, misplaced comment type, wrong approval pin, missing message and reordered plural notes.
Input bytes remain unchanged.

## Reproduce

```sh
python -S -B -m unittest test_gettext_note_receipt
python -B gettext_note_replay.py
```

The archived version-specific results are cross-checked by native CI.
