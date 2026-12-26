"""Durability and atomic-write tests.

Covers automatic creation of nested parent directories, failure injection
during save (original file must stay valid and no temporary file may remain),
and the copy semantics of ``all()``.
"""

import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

from concurrent_json_store.json_store import JsonStore


class ParentDirectoryCreationTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="cjs-dirs-")

    def tearDown(self):
        if os.path.isdir(self.tmpdir):
            shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_nested_parent_directories_are_created_automatically(self):
        path = os.path.join(self.tmpdir, "a", "b", "c", "deep", "store.json")
        store = JsonStore(path)
        store.set("k", 1)
        self.assertTrue(os.path.exists(path))
        self.assertEqual(store.get("k"), 1)
        self.assertEqual(store.all(), {"k": 1})

    def test_file_name_without_directory_works(self):
        cwd = os.getcwd()
        os.chdir(self.tmpdir)
        try:
            store = JsonStore("bare.json")
            store.set("k", 1)
            self.assertTrue(os.path.exists("bare.json"))
            self.assertEqual(store.all(), {"k": 1})
        finally:
            os.chdir(cwd)


class AtomicSaveFailureTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="cjs-atomic-")
        self.path = os.path.join(self.tmpdir, "store.json")
        self.store = JsonStore(self.path)
        self.store.set("a", 1)
        self.original = {"a": 1}

    def tearDown(self):
        if os.path.isdir(self.tmpdir):
            shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _assert_original_intact_and_no_temp_files(self):
        with open(self.path, "r", encoding="utf-8") as fh:
            self.assertEqual(json.load(fh), self.original)
        leftovers = [
            name
            for name in os.listdir(self.tmpdir)
            if name != os.path.basename(self.path)
        ]
        self.assertEqual(leftovers, [])

    def test_os_replace_failure_keeps_original_and_cleans_temp(self):
        with mock.patch("concurrent_json_store.json_store.os.replace", side_effect=OSError("boom")):
            with self.assertRaises(OSError):
                self.store.set("b", 2)
        self._assert_original_intact_and_no_temp_files()

    def test_json_dump_failure_keeps_original_and_cleans_temp(self):
        with mock.patch("concurrent_json_store.json_store.json.dump", side_effect=OSError("boom")):
            with self.assertRaises(OSError):
                self.store.set("b", 2)
        self._assert_original_intact_and_no_temp_files()

    def test_natural_serialization_failure_keeps_original_and_cleans_temp(self):
        with self.assertRaises(TypeError):
            self.store.set("b", {1, 2, 3})
        self._assert_original_intact_and_no_temp_files()

    def test_after_success_no_temp_files_remain(self):
        self.store.set("b", 2)
        self.assertEqual(
            sorted(name for name in os.listdir(self.tmpdir)),
            [os.path.basename(self.path)],
        )


class AllReturnsCopyTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="cjs-copy-")
        self.path = os.path.join(self.tmpdir, "store.json")
        self.store = JsonStore(self.path)

    def tearDown(self):
        if os.path.isdir(self.tmpdir):
            shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_top_level_mutation_does_not_affect_store(self):
        self.store.set("a", 1)
        data = self.store.all()
        data["injected"] = "x"
        self.assertIsNone(self.store.get("injected"))

    def test_nested_mutation_does_not_affect_store(self):
        self.store.set("nested", {"k": [1]})
        data = self.store.all()
        data["nested"]["k"].append(999)
        data["nested"]["extra"] = True
        self.assertEqual(self.store.get("nested"), {"k": [1]})

    def test_all_returns_isolated_copy_across_calls(self):
        self.store.set("a", {"k": [1]})
        first = self.store.all()
        second = self.store.all()
        first["a"]["k"].append(2)
        self.assertEqual(second, {"a": {"k": [1]}})


if __name__ == "__main__":
    unittest.main()
