"""Structured public-state diagnostics, not RGB agents."""

from copy import deepcopy
import unittest

import numpy as np

from studio.frontier_exchange import ACTIONS, Game, LIMIT


def _allocate(g, notes):
    # Give tea to the remaining visits with the greatest advantage over silk.
    def value(v, good):
        i = g.queue[v]
        posted = g.prices[v // 3][good]
        if not notes or g.known[i] is None:
            return posted
        return posted + (4 if g.known[i] == good else g.other[i] or 0)

    gaps = [value(v, 0) - value(v, 1) for v in range(g.visit, 9)]
    return int(sum(x > gaps[0] for x in gaps) >= g.stock[0])


def shortcut(g):
    return 3 * _allocate(g, False)


def reference(g, opening=0):
    i = g.buyer
    fav = g.known[i]
    if g.day == 0:
        good = opening if fav is None else fav
        if g.stock[good]:
            return 3 * good + 2
    good = _allocate(g, True)
    if g.counter is not None and g.counter[0] == good:
        return 6
    if good == fav or (g.other[i] is None and LIMIT-g.tick > 9-g.visit and not g.counter):
        return 3 * good + 2
    return 3 * good + (g.other[i] or 0) // 2


def _finish(g, policy=reference):
    while not g.done:
        g.step(policy(g))
    return g.won


def _last_pair(first):
    g = Game(0)
    g.stock = [4, 5]
    g.prices = [(5, 5), (4, 6), (9, 4)]
    g.queue = [0, 1, 2, 0, 1, 2, 2, 0, 1]
    g.favorite = [first, 1-first, 0]
    g.extra = [0, 0, 0]
    # Two opening rejections, followed by a full day of selling silk.
    for fav in g.favorite[:2]:
        g.step(3 * (1-fav) + 2)
        g.step(3 * fav + 2)
    g.step(2)
    for _ in range(3):
        g.step(5)
        if g.counter:
            g.step(6)
    g.step(2)
    return g


class FrontierExchangeTest(unittest.TestCase):
    def test_counter_and_recovery(self):
        g = Game(17)
        g.favorite[g.buyer] = 1
        g.extra[g.buyer] = 2
        before = g.stock.copy()
        g.step(2)
        self.assertEqual((g.counter, g.stock, g.visit), ((0, 7), before, 0))
        self.assertEqual(g.other[g.buyer], 2)
        take, walk = deepcopy(g), deepcopy(g)
        take.step(6)
        self.assertEqual((take.stock[0], take.score), (before[0]-1, 7))
        walk.step(2)
        self.assertEqual((walk.visit, walk.score, walk.stock), (1, 0, before))
        g.step(5)
        self.assertEqual((g.stock[1], g.score), (before[1]-1, 9))
        self.assertIsNone(g.counter)

    def test_rejection_history_changes_winning_ask(self):
        for first in (0, 1):
            g = _last_pair(first)
            self.assertEqual((g.score, g.tick, g.visit, g.stock), (62, 11, 7, [1, 1]))
            self.assertEqual(reference(g), 3 * first + 2)
            wrong = deepcopy(g)
            wrong.step(3 * (1-first) + 2)
            self.assertFalse(_finish(wrong))
            self.assertTrue(_finish(g))
            self.assertEqual(g.score, 83)

    def test_shock_changes_stock_allocation(self):
        g = Game(0)
        g.queue = [0, 1, 2] * 3
        g.favorite, g.extra = [0, 1, 0], [0, 0, 0]
        g.stock = [4, 5]
        for action in (5, 2, 5, 2):
            g.step(action)
        self.assertEqual(g.stock, [2, 4])
        # Both tea fans return tomorrow. Save the last two units for the spike.
        g.prices = [(5, 5), (4, 6), (9, 4)]
        self.assertEqual(reference(g), 3)
        g.prices = [(5, 5), (9, 4), (4, 6)]
        self.assertEqual(reference(g), 2)

    def test_hidden_taste_then_visible_counter_and_notes(self):
        a, b = Game(25), Game(25)
        i = a.buyer
        a.favorite[i] = b.favorite[i] = 1
        a.extra[i], b.extra[i] = 0, 2
        for style in (0, 1):
            np.testing.assert_array_equal(a.render(style), b.render(style))
        for g in (a, b):
            g.step(2)
        for style, y in enumerate((155, 262)):
            self.assertFalse(np.array_equal(a.render(style)[y:y+12], b.render(style)[y:y+12]))
        for g in (a, b):
            g.step(5)
        for style, region in enumerate((np.s_[175:, :226], np.s_[34:100, :])):
            self.assertFalse(np.array_equal(a.render(style)[region], b.render(style)[region]))

    def test_replay_and_alternative_opening(self):
        for seed in range(16):
            a, b = Game(seed), Game(seed)
            while not a.done:
                action = reference(a)
                if seed == 0:
                    views = [a.render(0), a.render(1)]
                    for style in (1, 0):
                        np.testing.assert_array_equal(views[style], b.render(style))
                a.step(action)
                b.step(action)
                self.assertEqual(vars(a), vars(b))
            self.assertTrue(a.won)
            self.assertLessEqual(a.tick, LIMIT)
            self.assertTrue(_finish(Game(seed), lambda g: reference(g, 1)))
            self.assertFalse(_finish(Game(seed), shortcut))
            with self.assertRaises(RuntimeError):
                a.step(6)

    def test_controls_and_deadline(self):
        g = Game(1)
        for action in (-1, len(ACTIONS)):
            with self.assertRaises(ValueError):
                g.step(action)
        self.assertEqual(g.tick, 0)
        for _ in range(LIMIT):
            g.step(6)
        self.assertTrue(g.done)
        self.assertFalse(g.won)


def counter_only(g):
    """Ignore preferences, budget inventory by list price; always ask high then accept."""
    return 6 if g.counter is not None else 3 * _allocate(g, False) + 2
