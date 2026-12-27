"""Supplied state controls for Tangle Tail, not RGB players."""
import unittest

import numpy as np

from studio.tangle_tail import ACTIONS, DIRS, GOAL, H, LIMIT, W, Game


def _moves(g):
    x, y = g.body[0]
    for a, (dx, dy) in enumerate(DIRS, 1):
        p = x + dx, y + dy
        if 0 <= p[0] < W and 0 <= p[1] < H and p not in g.blocks and p not in g.body[:-1]:
            yield a, p


def shortcut(g):
    """Chase whichever ring is closest, avoiding immediate crashes."""
    return min(((min(abs(x-u) + abs(y-v) for u, v in g.rings), a)
                for a, (x, y) in _moves(g)), default=(0, 0))[1]


def reference(g, cuts=True):
    """Trace a circuit of the two hems; take cuts preserving cyclic order."""
    top = [(x, y) for x in range(W) for y in ((2, 1, 0) if x % 2 == 0 else (0, 1, 2))]
    path = top + [(x, H - 1 - y) for x, y in reversed(top)]
    index = {p: i for i, p in enumerate(p for p in path if p not in g.blocks)}
    n = len(index)
    # Only one direction visits the chain from tail to head in under one lap.
    span = sum((index[a] - index[b]) % n for a, b in zip(g.body, g.body[1:]))
    sign = 1 if span < n else -1

    def ahead(p):
        return sign * (index[p] - index[g.body[0]]) % n

    if not cuts:
        return min((ahead(p), a) for a, p in _moves(g))[1]
    limit = min(ahead(g.body[-1]), *(ahead(p) for p in g.rings))
    return max((ahead(p), a) for a, p in _moves(g) if ahead(p) <= limit)[1]


def _corner(bait):
    g = Game(0)
    g.blocks = {(x, y) for y in (0, 5) for x in (4, 5, 8, 9)}
    g.body = [(2, 0), (2, 1), (1, 1), (1, 2), (2, 2), (3, 2), (3, 1), (4, 1)]
    g.rings = {(3, 0) if bait else (6, 3), (0, 0)}
    return g


class TangleTailTests(unittest.TestCase):
    def test_nearest_ring_plugs_only_exit(self):
        for a in range(len(ACTIONS)):
            g = _corner(True)
            self.assertEqual(shortcut(g), 2)
            g.step(2)
            self.assertEqual((g.score, len(g.body), g.body[-1]), (1, 9, (4, 1)))
            g.step(a)
            self.assertTrue(g.done and not g.won)
        g = _corner(False)
        g.step(2)
        self.assertEqual(g.body[-1], (3, 1))
        g.step(3)  # Follow the tail out through that very square.
        self.assertFalse(g.done)
        self.assertEqual(g.body[0], (3, 1))
        self.assertEqual(len(set(g.body)), 8)

    def test_detour_and_coast(self):
        for action in (0, 2, 4):
            g = _corner(True)
            g.step(4)
            g.step(action)
            self.assertEqual((g.body[0], g.score), ((0, 0), 1))
            g.step(3)
            self.assertFalse(g.done)

    def test_visible_cues(self):
        for style in (0, 1):
            g = _corner(True)
            a = g.render(style)
            b = _corner(False).render(style)
            self.assertGreater(np.count_nonzero(a[27:69, 141:183] != b[27:69, 141:183]), 200)
            # Compare the two ends, a knot, a ring, blocker and empty ground.
            cells = [g.body[0], g.body[-1], g.body[1], (3, 0), (4, 0), (1, 0)]
            self.assertEqual(len({a[27+42*y:69+42*y, 15+42*x:57+42*x].tobytes()
                                  for x, y in cells}), len(cells))
            g.step(2)
            self.assertFalse(np.array_equal(a[:24, :240], g.render(style)[:24, :240]))
            g.step(3)
            self.assertFalse(np.array_equal(a[:24, 260:], g.render(style)[:24, 260:]))

    def test_time_and_rejection(self):
        g = Game(1)
        for bad in (-1, len(ACTIONS)):
            with self.assertRaises(ValueError):
                g.step(bad)
        self.assertEqual(g.tick, 0)
        g.tick = LIMIT - 1
        g.step(0)
        self.assertTrue(g.done and not g.won)
        with self.assertRaises(ValueError):
            g.step(0)

    def test_witness_and_replay(self):
        wins = 0
        for seed in range(8):
            g, replay = Game(seed), Game(seed)
            while not g.done:
                a = reference(g)
                g.step(a)
                replay.step(a)
                self.assertEqual((g.body, g.rings, g.done), (replay.body, replay.rings, replay.done))
                self.assertEqual(len(set(g.body)), 8 + g.score)
                if g.tick == 1 or g.done:
                    left = [g.render(0), g.render(1)]
                    for style in (1, 0):
                        np.testing.assert_array_equal(left[style], replay.render(style))
            wins += g.won
            self.assertEqual(g.score == GOAL, g.won)
        self.assertGreaterEqual(wins, 7)
