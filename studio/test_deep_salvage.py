"""Privileged, hand-written structured-state pilots. No image sensing or rollouts."""
import unittest

import numpy as np

from studio.deep_salvage import Game, LIMIT


def _steer(g, target):
    # Hold on the target row for horizontal corrections, then grab at zero trim.
    if g.cargo == 2:
        return 4 if g.trim >= 0 else 0
    x, depth = target
    direction = (depth > g.depth) - (depth < g.depth)
    if direction > g.trim:
        return 3
    if direction < g.trim:
        return 4
    if x != g.x:
        return 1 if x < g.x else 2
    return 0 if direction else 5


def reference(g):
    if g.cargo:
        return _steer(g, g.crates[-2])  # middle wreck after the first pickup
    left, right, (mid, depth), _ = g.crates

    def extra(site):
        # Only sideways steps that don't fit into the descent cost extra.
        # The first grab drops a row without any sideways motion.
        x, d = site
        return (max(0, abs(x-g.x) - (d-g.depth))
                + max(0, abs(mid-x) - (depth-d-1)))

    target = min((left, right), key=extra)
    # After Flood, check the direct dive. If short, take the refill and
    # reprice both shelves next tick, including a possible crossing.
    if g.depth == 1 and 2*depth + 5 + extra(target) > g.air + 1:
        target = g.caches[0]
    return _steer(g, target)


def cache_only(g):
    # Follow the opening refill, stay on its side, then aim for the middle.
    if g.cargo:
        return _steer(g, g.crates[-2])
    x = g.caches[0][0] if g.x == 5 else g.x
    return _steer(g, g.crates[0 if x < 5 else 1])


def shortcut(g):
    # Same trim control but start with the deepest prize. Minimise extra
    # sideways travel on the return, allowing diagonals both ways.
    if not g.cargo:
        return _steer(g, g.crates[-1])
    return _steer(g, min(g.crates, key=lambda p: abs(g.x-p[0]) + p[1]))


def _finish(g, pilot):
    while not g.done:
        g.step(pilot(g))
    return g.won


class DeepSalvageTest(unittest.TestCase):
    def test_grab_then_vent_and_recover(self):
        g = Game(12)
        g.crates = [(2, 4), (8, 4), (3, 6), (9, 11)]
        # Sink past the first crate, vent twice, return and grab on the rise.
        for action in (3, 1, 1, 1, 0, 4, 4, 5):
            g.step(action)
        self.assertEqual((g.x, g.depth, g.cargo, g.trim), (2, 4, 1, 0))
        self.assertTrue(_finish(g, reference))

    def test_last_breath_depends_on_trim(self):
        for trim in (0, 1):
            g = Game(3)
            g.cargo, g.depth, g.air, g.ballast = 2, 1, 1, trim - 2
            g.step(4)
            self.assertTrue(g.done)
            self.assertEqual(g.won, trim == 0)
            self.assertEqual(g.depth, trim)

    def test_refill_once_even_on_last_breath(self):
        g = Game(4)
        x, _ = g.caches[0]
        g.air = 2
        g.step(3)
        g.step(1 if x < 5 else 2)
        self.assertEqual((g.air, g.depth), (9, 2))
        g.step(4)
        self.assertEqual((g.air, g.depth), (8, 2))

    def test_shelf_route_and_shortcuts(self):
        for seed in range(128):
            self.assertTrue(_finish(Game(seed), reference), seed)
        for pilot in (shortcut, cache_only):
            self.assertTrue(any(not _finish(Game(seed), pilot) for seed in range(128)))

    def test_same_refill_different_shelf_crossing(self):
        for left, turn in ((2, 1), (0, 2)):
            for pilot in (reference, cache_only):
                g = Game(9)
                g.air = 20
                g.crates = [(left, 8), (10, 8), (6, 10), (9, 11)]
                g.caches = [(4, 2), (5, 11)]
                g.step(pilot(g))
                g.step(pilot(g))
                self.assertEqual((g.x, g.depth, g.air), (4, 2, 27))
                self.assertEqual(pilot(g), turn if pilot is reference else 1)
                self.assertEqual(_finish(g, pilot), pilot is reference or left == 2)

    def test_cache_location_changes_safe_opening(self):
        for side in (1, 2):
            g = Game(9)
            g.air = 20
            g.crates = [(0, 4), (10, 4), (5, 7), (5, 11)]
            g.caches = [(4 if side == 1 else 6, 2), (0, 8)]
            g.step(3)
            self.assertEqual(reference(g), side)
            g.step(1)  # same left-side commitment in both worlds
            self.assertEqual(_finish(g, reference), side == 1)

    def test_cues_both_views(self):
        for style in (0, 1):
            g = Game(6)
            initial = g.render(style)
            g.ballast = 1
            self.assertFalse(np.array_equal(initial[:30, 320:], g.render(style)[:30, 320:]))
            x, d = g.crates.pop()
            patch = np.s_[40+18*d:49+18*d, 30+38*x:41+38*x]
            self.assertFalse(np.array_equal(initial[patch], g.render(style)[patch]))
            g.x, g.depth = g.crates[0]
            ready = g.render(style)
            g.crates.pop(0)
            self.assertFalse(np.array_equal(ready[255:, :104], g.render(style)[255:, :104]))

    def test_replay(self):
        a, b = Game(17), Game(17)
        while not a.done:
            action = reference(a)
            a.step(action)
            b.step(action)
            self.assertEqual(vars(a), vars(b))
        self.assertTrue(a.won)
        self.assertLessEqual(a.tick, LIMIT)
        for style in (1, 0):
            np.testing.assert_array_equal(a.render(style), b.render(style))
        with self.assertRaises(ValueError):
            a.step(0)
