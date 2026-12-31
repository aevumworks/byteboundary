# Added-token declaration identity is not an encoding replay

Motivation: [Hugging Face tokenizers #2935](https://github.com/huggingface/tokenizers/issues/2935)
describes a Rust serialization route on a real tokenizer. This study
uses only invented WordLevel configurations and the **Python** public
configuration export/reload path; it does not reproduce or resolve the
reported Rust path and uses no model files or weights.

We construct three pairs of normalizer-equivalent spellings (lowercase,
NFC, NFKC), two declaration orders and four combinations of the
normalized flag, then append two unique tail tokens with explicit IDs
5 and 6. Each native configuration is encoded, serialized, reloaded
and encoded with the same query list. Independently approved declaration
IDs/content/flags are compared with serialized declarations. The
unaffected tail IDs are separately checked. In version 1.0.1 the
configuration is compiled before encoding.

Twelve fresh Python processes per version, 24 cases per process, yielded:

| Python tokenizers | Cases | Declaration rosters intact | Tail IDs intact | Round-trip encoding identical |
|---|---:|---:|---:|---:|
| 0.23.3 | 288 | 288 | 288 | 253 |
| 1.0.1 | 288 | 288 | 288 | 288 |

The older version varied in repeated independent processes; both
normalizer-equivalent IDs could win before or after reload, despite
identical declarations. The archived observed count (35 mismatches)
is not asserted as a deterministic performance rate. The new version
selected ID 3 for the double-normalized pair in the observed trials.
No shift of tail tokens occurred in either Python configuration route.
The useful acceptance gate is the actual encoding ID sequence on an
approved query roster, not just the declared vocabulary.

Run `python -S -B -m unittest test_tokenizer_added_identity` for archived
evidence. With the selected tokenizers release installed,
`python -B tokenizer_added_identity_trials.py` repeats twelve fresh
processes. Native CI checks invariants and the current 1.0.1 control,
not the specific earlier stochastic distribution.

Related: [configuration import versus ready-encoder startup](studies/tokenizer-startup/README.md) measures the native compile boundary.
