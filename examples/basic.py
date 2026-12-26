from pathlib import Path
from tempfile import TemporaryDirectory

from concurrent_json_store import CounterService, JsonStore

with TemporaryDirectory() as root:
    path = Path(root) / "counters.json"
    store = JsonStore(path)
    store.set("visits", 0)
    CounterService(store).increment("visits", 10)
    assert JsonStore(path).get("visits") == 10
    print(store.all())
