"""Structured-state controls: exact visible features, not RGB recognition."""
from copy import deepcopy
import unittest

import numpy as np

from studio.paint_parade import Game, GOAL, LIMIT


def reference(g):
    a, b = g.pairs[0]
    key = next(k for k in range(3) if a[k] == b[k])
    return next(i for i, (m, _) in enumerate(g.pairs) if m[key] == g.line[0][key])


def shortcut(g):
    return max(range(3), key=lambda i: sum(m[2] == g.line[0][2] for m in g.pairs[i]))


class PaintParade(unittest.TestCase):
    def test_switch_and_witness(self):
        for seed in range(16):
            g = Game(seed)
            features = []
            while not g.done:
                if g.tick % 3 == 0:
                    features.append(g.feature)
                    for a, b in g.pairs:
                        self.assertEqual([i for i in range(3) if a[i] == b[i]], [g.feature])
                line = g.line.copy()
                g.step(reference(g))
                if len(line) > 1:
                    self.assertEqual(g.line, line[1:])
            self.assertEqual(set(features[:3]), {0, 1, 2})
            self.assertTrue(all(a != b for a, b in zip(features, features[1:])))
            self.assertTrue(g.won)
            self.assertEqual(g.score, LIMIT)

    def test_same_hues_different_decisive_pair(self):
        g = Game(8)
        for _ in range(LIMIT - 1):
            g.step((reference(g) + (g.tick < LIMIT - GOAL)) % 3)
        self.assertEqual(g.score, GOAL - 1)
        g.feature = 0
        g.line = [(0, 0, 0)]
        g.pairs = [((0, 1, 0), (0, 2, 2)), ((1, 0, 1), (1, 2, 2)), ((2, 2, 2), (2, 0, 1))]
        other = deepcopy(g)
        other.pairs = [tuple(((1 - s if s < 2 else s), p, h) for s, p, h in pair)
                       for pair in g.pairs]
        self.assertEqual((reference(g), reference(other)), (0, 1))
        self.assertEqual((shortcut(g), shortcut(other)), (0, 0))
        for style, examples, lead in ((0, np.s_[70:145, :300], np.s_[160:, :160]),
                                      (1, np.s_[40:192, :250], np.s_[40:160, 270:])):
            a, b = g.render(style), other.render(style)
            self.assertFalse(np.array_equal(a[examples], b[examples]))
            np.testing.assert_array_equal(a[lead], b[lead])
        for game in (g, other):
            game.step(shortcut(game))
        self.assertTrue(g.won)
        self.assertFalse(other.won)

    def test_lead_cues_and_replay(self):
        g, replay = Game(9), Game(9)
        probe = deepcopy(g)
        for style, crop in enumerate((np.s_[161:252, 48:139], np.s_[52:151, 305:404])):
            icons = set()
            for shape in range(3):
                for pattern in range(3):
                    for eyes in range(3):
                        probe.line[0] = (shape, pattern, eyes)
                        icons.add(probe.render(style)[crop].tobytes())
            self.assertEqual(len(icons), 27)
        while not g.done:
            action = reference(g)
            g.render(1).fill(0)
            g.render()
            g.step(action)
            replay.step(action)
            self.assertEqual(vars(g), vars(replay))
        for style in (1, 0):
            frame = g.render(style)
            self.assertEqual(frame.shape, (280, 450, 3))
            self.assertEqual(frame.dtype, np.uint8)
            np.testing.assert_array_equal(frame, replay.render(style))

    def test_recovery_and_limits(self):
        g = Game(7)
        for bad in (-1, 3, 0.5):
            with self.assertRaises(ValueError):
                g.step(bad)
        self.assertEqual(g.tick, 0)
        for _ in range(3):
            g.step((reference(g) + 1) % 3)
            self.assertIn("MISS", g.feedback)
            for style in (0, 1):
                g.render(style)
        while not g.done:
            g.step(reference(g))
        self.assertTrue(g.won)
        self.assertEqual(g.score, GOAL)
        with self.assertRaises(ValueError):
            g.step(0)
