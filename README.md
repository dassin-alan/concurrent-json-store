# Concurrent JSON Store

[What survives a failed write?](docs/engineering.md) · [CI](https://github.com/dassin-alan/concurrent-json-store/actions/workflows/ci.yml)

[简体中文](README.zh-CN.md)

Share a JSON file across threads through one JsonStore. CounterService increments an integer with one locked read, update and save.

## Try it

Use Python 3.12+ in a fresh virtual environment. The package uses the standard library at runtime. Installation needs setuptools. Run from the repository root.

~~~sh
python -m pip install .
python examples/basic.py
python examples/concurrent_counter.py
python -m unittest discover -v
~~~

The basic example saves 10 visits and reads them with a new instance. The threaded example checks all returned counts. Each write replaces the whole document. Independent instances and processes need external coordination. The tests include 10,000 synchronized increments and can take several minutes on slow storage.

## Design

[Consistency](docs/consistency.md) · [Failure recovery](docs/failure-recovery.md)

The implementation is in src/, runnable examples are in examples/, and tests/ holds the regression suite. This snapshot packages a local engineering benchmark with its fixes. The original package metadata declares MIT and credits Benchmark. No additional license is assigned here.
