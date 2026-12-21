# Package and source boundaries

The maintained Python distribution is [shunollo](https://pypi.org/project/shunollo/).
It contains the `shunollo_core` library and the `shunollo_runtime` namespace.
The optional `runtime` extra adds Redis support. See [project metadata](../pyproject.toml)
for dependencies. The import name alone does not identify a distribution or version.

An earlier standalone Core extraction and other historical snapshots exist.
They have different packaging and diverging implementations. Treat them as
historical comparison material. Never combine them by copying one tree over
another or by adding old folders to the Python path.

## Ownership

- The library owns reusable transformations, numerical contracts and state primitives.
- The runtime owns delivery and integration utilities. Keep it separate from application policy.
- Host applications own input meaning, acquisition, units, permissions,
  persistence, operator interfaces and any action based on the output.

Before porting historical work, identify its origin and license, compare
behavior on identical inputs and add tests for the specific gap. Check a
clean installed wheel from outside the source tree. Demonstrate the
abstraction in an unrelated domain. Retain original history until unique
behavior and migration costs are understood.
