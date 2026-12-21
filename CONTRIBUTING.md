# Contributing to Shunollo

Start with [the installation and migration guide](README.md) and
[the roadmap](ROADMAP.md). Generic transformations belong in
`shunollo_core`. Keep network calls, host data, application-specific
decisions and credentials out of the library. Runtime transport belongs
in `shunollo_runtime`. The [declared dependencies](pyproject.toml) apply
to the distribution. Explain any proposed additions and their packaging cost.

## Set up a branch

Use Python 3.10 or later and an isolated virtual environment.

```bash
git clone https://github.com/TheLazyEyedJedi/Shunollo.git
cd Shunollo
git switch -c feature/measurement-contract
python -m pip install ".[dev]" build
python -m pytest -q tests
```

## Describe and test the change

Include new modules and tests by name in [MANIFEST.in](MANIFEST.in).
Follow [the distribution checks](docs/TESTING.md) before opening a
packaging change. Never attach captures, state files or credentials.
Before each commit, review `git diff --cached` and run
`python -I -B scripts/check_distribution.py --staged`. Check the
[committed snapshot](docs/TESTING.md#before-committing-or-pushing)
before pushing. GitHub source downloads include files outside the
package manifest.

1. Document input units, valid ranges, clock assumptions, missing values
   and the precise output. Label estimates and irreversible steps.
2. Include a small synthetic example, a direct control and at least one
   case that would break the claim. Test state after an invalid input.
3. Keep untrusted values out of dynamic evaluation and unsafe object
   deserialization. Validate before processing. Only clip values when
   the mapping defines that behavior.
4. Document compatibility and version changes for wire formats. Check
   old readers and visible failures. Keep research data and local
   machine configuration outside the repository.
5. Run the [suite and clean wheel checks](docs/TESTING.md). Include the
   environment, results, known limits and any warnings with the pull request.

Add type annotations and docstrings for public APIs. Keep mathematical
language tied to the implemented calculation. Be specific and respectful
in issue reports and reviews.

## Contributor License Agreement (CLA)

By submitting a pull request, you agree to our [Contributor License Agreement](.github/CLA.md). This ensures all contributions are properly licensed under Apache 2.0.

For questions about the CLA, contact: **legal@shunollo.org**
