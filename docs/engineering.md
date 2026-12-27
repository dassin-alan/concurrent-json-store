# What survives a failed write?

Install the package in a fresh Python 3.12+ environment. The test uses a new temporary directory for every case.

~~~sh
python -m pip install .
python -m unittest tests.test_mutation_boundary -v
~~~

Start with three visits. An update callback reads the store, then tries to set, delete or update a second value on the same instance. A reentrant lock alone lets the callback publish a change that the outer save can erase. The mutation guard now raises RuntimeError before the inner save. The test compares the original bytes and checks that a later update can still run.

| Failure | Injection | What the test checks |
| --- | --- | --- |
| Synchronization error | Mock fsync to raise OSError | The old bytes remain, the temporary file is removed and another write succeeds |
| Process exits just before replacement | A child reaches the replacement call and exits with code 17 | Reopening finds three visits, one temporary file is left over and the next update stores four |

The child exit is real. The chosen failure point is injected. This does not model a power cut. A leftover file is never used as a committed version. No other process's files are removed by the store. Multiple instances and processes still require coordination.

[Tests](../tests/test_mutation_boundary.py) · [Consistency contract](consistency.md)

[Baseline 2d76e00](https://github.com/dassin-alan/concurrent-json-store/tree/2d76e007d823b127530f4a28e0a4f064880f5508) · AI assistance was used for this change and its tests. This work extends an existing engineering benchmark. The maintainer confirmed public maintenance of these changes. Existing package attribution and license statements remain in place.
