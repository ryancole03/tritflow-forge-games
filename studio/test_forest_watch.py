"""Supplied state/rules diagnostics; no RGB inference or policy state."""
import unittest

import numpy as np

from studio.forest_watch import ACTIONS, Game, Guard, LIMIT, NEUTRAL


def _align(y, target):
    return 3 if y > target else 4 if y < target else 2


def shortcut(g):
    """Rush the closest opening, ignoring patrols, then head for the flag."""
    if g.x == 15:
        return _align(g.y, g.flag)
    if g.x % 5 >= 2:
        return 2
    wall = g.x // 5 * 5 + 2
    gaps = (y for y in range(8) if (wall, y) not in g.trees)
    return _align(g.y, min(gaps, key=lambda y: abs(y - g.y)))


def reference(g):
    """Read exact grass, patrol bounds, position and heading; use known timing."""
    if g.x == 15:
        return _align(g.y, g.flag)
    guard = g.guards[g.x // 5]
    if g.x % 5 == 0:
        return _align(g.y, next(y for x, y in g.grass if x == g.x + 1))
    if g.x % 5 != 1 or guard.lure:
        return 2
    if guard.top > 0:  # Both gaps are permanently watched; lure away from our row.
        return 6 if g.y == guard.top + 1 else 5
    # Four samples along the reflected track: both ends of each of three steps.
    for t, radius in enumerate((2, 2, 1, 1)):
        y = 7 - abs((guard.y + t * guard.direction) % 14 - 7)
        if abs(y - g.y) <= radius:
            return NEUTRAL
    return 2


def _crossing():
    g = Game(5)
    g.guards[0] = Guard(4, 2, 2, 5, 1)
    g.trees = {(2, y) for y in range(8) if y not in (3, 4)}
    g.grass = {(1, 3), (3, 4)}
    g.x, g.y = 1, 3
    return g


class ForestWatch(unittest.TestCase):
    def test_paired_rush_and_wrong_end(self):
        rush, up, down = _crossing(), _crossing(), _crossing()
        rush.step(shortcut(rush))
        self.assertEqual((rush.seen, rush.x), (1, 0))
        for g, toss in ((up, 5), (down, 6)):
            g.step(toss)
            self.assertEqual((g.stones, g.guards[0].lure), (1, 4))
            for _ in range(3):
                g.step(2)
        self.assertEqual((up.seen, up.x), (1, 0))
        self.assertEqual((down.seen, down.x), (0, 4))
        down.step(2)
        self.assertEqual((down.x, down.guards[0].lure), (5, 0))

    def test_cover_occlusion_and_visible_cues(self):
        for style in (0, 1):
            g = _crossing()
            g.x = 0
            g.guards[0].y = 3
            before = g.render(style)
            self.assertFalse(g.exposed(1, 1))  # ray hits tree in row 2
            self.assertFalse(g.exposed(1, 3))  # grass hides in open gap
            g.trees.remove((2, 2))
            g.grass.clear()
            after = g.render(style)
            for row in (1, 3):
                self.assertTrue(g.exposed(1, row))
                cells = np.s_[28*(row+1):28*(row+2), 28:56]
                self.assertFalse(np.array_equal(before[cells], after[cells]))
            guard = np.s_[112:140, 112:140]
            g.guards[0].direction = -1
            self.assertFalse(np.array_equal(after[guard], g.render(style)[guard]))
            g.guards[0].lure = 4
            self.assertFalse(g.exposed(1, 3))
            self.assertFalse(np.array_equal(after[cells], g.render(style)[cells]))

    def test_guard_moves_into_range_and_recovery(self):
        g = _crossing()
        g.x, g.y = 4, 4
        self.assertFalse(g.exposed(g.x, g.y))
        g.step(NEUTRAL)
        self.assertEqual((g.seen, g.x), (1, 0))
        while g.x < 5 and not g.done:
            g.step(reference(g))
        self.assertEqual((g.seen, g.x), (1, 5))

    def test_witness_replay_and_other_gap(self):
        for seed in range(12):
            left, right, other, rush = (Game(seed) for _ in range(4))
            while not left.done:
                action = reference(left)
                if left.tick in (0, 3):
                    for style in (1, 0):
                        left.render(style)[:] = 0
                        np.testing.assert_array_equal(left.render(style), right.render(style))
                left.step(action)
                right.step(action)
                self.assertEqual(vars(left), vars(right))
            self.assertTrue(left.won, seed)
            self.assertEqual(left.seen, 0)
            while not other.done:
                # Approach the ungrassed gap instead, throwing one step earlier.
                a = reference(other)
                if other.x < 15 and other.x % 5 == 0:
                    guard = other.guards[other.x // 5]
                    if guard.top:
                        row = next(y for x, y in other.grass if x == guard.x - 1)
                        a = _align(other.y, row)
                        if a == 2 and not guard.lure:
                            a = 6 if row == guard.top + 1 else 5
                other.step(a)
            self.assertTrue(other.won, seed)
            while not rush.done:
                rush.step(shortcut(rush))
            self.assertEqual(rush.seen, 2)

    def test_input_bounds_and_timeout(self):
        g = Game(0)
        for bad in (-1, len(ACTIONS), 1.5):
            with self.assertRaises(ValueError):
                g.step(bad)
        self.assertEqual(g.tick, 0)
        for _ in range(LIMIT):
            g.step(NEUTRAL)
        self.assertTrue(g.done and not g.won)
        with self.assertRaises(RuntimeError):
            g.step(NEUTRAL)
