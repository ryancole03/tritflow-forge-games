"""Development diagnostics. Supplied topology, building rules and direct state, not RGB."""

from itertools import permutations
import unittest

import numpy as np

from studio.paper_town import ACTIONS, Game, HALL, LIMIT, RED, SMOG, frontage


def streets():
    # Precompute connected street shapes and plant footprints, independent of seed.
    shapes = {frozenset({HALL})}
    for n in range(1, 6):
        shapes = {s | {i} for s in shapes for i in frontage(s)}
        if n < 3:
            continue
        for s in sorted(shapes, key=sorted):
            lots = frontage(s)
            plants = []
            for a, b in permutations(sorted(lots), 2):
                clean = lots - {a, b} - SMOG[a]
                if n > 3:
                    clean -= SMOG[b]
                if len(clean) >= 6:
                    plants.append((a, b, clean))
            if plants:
                yield s - {HALL}, lots, plants


STREETS = tuple(streets())


def district(g):
    for roads, lots, plants in STREETS:
        if roads & g.water or not g.stars <= lots:
            continue
        for a, b, clean in plants:
            if a in g.water or b in g.water or not g.stars <= clean:
                continue
            if len(clean - g.water) >= 6:
                return roads, lots - g.water, a, b, clean - g.water
    raise AssertionError('no legal subdivision')


def toward(g, i, action):
    if i % 5 != g.cursor % 5:
        return int(i % 5 > g.cursor % 5)
    if i != g.cursor:
        return 2 + int(i > g.cursor)
    return action


def build(g, roads, homes, a, b, infill=False):
    plan = {i: 4 for i in sorted(roads)}
    plants = {a: 6, b: 7 if len(roads) == 3 else 6}
    houses = {i: 5 for i in sorted(homes)}
    if infill:
        plan.update(houses)
        plan.update(plants)
    else:
        plan.update(plants)
        plan.update(houses)
    for i, k in plan.items():
        if g.buildings.get(i) != ACTIONS[k]:
            return toward(g, i, 8 if i in g.buildings else k)
    return 5


def reference(g):
    roads, _, a, b, clean = district(g)
    homes = g.stars | set(sorted(clean - g.stars)[:4])
    return build(g, roads, homes, a, b)


def shortcut(g):
    # Same excellent roads. Fill six lots first, then minimise harm without rezoning.
    roads, lots, _, _, _ = district(g)
    homes = g.stars | set(sorted(lots - g.stars)[:4])

    def damage(pair):
        a, b = pair
        dirty = SMOG[a] if len(roads) == 3 else SMOG[a] | SMOG[b]
        return len(dirty & g.stars), len(dirty & homes)

    a, b = min(permutations(sorted(lots - homes), 2), key=damage)
    return build(g, roads, homes, a, b, True)


def place(g, i, k):
    while g.cursor != i:
        g.step(toward(g, i, k))
    g.step(k)


def boulevard():
    g = Game(1)
    g.water, g.stars = {0, 1, 21, 24}, {6, 17}
    for i in (11, 10, 13):
        place(g, i, 4)
    place(g, 14, 6)
    for i in (5, 6, 7, 15, 16, 17):
        place(g, i, 5)
    return g


class PaperTown(unittest.TestCase):
    def test_same_roads_same_power_different_air_and_recovery(self):
        dirty, clean = boulevard(), boulevard()
        place(dirty, 8, 6)
        place(clean, 8, 7)
        self.assertEqual((dirty.roads, dirty.power), (clean.roads, clean.power))
        self.assertEqual(clean.live - dirty.live, {7})
        self.assertTrue(clean.won)
        self.assertFalse(dirty.done)
        for style, x, y in ((0, 191, 119), (1, 159, 98)):
            # A different roof / feeder node away from the changed generator and HUD.
            bad = dirty.render(style)[y-14:y, x-7:x+8]
            good = clean.render(style)[y-14:y, x-7:x+8]
            self.assertTrue((bad == RED).all(axis=2).any())
            self.assertFalse((good == RED).all(axis=2).any())
        dirty.step(8)
        place(dirty, 18, 7)
        self.assertTrue(dirty.won)
        self.assertEqual(dirty.coins, 0)

    def test_disconnect_and_restore(self):
        g = boulevard()
        self.assertEqual(len(g.live), 3)
        self.assertEqual(g.promises, 2)
        place(g, 13, 8)
        self.assertEqual((g.power, g.live, g.smoke), (0, set(), set()))
        g.step(4)
        self.assertEqual(len(g.live), 3)
        place(g, 8, 7)
        self.assertTrue(g.won)

    def test_budget_protection_and_timeout(self):
        g = boulevard()
        place(g, 6, 8)
        g.step(4)
        self.assertNotIn(6, g.buildings)
        place(g, 8, 7)
        place(g, 18, 6)
        self.assertNotIn(18, g.buildings)
        for _ in range(LIMIT-g.tick):
            g.step(0)
        self.assertTrue(g.done)
        self.assertFalse(g.won)
        with self.assertRaises(ValueError):
            g.step(1)

    def test_reference_replay_and_housing_first(self):
        losses = 0
        for seed in range(12):
            first, second, weak = Game(seed), Game(seed), Game(seed)
            tape = []
            while not first.done:
                tape.append(reference(first))
                first.step(tape[-1])
            self.assertTrue(first.won)
            for action in tape:
                second.step(action)
            self.assertEqual(vars(first), vars(second))
            if seed == 0:
                for style in (1, 0):
                    np.testing.assert_array_equal(first.render(style), second.render(style))
            while not weak.done:
                weak.step(shortcut(weak))
            losses += not weak.won
        self.assertGreater(losses, 0)


class StarFeedback(unittest.TestCase):
    def test_frontage_visible_under_star(self):
        g = Game(0)
        lot = min(g.stars)
        for style in (0, 1):
            g.served.discard(lot)
            before = g.render(style)
            g.served.add(lot)
            self.assertTrue(np.any(before != g.render(style)))
