# Failure recovery

A save serializes to a temporary file in the destination directory, flushes Python buffers, calls fsync, and replaces the target with os.replace. Serialization and replacement failures propagate. The previous file stays in place and temporary file removal is attempted. Before retrying, check free space and permissions and reopen the previous document. Invalid JSON is reported to the caller. Preserve corrupt input separately for diagnosis. Atomic visibility relies on filesystem semantics and does not promise power-loss durability of directory metadata.
