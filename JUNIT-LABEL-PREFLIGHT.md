# JUnit XML 1.0 label preflight

A green test process can deliver a report that fails XML parsing. [pytest #15880](https://github.com/pytest-dev/pytest/issues/15880) reports raw disallowed characters in the suite name and classname prefix. This local study uses actual pytest 8.4.2 and 9.2.0, xunit1 and xunit2 families, the two metadata fields, seven invented labels (ASCII, Chinese, XML punctuation, tab, ESC, BEL, U+FFFE) and three explicit escaped-label controls. Each version ran 40 one-test sessions; all exit 0. The 12 labels with invalid XML characters produced unparseable reports per version, whereas all 16 original valid labels and 12 escaped controls parsed and preserved the expected literal metadata.

For an explicitly supplied JSON list of suite names and/or class-name prefixes, check XML 1.0 character admission before running an expensive CI task:

```sh
python -S -B junit_label_preflight.py labels.json
```

The default report includes only label indices, invalid codepoint positions and legal XML whitespace counts, with no text content. Exit 0 all labels have valid characters, 1 invalid character found, 2 unavailable. This is not a complete XML serializer or proof of test execution; the serializer still needs to escape attribute syntax and whitespace correctly. Request optional literal substitutions explicitly:

```sh
python -S -B junit_label_preflight.py labels.json --suggest
```

This produces visible #xNN substitutions only if no distinct original labels would collide. The supplied file is never changed. Literal #x text is not decoded or assumed to be an encoding. A collision suppresses suggestions instead of merging identities. Re-obtain approval for any new labels. Native replay in an isolated pytest environment: `python -B junit_label_native.py`; focused standard-library tests: `python -S -B -m unittest test_junit_label_preflight`.
