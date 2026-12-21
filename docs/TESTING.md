# Testing Shunollo

Run from a clean checkout in a dedicated Python 3.10+ virtual environment.

```bash
python -I -B scripts/check_distribution.py --head
python -m pip install ".[dev]" build
python -m pytest -q tests
python -m build
```

## Before committing or pushing

Run `python -I -B scripts/check_distribution.py --staged` after staging
each change. Inspect the staged diff too. Use `--head` after committing.
These checks read Git objects directly, including documentation, examples
and workflow files that GitHub includes in source downloads. Edits in
the working directory cannot hide a staged file. Both checks use Git
and the Python standard library.

The checks reject nonregular files, unexpected paths, binary content,
Git LFS pointers, common delimited hardware addresses and private key
headers. Each public file must be UTF-8 and at most 2 MiB. The full
snapshot is limited to 32 MiB. Review any new file type explicitly.
Keep generated fixtures, runtime records and credentials outside Git.

Each check covers one snapshot. Review **every commit** before pushing.
CI runs after upload and cannot retract earlier commits. These patterns
can miss personal information, encoded data and secrets. Inspect the
content and provenance of examples before sharing them.

## Verify distributions

To reproduce the release gate, use Python 3.12 and the build tool versions
in [the release workflow](../.github/workflows/publish.yml). Run these checks
in a fresh checkout with no prior `dist/` or build tree. Add any new Python
file in the two packages, `tests/` or `scripts/` to [MANIFEST.in](../MANIFEST.in)
as an explicit entry. Inspect changes to that list before approving them.

```bash
python -I -m twine check --strict dist/*
check-wheel-contents --toplevel shunollo_core,shunollo_runtime dist/*.whl
python -I scripts/check_distribution.py dist --tag v0.4.0
```

In the first two commands the shell expands the file patterns.
In PowerShell pass the individual filenames. The archive verifier compares
the payload with the checkout, checks generated metadata and licenses, and
rejects unapproved names, symlinks, duplicates and mismatched records.
It also checks text in the wheel and source distribution, including
generated metadata.

For an installed-package check, install the newly built wheel by its
exact filename in a second, empty environment. From the repository root,
run the following with that environment's interpreter.

```bash
python -m pip check
python -I -B scripts/check_installed_runtime.py
```

The isolated interpreter avoids importing a checkout in place of the
installed distribution. The script imports every packaged Python module and checks the signal model, local
audit persistence and independent symbolic memory instances. It uses
temporary storage. Repeat with the wheel’s [runtime extra](RUNTIME_AUDIT.md)
and `--runtime` to check the Redis import without connecting to a server.
Run the optional transport comparison with Node.js
on your path.

```bash
python -I scripts/check_paired_transport.py
```

The [transport experiment](PAIRED_TIMELINE.md#what-the-format-test-measures)
uses a boundary grid. The ordinary Python tests simulate numeric rounding
without requiring Node.js.

## Review by contract

| Property | Test | What to inspect |
| --- | --- | --- |
| Input validation | [Numeric preservation](../tests/test_numeric_preservation.py) | Rejections before state changes, large integers and constant ranges |
| Exact time and gaps | [Count traces](../tests/test_count_trace.py), [events](../tests/test_event_timeline.py) | Repeated peaks and events, missing versus measured zero, invalid times |
| Two-channel timing | [Paired summaries](../tests/test_paired_timeline.py), [transport](../tests/test_paired_transport.py) | Direction changes, sample order, wire versions and integer safety |
| Display resolution | [Reference mapping](../tests/test_reference_projection.py), [bounds](../tests/test_quantization.py), [sparse display](../tests/test_sparse_display.py) | Precision, tied codes and rejection of hidden masked values |

A passing suite checks the tested contracts in the selected environment.
Keep interpreter and dependency versions with any benchmark. Separate
cold startup, steady state and end-to-end timings. Record input sizes,
hardware, memory limits, repetitions and uncertainty before comparing
performance. A warning about memory capacity is a reason to review
retrieval quality at that load.

For application-level evaluation, keep original measurements available,
freeze a simple comparison rule before inspecting held-out outcomes and
report missing evidence separately. A task benefit requires a matched
comparison with known outcomes.
