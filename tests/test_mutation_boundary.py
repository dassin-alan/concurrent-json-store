import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from concurrent_json_store import JsonStore


class MutationBoundaryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "data.json"
        self.store = JsonStore(self.path)
        self.store.set("visits", 3)

    def test_nested_mutations_are_rejected_before_saving(self):
        for action in (
            lambda: self.store.set("other", 1),
            lambda: self.store.delete("visits"),
            lambda: self.store.update("other", lambda _: 1),
        ):
            with self.subTest(action=action):
                self.store.set("visits", 3)
                original = self.path.read_bytes()

                def updater(value):
                    self.assertEqual(self.store.get("visits"), 3)
                    action()
                    return value + 1

                with self.assertRaisesRegex(RuntimeError, "nested"):
                    self.store.update("visits", updater)
                self.assertEqual(self.path.read_bytes(), original)
                self.assertEqual(self.store.update("visits", lambda n: n), 3)

    def test_fsync_failure_preserves_old_bytes_and_allows_retry(self):
        original = self.path.read_bytes()
        with patch.object(os, "fsync", side_effect=OSError("sync failed")):
            with self.assertRaisesRegex(OSError, "sync failed"):
                self.store.set("visits", 4)
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])
        self.store.set("visits", 5)
        self.assertEqual(JsonStore(self.path).get("visits"), 5)

    def test_process_exit_between_sync_and_replace_keeps_original(self):
        before = self.path.read_bytes()
        result = subprocess.run(
            [sys.executable, "-c", """
import os, sys
from concurrent_json_store import JsonStore

def stop_before_replace(src, dst):
    os._exit(17)

os.replace = stop_before_replace
JsonStore(sys.argv[1]).set("visits", 99)
""", str(self.path)], timeout=20, check=False)
        self.assertEqual(result.returncode, 17)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(len(list(self.path.parent.glob(".data.json.*.tmp"))), 1)
        reopened = JsonStore(self.path)
        self.assertEqual(reopened.update("visits", lambda value: value + 1), 4)
        self.assertEqual(JsonStore(self.path).all(), {"visits": 4})
