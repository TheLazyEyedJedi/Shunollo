## What changed?

Explain the task, the affected component and the effect on existing callers.
For a mapping or filter, specify the units, timing, range, gaps and known
information loss. Include a synthetic example and a direct comparison.

## Boundaries

- [ ] Neither `shunollo_core` nor `shunollo_runtime` imports a host application.
- [ ] The core makes no new network calls. Transport stays in the optional runtime.
- [ ] The change introduces no use of `pickle`, `eval` or `exec`.
- [ ] Examples and logs contain no private data or credentials.

## Verification

Record commands, Python and package versions, results and warnings. For
documentation changes, identify the version used to check each example.

- [ ] Tests cover the change and the existing suite passes.
- [ ] Relevant guides and public docstrings describe the behavior and its limits.
- [ ] Changes to stored formats explain how older readers and writers behave.

See the [contribution guide](https://github.com/TheLazyEyedJedi/Shunollo/blob/main/CONTRIBUTING.md)
and [testing guide](https://github.com/TheLazyEyedJedi/Shunollo/blob/main/docs/TESTING.md).

## Contributor License Agreement

- [ ] I have read and agree to the [Contributor License Agreement](https://github.com/TheLazyEyedJedi/Shunollo/blob/main/.github/CLA.md)
