from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from concurrent_json_store import CounterService, JsonStore

with TemporaryDirectory() as root:
    store = JsonStore(Path(root) / "shared.json")
    counter = CounterService(store)
    with ThreadPoolExecutor(max_workers=8) as pool:
        values = list(pool.map(counter.increment, ["visits"] * 80))
    assert sorted(values) == list(range(1, 81))
    print(store.get("visits"))
