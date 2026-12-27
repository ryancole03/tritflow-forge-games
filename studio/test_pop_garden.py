"""Supplied diagnostic policies read plant state, not pixels or future beds."""
import unittest

import numpy as np

from studio.pop_garden import ACTIONS, Flower, Game, LIMIT


def reference(g):
    return min((i for i, f in enumerate(g.bed, 1) if f.stage(g.beat) == 'open'),
               default=0, key=lambda i: (g.bed[i-1].visit != g.beat + 1, g.bed[i-1].born))


def shortcut(g):
    return min((i for i, f in enumerate(g.bed, 1) if f.stage(g.beat) == 'open'),
               default=0, key=lambda i: g.bed[i-1].born)


def finish(g, policy):
    while not g.done:
        g.step(policy(g))


def landing(index):
    g = Game(29)
    g.bed[:] = [Flower(0, 1), Flower(1, 1), Flower(0, 0, decoy=True), Flower(2, 3), Flower(3, 3)]
    g.bed[index].visit = 2
    g.step(0)
    return g


class PopGardenTest(unittest.TestCase):
    def test_landing_reverses_order_without_changing_deadlines(self):
        for guard in (0, 1):
            g = landing(guard)
            self.assertEqual(shortcut(g), 1)
            self.assertEqual(reference(g), guard + 1)
            g.step(reference(g))
            g.step(reference(g))
            self.assertEqual((g.score, g.multiplier, g.bees), (3, 3, 3))
        slow = landing(1)
        slow.step(shortcut(slow))
        self.assertEqual(shortcut(slow), 0)
        slow.step(0)
        self.assertEqual((slow.score, slow.multiplier, slow.feedback), (1, 1, 'MISSED'))

    def test_bee_hit_and_missed_pair_recover(self):
        g = landing(1)
        g.step(1)
        g.step(2)
        self.assertEqual((g.feedback, g.bees, g.multiplier), ('BEE HIT', 2, 1))
        g.step(3)
        self.assertEqual(g.feedback, 'DECOY')
        g.step(0)
        finish(g, reference)
        self.assertTrue(g.won)
        for a in range(len(ACTIONS)):
            g = Game(18)
            g.step(a)
            finish(g, reference)
            self.assertTrue(g.won)

    def test_bee_loss_and_clock(self):
        g = Game(8)
        finish(g, lambda s: next((i for i, f in enumerate(s.bed, 1) if f.stage(s.beat) == 'bee'), 0))
        self.assertEqual((g.bees, g.won), (0, False))
        g = Game(8)
        finish(g, lambda _: 0)
        self.assertEqual((g.tick, g.won, g.score), (LIMIT, False, 0))
        with self.assertRaises(ValueError):
            g.step(0)

    def test_local_bee_stage_and_decoy_cues(self):
        for style, x, y in ((0, 49, 131), (1, 80, 102)):
            def patch(game, dy):
                return game.render(style)[y+dy-10:y+dy+11, x-16:x+17]
            high, free = landing(0), landing(1)
            self.assertFalse(np.array_equal(patch(high, -51), patch(free, -51)))
            self.assertTrue(np.array_equal(patch(high, 0), patch(free, 0)))
            high.step(0)
            free.step(0)
            normal = patch(free, 0)
            self.assertFalse(np.array_equal(patch(high, 0), normal))
            free.bed[0].decoy = True
            self.assertFalse(np.array_equal(patch(free, 0), normal))
            free.bed[0] = Flower(2, 3)
            self.assertFalse(np.array_equal(patch(free, 0), normal))

    def test_winning_physical_replay_and_changed_starts(self):
        tapes = set()
        for seed in range(8):
            g, copy = Game(seed), Game(seed)
            tape = []
            while not g.done:
                tape.append(reference(g))
                g.step(tape[-1])
            self.assertTrue(g.won)
            tapes.add(tuple(tape))
            for a in tape:
                copy.step(a)
            for style in (1, 0):
                np.testing.assert_array_equal(copy.render(style), g.render(style))
            self.assertEqual(vars(copy), vars(g))
        self.assertGreater(len(tapes), 1)
