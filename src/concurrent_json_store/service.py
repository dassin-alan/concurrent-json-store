"""Production implementation of :class:`CounterService`.

``increment`` delegates the whole **read -> compute -> write** cycle to
:meth:`JsonStore.update`, which executes inside the store's critical section.
No store-independent lock is added here: concurrency safety is provided by
the store's atomic read-modify-write capability.
"""

__all__ = ["CounterService"]


class CounterService:
    """Increments integer counters stored in a :class:`JsonStore`."""

    def __init__(self, store):
        self.store = store

    def increment(self, key, amount=1):
        if not isinstance(amount, int) or isinstance(amount, bool):
            raise TypeError("amount must be an integer")

        def apply_add(current):
            if not isinstance(current, int) or isinstance(current, bool):
                raise TypeError("existing value is not an integer")
            return current + amount

        return self.store.update(key, apply_add, default=0)
