"""Structured-state diagnostics; neither controller reads pixels or a saved solution."""
from itertools import permutations
import unittest

import numpy as np

from studio.signal_garden import ACTIONS, Game, LIMIT, OPS


def _patch(g, plan):
    if g.modules == plan:
        return 4
    current, want = g.modules[g.selected], plan[g.selected]
    return next((i+1 for i in range(3) if current[i] != want[i]), 0)


def reference(g):
    # Supplied topology prior: both valves can use X on the left. Factor traces
    # independently through each candidate mixer, not a search over move tapes.
    for a, b in permutations(range(3), 2):
        for gate, op in enumerate(OPS):
            mix = op(g.sensors[a], g.sensors[b])
            valves = {f(mix, s): (3, j, k) for j, f in enumerate(OPS)
                      for k, s in enumerate(g.sensors)}
            if all(goal in valves for goal in g.need):
                return _patch(g, [(a, gate, b), *(valves[v] for v in g.need)])
    raise AssertionError('no shared factor')


def shortcut(g):
    # Best direct sensor per bed by total matching samples, using A AND A as a wire.
    best = [min(range(3), key=lambda i: (g.sensors[i] ^ goal).bit_count()) for goal in g.need]
    return _patch(g, [g.modules[0], *((i, 0, i) for i in best)])


def _finish(g, policy):
    while not g.done:
        g.step(policy(g))
    return g.won


def _fixture():
    g = Game(0)
    g.sensors = (0xAA, 0xCC, 0xF0)
    g.need = (0xF8, 0x78)  # (A AND B) OR C, (A AND B) XOR C
    return g


class SignalGardenTests(unittest.TestCase):
    def test_same_first_sample_different_automation(self):
        bad, good = _fixture(), _fixture()
        good.modules[1:] = [(3, 1, 2), (3, 2, 2)]
        for g in (bad, good):
            g.step(4)
            self.assertEqual((g.streak, g.sample), (1, 1))
            g.step(4)
        self.assertEqual((bad.streak, bad.sample), (0, 1))
        self.assertEqual((good.streak, good.sample), (2, 2))
        # Changing only X changes both beds, with the same source streams.
        good.step(2)
        self.assertEqual(good.streak, 0)
        self.assertEqual(good.signals()[4:], [0xFE, 0x1E])
        self.assertTrue(_finish(good, reference))
        self.assertTrue(_finish(bad, reference))

    def test_alternate_wiring_and_skip(self):
        g = _fixture()
        g.modules = [(1, 0, 0), (2, 1, 3), (2, 2, 3)]
        g.step(4)
        g.step(5)
        self.assertEqual((g.streak, g.sample), (0, 2))
        for _ in range(8):
            g.step(4)
        self.assertTrue(g.won)
        self.assertEqual(g.score, 24)
        with self.assertRaises(ValueError):
            g.step(4)

    def test_direct_wires_and_single_gates_insufficient(self):
        for seed in range(12):
            g = Game(seed)
            raw = {op(a, b) for op in OPS for a in g.sensors for b in g.sensors}
            self.assertFalse(set(g.need) <= raw)
            self.assertFalse(_finish(g, shortcut))
            self.assertEqual(g.tick, LIMIT)
            self.assertTrue(_finish(Game(seed), reference))

    def test_visible_goals_selection_and_fault(self):
        for style, trace, controls in ((0, np.s_[50:250, 240:], np.s_[26:252, :236]),
                                       (1, np.s_[158:254, 224:], np.s_[26:155, :])):
            g = _fixture()
            base = g.render(style)
            g.need = (g.need[0] ^ 1, g.need[1])
            changed = g.render(style)
            self.assertFalse(np.array_equal(base[trace], changed[trace]))
            self.assertFalse(np.array_equal(base[:26, :100], changed[:26, :100]))
            np.testing.assert_array_equal(base[controls], changed[controls])
            g.step(0)
            self.assertFalse(np.array_equal(base[controls], g.render(style)[controls]))

    def test_replay_and_recovery(self):
        for first in range(len(ACTIONS)):
            a, b = Game(19), Game(19)
            while not a.done:
                action = first if not a.tick else reference(a)
                a.step(action)
                b.step(action)
                self.assertEqual(vars(a), vars(b))
            self.assertTrue(a.won)
            for style in (1, 0):
                frame = a.render(style)
                self.assertEqual(frame.shape, (280, 448, 3))
                self.assertEqual(frame.dtype, np.uint8)
                np.testing.assert_array_equal(frame, b.render(style))
                frame[:] = 0
                self.assertTrue(a.render(style).any())


class ActionType(unittest.TestCase):
    def test_float_rejected_before_mutation(self):
        game = Game(23)
        initial = game.render(0)
        with self.assertRaises(ValueError):
            game.step(1.0)
        self.assertEqual(game.tick, 0)
        np.testing.assert_array_equal(initial, game.render(0))
