import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from concurrent_json_store import CounterService, JsonStore


class PublicAPI(unittest.TestCase):
    def test_persisted_increment(self):
        with TemporaryDirectory() as root:
            path = Path(root) / "sample.json"
            store = JsonStore(path)
            self.assertEqual(CounterService(store).increment("visits", 10), 10)
            self.assertEqual(JsonStore(path).get("visits"), 10)
