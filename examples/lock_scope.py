"""Force two stale decisions in a known order, then exercise the shared lock."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier

from concurrent_json_store import CounterService, JsonStore


def demonstrate():
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "counter.json"
        first, second = JsonStore(path), JsonStore(path)
        first.set("count", 0)
        # Two readers decide before either publishes. Even atomic replacement loses an update.
        left, right = first.get("count"), second.get("count")
        first.set("count", left + 1)
        second.set("count", right + 1)
        stale = JsonStore(path).get("count")
        first.set("count", 0)
        start = Barrier(2, timeout=10)

        def apply(_):
            start.wait()
            return CounterService(first).increment("count")

        with ThreadPoolExecutor(max_workers=2) as pool:
            receipts = sorted(pool.map(apply, range(2)))
        return stale, receipts, JsonStore(path).get("count")


if __name__ == "__main__":
    print(demonstrate())
