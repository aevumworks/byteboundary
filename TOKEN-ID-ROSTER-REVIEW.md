# Token-ID roster acceptance

Use an independent, reviewed recording of query text and its exact ID
sequence, not the candidate's vocabulary, as the acceptance baseline.
Capture the same queries with the candidate tokenizer. Both files use
UTF-8 JSON arrays of records, for example:

```json
[{"key":"query-1","text":"FOO","ids":[3]}]
```

Pin the approved file SHA-256 independently. Run:

```sh
python -B token_id_roster_review.py approved.json candidate.json --approved-sha256 EXPECTED_SHA256
```

Exit 0 means exact text and ID sequences for the same ordered roster;
1 means a discrepancy; 2 means unavailable (invalid input, wrong approved
pin, or empty approved roster). An empty candidate is a discrepancy.
Report positions are zero-based; no text or token IDs are echoed.
This check does not load or execute a tokenizer, infer model quality,
or prove authenticity of the recorded observations. It reads at most
4 MiB per file. Treat hashes as potentially sensitive when sharing.
No normalization of query strings is performed.

`python -S -B -m unittest test_token_id_roster_review` runs local file
controls, including order, missing/extra rows, changed text, changed IDs,
invalid types, duplicate identity, and wrong pin. With native tokenizers
installed, `python -B tokenizer_id_file_trials.py` captures actual
synthetic before/after encodings over 24 cases and checks the receipt
against the live experiment. Its baseline is a controlled before snapshot,
not a verified model's intended encoding.

Try the actual command-line path without installing a tokenizer:

```sh
python -S -B examples/try_token_id_delivery.py
```

Seven invented captures distinguish unchanged records, changed ID/text,
changed order, omitted/duplicate query identities and a wrong approval
pin. All files are temporary and checked unchanged after each call.
The trial does not execute native tokenizers; the independent native
study above is separate.
