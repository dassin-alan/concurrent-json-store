"""Concurrency tests.

These use deterministic synchronization (``threading.Barrier`` +
``ThreadPoolExecutor``) instead of ``sleep()`` to start all workers
simultaneously and then hammer the shared store.

* 100 threads x 100 increments on one counter must total exactly 10000.
* 50 threads writing distinct keys must lose no key.
* Concurrent set/delete storms must leave a valid JSON file with no
  uncaught exceptions.
"""

import json
import os
import shutil
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor

from concurrent_json_store.json_store import JsonStore
from concurrent_json_store.service import CounterService


class ConcurrentIncrementTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="cjs-conc-inc-")
        self.path = os.path.join(self.tmpdir, "store.json")
        self.store = JsonStore(self.path)
        self.service = CounterService(self.store)

    def tearDown(self):
        if os.path.isdir(self.tmpdir):
            shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_100_threads_100_increments_total_exactly_10000(self):
        n_threads = 100
        per_thread = 100
        barrier = threading.Barrier(n_threads)

        def worker():
            barrier.wait()
            for _ in range(per_thread):
                self.service.increment("counter")

        with ThreadPoolExecutor(max_workers=n_threads) as pool:
            futures = [pool.submit(worker) for _ in range(n_threads)]
            for future in futures:
                future.result()

        self.assertEqual(self.store.get("counter"), n_threads * per_thread)


class ConcurrentDistinctKeysTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="cjs-conc-keys-")
        self.path = os.path.join(self.tmpdir, "store.json")
        self.store = JsonStore(self.path)

    def tearDown(self):
        if os.path.isdir(self.tmpdir):
            shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_50_threads_write_distinct_keys_no_key_lost(self):
        n_threads = 50
        keys_per_thread = 5
        writes_per_thread = 25
        barrier = threading.Barrier(n_threads)

        def worker(i):
            barrier.wait()
            for _ in range(writes_per_thread):
                for j in range(keys_per_thread):
                    self.store.set("{0}-{1}".format(i, j), i)

        with ThreadPoolExecutor(max_workers=n_threads) as pool:
            futures = [pool.submit(worker, i) for i in range(n_threads)]
            for future in futures:
                future.result()

        data = self.store.all()
        self.assertEqual(len(data), n_threads * keys_per_thread)
        for i in range(n_threads):
            for j in range(keys_per_thread):
                self.assertEqual(data["{0}-{1}".format(i, j)], i)


class ConcurrentSetDeleteStormTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="cjs-conc-storm-")
        self.path = os.path.join(self.tmpdir, "store.json")
        self.store = JsonStore(self.path)

    def tearDown(self):
        if os.path.isdir(self.tmpdir):
            shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_set_and_delete_storm_leaves_valid_json_and_no_exceptions(self):
        n_threads = 32
        ops_per_thread = 60
        shared = "shared"
        barrier = threading.Barrier(n_threads)

        def worker(i):
            barrier.wait()
            for _ in range(ops_per_thread):
                if i % 2 == 0:
                    self.store.set("uniq-{0}".format(i), i)
                else:
                    self.store.set(shared, i)
                    self.store.delete(shared)

        with ThreadPoolExecutor(max_workers=n_threads) as pool:
            futures = [pool.submit(worker, i) for i in range(n_threads)]
            for future in futures:
                future.result()

        with open(self.path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        self.assertIsInstance(data, dict)
        for i in range(0, n_threads, 2):
            self.assertEqual(data["uniq-{0}".format(i)], i)
        if shared in data:
            self.assertIsInstance(data[shared], int)


if __name__ == "__main__":
    unittest.main()
