# Passing an interpreter is not the same as passing the launcher

A text file with a UTF-8 BOM, CRLF first line, or missing terminating
newline can be delivered with an unexpected launcher byte sequence.
The content may still work when passed to the interpreter explicitly.
This is distinct from testing the application itself. A current
[Gemini CLI evaluation-report startup report](https://github.com/google-gemini/gemini-cli/issues/31151)
is an example of why the first source bytes matter; this experiment
does not execute Gemini or reproduce its TypeScript toolchain.

In 16 real, local Linux launches of eight invented files containing
only a fixed print statement, with Node 24.24.0 and Python 3.12.16:

| Source prefix | Node explicit | Python explicit | Direct Linux launch (both) |
|---|---|---|---|
| No BOM, LF | Pass | Pass | Pass |
| No BOM, CRLF | Pass | Pass | Fail |
| BOM, LF | Fail | Pass | Exec format error |
| BOM, CRLF | Fail | Pass | Exec format error |

Only 2 of 8 direct launches succeeded; 6 explicit interpreter
invocations succeeded. The exact source-byte receipt classifies all
eight direct-launch outcomes for these fixtures. These results are
about an independently chosen simple launcher contract, not a
general-purpose interpreter correctness test.

```sh
python -S -B launcher_text_receipt.py your-launcher.js --runtime node
python -S -B launcher_text_receipt.py your-launcher.py --runtime python3
```

The receiver never executes the supplied file. It checks four
independent facts: valid UTF-8, no initial BOM, the exact chosen
`#!/usr/bin/env node` or `#!/usr/bin/env python3` line, and literal LF
termination. It reports the SHA-256, not the source content. Exit 0 =
matches the selected contract; 1 = differing bytes; 2 = unavailable.
This does not guarantee launchability: executable permissions, available
interpreter, package configuration, platform and code correctness are
separate concerns. No automatic source edits.

Native replay (Linux only, Node and Python installed) and portable tests:

```sh
python -S -B launcher_text_replay.py
python -S -B -m unittest test_launcher_text_receipt -v
```

[Captured native results](observed-launcher-text.json).
