"""White-box interventions; both policies below use only visible instruments."""

import unittest
from copy import deepcopy
from dataclasses import replace
from itertools import permutations

import numpy as np

from studio.far_lanterns import ACTIONS, HELP, LANES, LIMIT, LOCKS, Game


def reference(g) -> int:
    """Read the current log. Pay for unresolved offers, infer the last by exclusion."""
    lane = g.notes[g.signal - 1]
    if lane == '?':
        if g.notes.count('?') > 1:
            return 0
        lane = next(ch for ch in LANES if ch not in g.notes)
    if lane == LANES[g.shoal]:
        return g.signal  # warn the pilot about the very lane they offered
    return 4 + LANES.index(lane)


def _fixed(g, code):
    lane = code[g.signal - 1]
    return g.signal if lane == g.shoal else 4 + lane


def shortcut(g) -> int:
    """Same steering and warning rule, but assume one light always means left, etc."""
    return _fixed(g, (0, 1, 2))


def _finish(g, policy):
    while not g.done:
        g.step(policy(g))
    return g.won


def _pair_start(seed, code, jam, shoal=2):
    # Intervene on the first watch without touching the policy or painting.
    g = Game(seed)
    route = list(g._route)
    for i, lock in enumerate(route):
        if i and lock.relief:
            break
        route[i] = replace(lock, code=code, bias=0)
    route[0] = replace(route[0], jam=jam, shoal=shoal)
    route[1] = replace(route[1], jam=1, shoal=shoal)
    g._route = tuple(route)
    g.watch = 0
    g._arrive()
    return g


class FarLanternsTests(unittest.TestCase):
    def test_paid_scout_and_relief(self):
        for seed in range(8):
            g = Game(seed)
            self.assertTrue(g.lee)
            signal = g.signal
            g.step(0)
            self.assertEqual((g.tick, g.fuel, g.score), (1, LIMIT-1, 0))
            self.assertIn(g.notes[signal-1], LANES)
            cost = g.tariff
            g.step(signal)
            self.assertNotEqual(g.signal, signal)
            self.assertEqual(g.fuel, LIMIT-1-cost)
            while g.watch == 1:
                g.step(7)
            self.assertEqual(g.watch, 2)
            self.assertEqual(g.warning, 0)
            self.assertEqual(g.notes, ['?'] * 3)
            self.assertNotEqual(g._route[g.score-1].code, g._route[g.score].code)

    def test_same_light_opposite_orders(self):
        for seed in range(2):
            left = _pair_start(seed, (0, 1, 2), jam=1)
            middle = _pair_start(seed, (1, 0, 2), jam=0)
            self.assertEqual((left.signal, middle.signal), (1, 1))
            self.assertEqual(shortcut(left), shortcut(middle))
            for style in (0, 1):
                np.testing.assert_array_equal(left.render(style), middle.render(style))
            for g in (left, middle):
                self.assertEqual(reference(g), 0)
                g.step(0)
            self.assertEqual((reference(left), reference(middle)), (4, 5))
            for style in (0, 1):
                self.assertFalse(np.array_equal(left.render(style), middle.render(style)))
            wrong = deepcopy(middle)
            wrong.step(shortcut(wrong))
            self.assertEqual(wrong.score, 0)
            for g in (left, middle):
                g.step(reference(g))
                self.assertEqual(g.score, 1)

    def test_warning_changes_next_offer_despite_identical_passage(self):
        for seed in range(3):
            # Bank across L: either tell the partner now or just scout M.
            a = _pair_start(seed, (0, 1, 2), jam=2, shoal=0)
            b = deepcopy(a)
            a.step(1)
            b.step(0)
            self.assertEqual((a.signal, b.signal), (2, 2))
            for g in (a, b):
                g.step(5)
                self.assertEqual(g.score, 1)
            # M is jammed here. An unwarned pilot prefers L, not knowing it's sand.
            self.assertEqual((a.signal, b.signal), (3, 1))
            a.step(6)
            b.step(4)
            self.assertEqual((a.score, b.score), (2, 1))
            self.assertEqual(b.event, 'HIT SAND')

    def test_gate_miss_teaches_heading_and_recovers(self):
        for seed in range(6):
            g = _pair_start(seed, (0, 1, 2), jam=2)
            self.assertEqual(g.signal, 2)
            g.step(4)
            self.assertEqual((g.event, g.signal, g.fuel), ('HIT BOOM', 1, LIMIT-2))
            g.step(4)
            self.assertEqual((g.score, g.notes[0]), (1, 'L'))
            self.assertTrue(_finish(g, reference))

    def test_budget_and_action_contract(self):
        self.assertLessEqual(len(HELP), 350)
        for seed in range(2):
            g = Game(seed)
            for bad in (-1, len(ACTIONS), 1.5):
                with self.assertRaises(ValueError):
                    g.step(bad)
            self.assertEqual(g.tick, 0)
            self.assertFalse(_finish(g, lambda game: 7))
            self.assertEqual((g.score, g.fuel), (LIMIT//5, 0))
            with self.assertRaises(RuntimeError):
                g.step(0)

    def test_adaptation_against_every_fixed_dictionary(self):
        starts = range(32)
        for seed in starts:
            g = Game(seed)
            self.assertTrue(_finish(g, reference))
            self.assertEqual(g.score, LOCKS)
            self.assertLessEqual(g.tick, LIMIT)
        for code in permutations(range(3)):
            wins = sum(_finish(Game(seed), lambda g: _fixed(g, code)) for seed in starts)
            self.assertLess(wins, len(starts))

    def test_visible_cues_and_replay(self):
        for seed in range(2):
            g, replay = Game(seed), Game(seed)
            for style in (0, 1):
                initial = g.render(style)
                self.assertEqual((initial.shape, initial.dtype), ((330, 520, 3), np.uint8))
                for field in ('shoal', 'signal', 'lee', 'tariff', 'warning'):
                    changed = deepcopy(g)
                    value = getattr(g, field)
                    if field == 'lee':
                        value = not value
                    elif field == 'shoal':
                        value = (value + 1) % 3
                    else:
                        value = value % 3 + 1
                    setattr(changed, field, value)
                    self.assertFalse(np.array_equal(initial, changed.render(style)), field)
                initial[:] = 0
                np.testing.assert_array_equal(g.render(style), replay.render(style))
            while not g.done:
                action = reference(g)
                g.render(g.tick % 2)
                g.step(action)
                replay.step(action)
                self.assertEqual(vars(g), vars(replay))
            self.assertTrue(g.won)
            for style in (0, 1):
                np.testing.assert_array_equal(g.render(style), replay.render(style))


if __name__ == '__main__':
    unittest.main()
