# Tokenizer startup: imported configuration is not a ready encoder

Motivated by [tokenizers #2933](https://github.com/huggingface/tokenizers/issues/2933),
which reports Rust startup costs. This is a separate Python API experiment, not
a reproduction of the Rust implementation or a claim about real model files.

Use two isolated Python environments with tokenizers 0.23.2 and 1.0.1:

```sh
python studies/tokenizer-startup/replay.py
```

Generate an invented legacy BPE declaration with 10,000 or 100,000 vocabulary
entries, one merge, and whitespace pre-tokenization. No model downloads or
weights; the large roster is mostly unused synthetic tokens. Run direct
file and read-plus-string loads on both legacy and natively exported
configurations, five alternated-order repetitions per size/route.
For 1.0.1 explicitly compile the imported configuration before recording
encoder readiness; for 0.23.2 the loaded tokenizer already encodes.
Each run checks eight independently specified ordered ID sequences.
The JSON files retain every timing observation and the shared legacy
config SHA-256.

## Observed 100,000-token legacy file

| Python package | Import median | Compile median | Ready median |
|---|---:|---:|---:|
| 0.23.2 | 85.9 ms | ~0 ms | 85.9 ms |
| 1.0.1 | 31.3 ms | 107.0 ms | 136.7 ms |

The import-only figure suggests v1 is much faster, but the ready time on
this input is approximately 1.59x longer. Its exported 2.0 file measured
136.0 ms ready time, so this benchmark does not justify rewriting
configuration to claim a startup speedup. Medians are computed separately
and need not add exactly. This is a local Linux x86-64 Python 3.12
warm-process experiment; OS/cache/contention are uncontrolled. No cold
process, end-to-end server or general performance claim is made.

Record import, compile, and first successful exact probe separately when
benchmarking a worker startup. An imported configuration is not a
substitute for a ready, verified encoder.

Data: [0.23.2](tokenizers-0232.json), [1.0.1](tokenizers-101.json).
