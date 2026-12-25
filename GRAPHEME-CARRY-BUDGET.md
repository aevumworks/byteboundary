# Preserving grapheme boundaries can require an explicit pending budget

The existing Unicode test replay uses an experimental carry-last
policy: retain the final extended grapheme cluster of each chunk and
segment it again when another chunk arrives. Its correctness on the
finite corpus does not imply a bounded pending cluster or a fixed
cost per emitted chunk. [Unicode text segmentation](https://unicode.org/reports/tr29/)
permits clusters containing successive combining marks.

```sh
node grapheme-carry-budget-replay.mjs
```

Actual Node 24.24.0, ICU 78.3. A synthetic source contains one
cluster (a base and increasing numbers of combining acute marks)
followed by one ordinary letter. Every input chunk is already a
complete Unicode scalar. Compare the existing carry-last policy
with chunks grouped into up to 64 scalars, then with a pending
cluster threshold of 256 code points on the one-scalar inputs.
The reference is whole-text Intl.Segmenter output on this fixture.

| Length of first cluster | UTF-16 units submitted for segmentation, one scalar per chunk | Units submitted, grouped by 64 | Largest pending cluster, unbounded policy |
|---:|---:|---:|---:|
| 64 | 2,145 | 129 | 64 |
| 128 | 8,385 | 321 | 128 |
| 256 | 33,153 | 897 | 256 |
| 512 | 131,841 | 2,817 | 512 |
| 1024 | 525,825 | 9,729 | 1024 |
| 2048 | 2,100,225 | 35,841 | 2048 |

All unbounded and grouped cases returned exactly the same two
clusters as the whole-text observation. The submitted work count
is an exact sum of the input lengths passed to the segmenter,
not a measurement of CPU instructions or internal implementation
complexity. The one-scalar count follows n(n+1)/2 + n+1 for
these BMP-only fixtures. Grouping 64 reduces submitted units in
the 2048 case by about 58.6 times, but does not bound pending length
and can increase emission delay.

The explicit threshold completed exactly for 64, 128 and 256,
and reported pending_limit_exceeded at 257 for the larger cases,
before emitting a broken cluster. The 2049-scalar ordinary ASCII
control completed with largest pending cluster 1 and 4097 submitted
units. Two runs agreed on all deterministic counters; wall-clock
measurements are intentionally excluded from the comparison.

This is a controlled experiment, not a general streaming grapheme
algorithm, memory bound, or Unicode conformance proof. A production
consumer needs limits on input chunks and total work too, because
this example checks pending size after segmentation. A limit
should make unavailable/incomplete status explicit, not silently
emit partial clusters and claim equivalent text.
