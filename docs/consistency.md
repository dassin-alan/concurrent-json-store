# Consistency

The instance owns one RLock. Public calls load from disk while holding it. Use update(key, callback, default=...) for a single read-modify-write. Separate get and set calls release the lock between calls. The callback should be short, deterministic and free of reentrant writes. A second store pointing to the same file has its own lock and can replace your changes. Coordinate access externally or use a transactional database for larger workloads.
