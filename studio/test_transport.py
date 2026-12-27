"""Black-box checks beyond successful paths, with no diagnostic controllers."""
from importlib import import_module
import random
import unittest

import numpy as np

from studio.play import GAMES
from studio.review import state


class Isolation(unittest.TestCase):
    def test_new_session_rejects_out_of_range_without_advancement(self):
        for name in GAMES:
            with self.subTest(game=name):
                m = import_module('studio.' + name)
                game = m.Game(21)
                initial = state(game)
                for bad in (-1, len(m.ACTIONS)):
                    with self.assertRaises((IndexError, ValueError)):
                        game.step(bad)
                    self.assertEqual(initial, state(game))

    def test_independent_sessions_frames_and_nonwinning_paths(self):
        for name in GAMES:
            with self.subTest(game=name):
                m = import_module('studio.' + name)
                rng = random.Random(731)
                left, right = m.Game(7), m.Game(7)
                unrelated = m.Game(8)
                while not left.done:
                    if left.tick < 2 or left.tick % 64 == 0:
                        for style in (0, 1):
                            view = left.render(style)
                            view[:] = 0
                            np.testing.assert_array_equal(left.render(style), right.render(style))
                    action = rng.randrange(len(m.ACTIONS))
                    left.step(action)
                    if not unrelated.done:
                        unrelated.step(rng.randrange(len(m.ACTIONS)))
                        if unrelated.tick == 2:
                            unrelated.render(1)
                    right.step(action)
                    self.assertEqual(state(left), state(right))
                    self.assertLessEqual(left.tick, m.LIMIT)
                for style in (1, 0):
                    np.testing.assert_array_equal(left.render(style), right.render(style))
