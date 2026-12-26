"""Baseline functionality plus service-contract tests for JsonStore.

Covers: set/get, delete, all, single-threaded increment, the new atomic
``update`` capability, invalid ``amount`` and non-integer old values.
"""

import os
import shutil
import tempfile
import unittest

from concurrent_json_store.json_store import JsonStore
from concurrent_json_store.service import CounterService


class JsonStoreBaselineTests(unittest.TestCase):
    """Basic set / get / delete / all coverage."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="cjs-base-")
        self.path = os.path.join(self.tmpdir, "store.json")
        self.store = JsonStore(self.path)

    def tearDown(self):
        if os.path.isdir(self.tmpdir):
            shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_set_and_get(self):
        self.store.set("a", 1)
        self.assertEqual(self.store.get("a"), 1)

    def test_get_default(self):
        self.assertEqual(self.store.get("missing", "fallback"), "fallback")

    def test_delete(self):
        self.store.set("a", 1)
        self.store.delete("a")
        self.assertIsNone(self.store.get("a"))

    def test_delete_missing_key_is_noop(self):
        self.store.delete("missing")
        self.assertEqual(self.store.all(), {})

    def test_all_roundtrip(self):
        self.store.set("a", 1)
        self.store.set("b", {"nested": [1, 2]})
        data = self.store.all()
        self.assertEqual(data, {"a": 1, "b": {"nested": [1, 2]}})


class CounterServiceBaselineTests(unittest.TestCase):
    """Single-threaded increment coverage."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="cjs-base-")
        self.path = os.path.join(self.tmpdir, "store.json")
        self.store = JsonStore(self.path)
        self.service = CounterService(self.store)

    def tearDown(self):
        if os.path.isdir(self.tmpdir):
            shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_single_increment(self):
        result = self.service.increment("counter")
        self.assertEqual(result, 1)
        self.assertEqual(self.store.get("counter"), 1)

    def test_increment_by_amount(self):
        self.service.increment("counter", 5)
        result = self.service.increment("counter", 3)
        self.assertEqual(result, 8)
        self.assertEqual(self.store.get("counter"), 8)

    def test_increment_returns_updated_value(self):
        self.service.increment("counter", 10)
        self.assertEqual(self.service.increment("counter"), 11)


class JsonStoreUpdateTests(unittest.TestCase):
    """The atomic read-modify-write capability exposed by the store."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="cjs-upd-")
        self.path = os.path.join(self.tmpdir, "store.json")
        self.store = JsonStore(self.path)

    def tearDown(self):
        if os.path.isdir(self.tmpdir):
            shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_update_creates_missing_key_with_default(self):
        result = self.store.update("n", lambda cur: cur + 5, default=0)
        self.assertEqual(result, 5)
        self.assertEqual(self.store.get("n"), 5)

    def test_update_modifies_existing_value(self):
        self.store.set("n", 10)
        result = self.store.update("n", lambda cur: cur * 2, default=0)
        self.assertEqual(result, 20)

    def test_update_does_not_write_when_updater_raises(self):
        def bad_updater(_current):
            raise ValueError("boom")

        with self.assertRaises(ValueError):
            self.store.update("n", bad_updater, default=0)
        self.assertIsNone(self.store.get("n"))
        self.assertEqual(self.store.all(), {})


class CounterServiceContractTests(unittest.TestCase):
    """Contract checks required by the benchmark."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="cjs-contract-")
        self.path = os.path.join(self.tmpdir, "store.json")
        self.store = JsonStore(self.path)
        self.service = CounterService(self.store)

    def tearDown(self):
        if os.path.isdir(self.tmpdir):
            shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_invalid_amount_raises_type_error(self):
        for bad in (2.5, "3", None, [1], True, False):
            with self.assertRaises(TypeError):
                self.service.increment("counter", bad)
        self.assertIsNone(self.store.get("counter"))

    def test_non_integer_old_value_raises_type_error(self):
        self.store.set("counter", "abc")
        with self.assertRaises(TypeError):
            self.service.increment("counter")
        self.assertEqual(self.store.get("counter"), "abc")

    def test_non_integer_old_value_raises_type_error_with_amount(self):
        self.store.set("counter", {"x": 1})
        with self.assertRaises(TypeError):
            self.service.increment("counter", 3)
        self.assertEqual(self.store.get("counter"), {"x": 1})


if __name__ == "__main__":
    unittest.main()
