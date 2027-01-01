# Calendar date + weekday receipt

Redundant date fields are useful integrity evidence, but some parsers treat the
weekday as a request to move to a nearby day. When a source says
`2024-02-29 4` (Sunday=0), the date must remain February 29, not a different
date with a matching weekday.

The dependency-free receipt requires a separately approved record roster, exact
ASCII `YYYY-MM-DD d` strings, and an explicit Sunday-zero or Monday-zero
convention. It validates the calendar date and the weekday against Python's
standard calendar arithmetic, rejects contradictory fields instead of
guessing, and compares the delivered date for each stable record ID.
Only mismatch IDs are reported. This is a civil date check, not timestamp,
time zone, locale, ISO week-number, or general date-format conversion.

```sh
python -S weekday_date_receipt.py examples/weekday-date/plan.json examples/weekday-date/control.json --plan-sha256 2ac864959d7b907df76e53b0438308c0e3246c1998436d28222dbc452294c1cb
```

Exit 0: accepted; 1: delivered date mismatch; 2: invalid evidence. Use
`native.json` to observe a real rejected delivery. Keep the approved digest
separate from the delivery. No source files are modified.

## Native experiment

[Pendulum #1137](https://github.com/python-pendulum/pendulum/issues/1137)
reports a formatting/parsing convention mismatch. In actual Pendulum 3.2.0
and 3.3.0, 28 independently chosen dates spanning leap days and year
boundaries were formatted with `YYYY-MM-DD d` and parsed back. Each version
shifted all 28 dates. The explicit Sunday-zero decoder passed all 56
comparisons. No other Pendulum formats or locales are covered. Reproduce
with `python weekday_date_native.py capture.json` after installing the
pinned Pendulum version.
