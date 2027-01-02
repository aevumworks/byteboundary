# Take a stable shallow XML text snapshot mid-build

[CPython #165379](https://github.com/python/cpython/issues/165379) reports
that a shallow ElementTree copy can share an internal not-yet-materialized
text list. A later flush can then change what the earlier copy says.
This experiment is about **correctness**, not large-input performance.

On actual accelerated ElementTree from CPython 3.12.16 and 3.13.5,
64 direct TreeBuilder cases each combine text vs tail, one or multiple
initial chunks, Unicode, one or multiple later chunks and two kinds
of flush marker (comment/processing instruction).

| Version | Raw copy incorrect | Materialized copy incorrect |
|---|---:|---:|
| 3.12.16 | 48/64 | 0/64 |
| 3.13.5 | 48/64 | 0/64 |

All 96 raw mismatches are earlier copy text/tail changing. The final
original element text/tail remains exact in both paths. Reading the
raw copy's field before the later flush could hide the defect, so the
experiment intentionally reads both only after the later flush.

## Use only the state you actually observed

```python
from element_text_snapshot import shallow_snapshot, text_snapshot

# element is a native ElementTree Element at a caller-chosen checkpoint.
snapshot = shallow_snapshot(element)
text, tail = text_snapshot(element)
```

The adapter materializes both string fields, copies the element, and
explicitly assigns those immutable values on the copy. It does not
flush parser input that has not yet reached the element. Child elements
remain shared, just as with a shallow copy; this is **not** deep
tree history or a complete XML event log. If only the strings are
needed, the immutable pair is enough.

```sh
python -S -B -m unittest test_element_text_snapshot
python -S -B element_text_snapshot_native.py
```

Three regression tests, plus exact replay of the native cases on two
pinned interpreters. No upstream patch claim.
