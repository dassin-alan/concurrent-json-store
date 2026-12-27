# Consistency

The instance owns one RLock. Public calls load from disk while holding it. Use update(key, callback, default=...) for a single read-modify-write. Separate get and set calls release the lock between calls. A callback may read from the same instance. A nested set, delete or update raises RuntimeError before saving. Keep callbacks short and deterministic. A second store pointing to the same file has its own lock and can replace your changes. Coordinate access externally or use a transactional database for larger workloads.
