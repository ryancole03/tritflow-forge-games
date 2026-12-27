"""Structured-state diagnostics, not screen-reading controllers."""
import unittest
from copy import deepcopy

import numpy as np

from studio.wild_orchard import BARE, BLOOM, GREEN, LIMIT, RIPE, SHOOT, Game


def reference(g):
    """Reserve early drops for nests, then line up five-fruit peak crops."""
    if BARE in g.stage:
        return g.stage.index(BARE)
    if g.nests >= g.nest_goal and RIPE in g.stage:
        return 6 + g.stage.index(RIPE)
    bloom = [i for i in range(3) if g.stage[i] == BLOOM and g.crop[i] < g.need[i]]
    if g.nests + g.stage.count(GREEN) + g.stage.count(RIPE) < g.nest_goal and bloom:
        return 3 + min(bloom, key=lambda i: g.base[i])
    left = [n - c for n, c in zip(g.need, g.crop)]
    for i in bloom:
        if g.base[i] == 3 and (max(left) <= 3 or (left[i] > 3 and g.peak[i] == (g.tick + 2) % 4)):
            return 3 + i
    return next((i for i in bloom if g.base[i] == 1), 9)


def shortcut(g):
    """Take available fruit immediately, otherwise use the same gardener."""
    for i in range(3):
        if g.yield_now(i):
            return 6 + i
    return reference(g)


def play(g, policy):
    tape = []
    for _ in range(LIMIT):
        if g.done:
            break
        tape.append(policy(g))
        g.step(tape[-1])
    return tape


class WildOrchard(unittest.TestCase):
    def test_no_harvest_after_final_winter(self):
        g = Game(2)
        for _ in range(LIMIT):
            g.step(9)
        self.assertTrue(g.done)
        self.assertEqual([g.yield_now(i) for i in range(3)], [0, 0, 0])

    def test_same_green_crop_pick_peak_or_feed(self):
        g = Game(2)
        i = g.stage.index(GREEN)
        g.peak[i] = 1
        early, peak, birds = (deepcopy(g) for _ in range(3))
        for branch, actions in ((early, (6+i, 9)), (peak, (9, 6+i)), (birds, (9, 9))):
            for a in actions:
                branch.step(a)
            self.assertEqual(branch.stage[i], BLOOM)
        self.assertEqual([b.crop[i] for b in (early, peak, birds)], [1, 3, 0])
        self.assertEqual([b.nests for b in (early, peak, birds)], [0, 0, 1])
        for b in (peak, birds):
            b.step(3+i)
            b.step(9)
        self.assertEqual(birds.yield_now(i), peak.yield_now(i) + 2)

    def test_plant_then_prune_changes_delayed_yield(self):
        g = Game(7)
        i = g.stage.index(BARE)
        g.step(i)
        self.assertEqual(g.stage[i], SHOOT)
        g.step(3+i)  # Too early; flowering only now.
        self.assertEqual(g.stage[i], BLOOM)
        plain = deepcopy(g)
        g.step(i)
        plain.step(9)
        for b in (plain, g):
            b.step(3+i)
            self.assertEqual(b.yield_now(i), 1)
            b.step(9)
            b.step(6+i)
        self.assertEqual(g.crop[i], plain.crop[i] + 2)

    def test_plot_cues_in_both_views_without_clock_or_feedback(self):
        g = Game(1)
        i = g.stage.index(GREEN)
        for style in (0, 1):
            baseline = g.render(style)[36:230]
            for field, value in [('stage', RIPE), ('base', 3), ('crop', 2),
                                 ('peak', (g.peak[i] + 1) % 4)]:
                changed = deepcopy(g)
                getattr(changed, field)[i] = value
                self.assertFalse(np.array_equal(changed.render(style)[36:230], baseline), field)
            more = deepcopy(g)
            more.nests += 1
            self.assertFalse(np.array_equal(g.render(style)[:35], more.render(style)[:35]))

    def test_recovery_and_replay(self):
        for seed in range(12):
            g, replay = Game(seed), Game(seed)
            missed = 3 + g.stage.index(BARE)
            g.step(missed)
            tape = [missed] + play(g, reference)
            self.assertTrue(g.won, seed)
            for a in tape:
                replay.step(a)
            self.assertEqual(vars(g), vars(replay))
            for style in (1, 0):
                np.testing.assert_array_equal(g.render(style), replay.render(style))
            with self.assertRaises(ValueError):
                g.step(9)

    def test_matched_harvest_shortcut(self):
        for seed in range(32):
            patient, rushed = Game(seed), Game(seed)
            play(patient, reference)
            play(rushed, shortcut)
            self.assertTrue(patient.won, seed)
            self.assertEqual(rushed.tick, LIMIT)
            self.assertEqual(rushed.nests, 0)
            self.assertFalse(rushed.won)
