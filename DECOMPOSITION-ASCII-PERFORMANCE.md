# Preserve exact decomposition carry while copying ASCII runs

ASCII scalars are unchanged by NFD/NFKD and all have combining class
zero. The first scalar in a nonempty ASCII run flushes the pending
decomposed nonstarters in stable canonical-class order; the remainder
can be copied unchanged. An empty chunk never flushes carry. Non-ASCII
runs still use the original scalar decomposition, surrogate rejection,
and exact nonstarter budget. These changes are confined to NFD/NFKD.

Direct synthetic feed+finish measurements, Python 3.12.16,
median of three runs, complete output and maximum retained carry equal
to the original implementation:

| Workload | Scalars | Previous | Current |
| --- | ---: | ---: | ---: |
| ASCII paragraph repeated | 1,080,000 | 0.634 s | 0.000015 s |
| ASCII with mixed-script fragments | 1,089,000 | 0.434 s | 0.0143 s |
| Non-ASCII only | 90,000 | 0.0621 s | 0.0620 s |

The ASCII fast path returns the original immutable string if no
nonstarters are pending; the very short measurement excludes input
construction and output hashing. Mixed text traced allocation peak
fell from 24,108,676 to 8,760,471 bytes; this is not process RSS.
For an independently streamed raw/normalized digest, all six old/new
receipts (both forms, 4 KiB, 64 KiB and 1 MiB input chunks) matched
including the maximum carry. This is not an end-to-end filesystem
throughput claim.

The actual Unicode 15.0 NormalizationTest corpus retained all 576,086
two-chunk NFD/NFKD checks with zero mismatches and unchanged late-mark
budget behavior. The source fixture hash remains identical. Added
explicit ASCII control scalars, pending/empty chunks, mixed runs,
late carry-budget failure and isolated surrogate controls.

```sh
python -S -B -m unittest test_stream_decompose test_decomposition_digest test_stream_compose
```
