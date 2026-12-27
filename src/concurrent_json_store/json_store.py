"""Production implementation of :class:`JsonStore`.

Design / consistency boundary
-----------------------------

All public operations on a single :class:`JsonStore` instance are serialized
by an instance-level reentrant lock. The lock is the *consistency boundary*:

* ``get`` / ``all`` acquire the lock so they never observe a partially
  modified in-memory document.
* ``set`` / ``delete`` / ``update`` hold the lock across the whole
  **read -> modify -> save** cycle, making each operation indivisible with
  respect to other operations on the same instance.

No process-global lock is used: two different :class:`JsonStore` instances
(which could theoretically point at the same file) are not serialized against
each other. Thread safety is guaranteed only per instance, which matches the
documented contract.

Durability
----------

Saving never writes directly to the target file:

1. a temporary file is created **in the same directory** as the target;
2. the complete JSON document is written to it in UTF-8;
3. the Python buffer is flushed and ``os.fsync()`` is called;
4. the temporary file is atomically moved over the target with
   ``os.replace()``.

This guarantees that a reader or a crashed process only ever sees the old
complete document or the new complete document, never a truncated one. On handled
failures, temporary file cleanup is attempted. A process killed before
replacement can leave an unreferenced temporary file.
"""

from contextlib import contextmanager
import copy
import json
import os
import tempfile
import threading

__all__ = ["JsonStore"]


class JsonStore:
    """A thread-safe, crash-safe JSON-file-backed key/value store.

    Parameters
    ----------
    path:
        Location of the JSON document. The parent directory is created
        automatically on first save.
    """

    def __init__(self, path):
        self.path = path
        self._lock = threading.RLock()
        self._mutating = False

    @contextmanager
    def _mutation(self):
        # RLock permits reads from callbacks. A nested write would publish a
        # change that the outer read-modify-write can silently replace.
        with self._lock:
            if self._mutating:
                raise RuntimeError("nested writes on the same JsonStore are not allowed")
            self._mutating = True
            try:
                yield
            finally:
                self._mutating = False

    # -- internals ---------------------------------------------------------

    def _load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as fh:
                return json.load(fh)
        except FileNotFoundError:
            return {}

    def _save(self, data):
        directory = os.path.dirname(self.path) or "."
        os.makedirs(directory, exist_ok=True)
        basename = os.path.basename(self.path)
        fd, tmp_path = tempfile.mkstemp(
            dir=directory, prefix=".{0}.".format(basename), suffix=".tmp"
        )
        fh = None
        try:
            fh = os.fdopen(fd, "w", encoding="utf-8")
            json.dump(data, fh, ensure_ascii=False)
            fh.flush()
            os.fsync(fh.fileno())
            fh.close()
            fh = None
            os.replace(tmp_path, self.path)
        except BaseException:
            if fh is not None:
                try:
                    fh.close()
                except Exception:
                    pass
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise

    # -- public API --------------------------------------------------------

    def get(self, key, default=None):
        with self._lock:
            data = self._load()
            return data.get(key, default)

    def set(self, key, value):
        with self._mutation():
            data = self._load()
            data[key] = value
            self._save(data)

    def delete(self, key):
        with self._mutation():
            data = self._load()
            if key in data:
                del data[key]
            self._save(data)

    def update(self, key, updater, default=None):
        """Atomically read-modify-write a single key.

        ``updater`` receives the current value (or ``default`` when the key is
        absent) and must return the new value. The whole read -> compute ->
        write cycle happens inside the critical section, so concurrent
        ``set`` / ``delete`` / ``update`` calls on the same instance cannot
        interleave. If ``updater`` raises, nothing is written and the
        exception propagates to the caller.

        The callback may read this instance. Nested writes raise RuntimeError.
        Returns the new value.
        """
        with self._mutation():
            data = self._load()
            current = data.get(key, default)
            new_value = updater(current)
            data[key] = new_value
            self._save(data)
            return new_value

    def all(self):
        """Return a deep copy of the whole document.

        The caller cannot mutate the internal state through the returned
        object.
        """
        with self._lock:
            return copy.deepcopy(self._load())
