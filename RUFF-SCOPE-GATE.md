# Explicit per-file Ruff configuration binding

[Ruff #32337](https://github.com/astral-sh/ruff/issues/32337) reports
that mixing a local file with one from its parent directory may use
the parent configuration for both. A clean exit can hide a violated
local rule. This experiment checks ordinary E501 results on invented
nested workspaces.

Actual Ruff 0.4.2 and 0.17.8 installed from their public wheels:
four parent/child line-limit pairs, four discovery command layouts
and one explicit-config grouped run each, 20 invocations per version.
0.4.2 matches all 20; 0.17.8 gives four false-clean mixed checks.
From the child directory, its approved 20-character limit detects
a 25-character line alone, but a mixed parent/child check returns
clean with a 40 or 100 limit parent. Both explicit-config groups
match the independently approved policy for all cases.

## Read-only grouped gate

The plan explicitly supplies relative file/config bindings and
SHA-256 of both. This narrow wrapper permits ordinary .py and .toml
files, line-length and lint.select only, no inheritance, excludes
or autofix. It groups files by their independently approved config,
uses the trusted Ruff executable path with explicit --config and
--no-cache, and verifies input bytes before and after. It does not
discover arbitrary configs, edit files or promise protection from
concurrent changes to the directory. Diagnostics remain tied to the
approved file and config rather than just a process exit code.

```sh
python -S -B ruff_scope_gate.py ruff-scope-demo ruff-scope-demo/plan.json --plan-sha256 ce6bc73d873e529d594f2c64e46ffaf421f0cdcab064583d61a31274e9a624b4 --ruff /path/to/ruff
```

Expected exit 1 and one E501 in app/main.py, with the child config
identified. Exit 0 means all groups are clean; 2 means unavailable
or invalid evidence. Python 3.11+ (tomllib); actual native replay
uses Linux wheels and Python 3.12. Other rules and platforms have not
been exhaustively tested. No upstream fix or broad lint result claim.
