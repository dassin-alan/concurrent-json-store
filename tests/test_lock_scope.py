import unittest

from examples.lock_scope import demonstrate


class Boundary(unittest.TestCase):
    def test_stale_decision_and_locked_update(self):
        self.assertEqual(demonstrate(), (1, [1, 2], 2))
