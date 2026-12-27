"""Development diagnostics only. Both policies read exact state and stiffness."""

from copy import deepcopy
from itertools import combinations
import unittest

import numpy as np

from studio.load_choir import ACTIONS, Game, HELP, HIGH, LIMIT, LOW, stiffness, wear


def _loss(g, route, props, delay, timed):
    # One small linear system with the remaining load cases as columns.
    remaining = route[route.index(g.front):]
    loads = []
    for j, (r, f) in enumerate(zip(remaining, remaining[1:])):
        tick = g.tick + delay + j if timed else 1 - g.phase
        loads.append(g.force(tick, r, f))
    return wear(np.linalg.solve(stiffness(props), np.stack(loads, axis=1))).sum(axis=1)


def _prepare(g, timed):
    # Price candidate installations by work strokes plus crossing length.
    # Never branch on sequences of moves; only the unordered footings matter.
    options = []
    for route, sites in ((HIGH, (1, 2, 3, 4)), (LOW, (5, 6, 7, 8))):
        if route == LOW and g.props & {1, 4}:
            continue
        free = sorted((g.sockets - g.props).intersection(sites))
        for n in range(3 - len(g.props)):
            for add in combinations(free, n):
                for panel in range(1 + (route == LOW and g.panels)):
                    cost = len(route) - 1 + n + panel
                    if options and cost >= min(options)[0]:
                        continue
                    damage = _loss(g, route, g.props.union(add), n + panel, timed)
                    failures = [i for i in range(1, 9) if damage[i] >= g.life[i]]
                    if panel:
                        if len(failures) != 1 or failures[0] < 5 or damage[failures[0]] >= 20:
                            continue
                        options.append((cost, failures[0] + 5))
                    elif not failures:
                        options.append((cost, add[0] if add else 0))
    if options:
        return min(options)[1]
    # No static installation fits: hold the leading wheel and transfer a prop.
    if timed and {5, 6} <= g.sockets:
        for i in (5, 6):
            if i not in g.props:
                return i
        if g.panels:
            for i in (7, 8):
                if i not in g.sockets:
                    return i + 5
    return 0


def _policy(g, timed):
    if g.front == 0:
        return _prepare(g, timed)
    if g.front == 1:
        damage = _loss(g, HIGH, g.props, 0, timed)
        return 0 if (damage[1:9] < g.life[1:9]).all() else 9
    if timed and g.front == 6 and 6 in g.props:
        damage = _loss(g, LOW, g.props, 0, True)
        for i in (7, 8):
            if damage[i] >= g.life[i] and i in g.sockets - g.props:
                return 5 if 5 in g.props else i
    return 0


def reference(g) -> int:
    return _policy(g, True)


def shortcut(g) -> int:
    """Static cost: price both routes with fatigue but no aftershocks or reuse."""
    return _policy(g, False)


def _play(g, policy):
    while not g.done:
        g.step(policy(g))
    return g.won


def _scoured():
    g = Game(0)
    g.life[1:9] = (12, 4, 4, 12, 13, 4, 4, 4)
    g.balance, g.push, g.phase = 14, 'F', 1
    g.sockets = {1, 4, 5, 6, 8}
    return g


class LoadChoirTests(unittest.TestCase):
    def test_equilibrium_and_reactions(self):
        g = _scoured()
        g.step(5)
        g.step(0)
        g.step(9)
        # Independent force balance: 20 front under shock, 10 rear.
        d = g.sag
        self.assertAlmostEqual(18*d[5] + (2*d[5] - d[1] - d[6])/2, 20)
        self.assertAlmostEqual(4*d[1] + d[1] + d[1]-d[2] + (d[1]-d[5])/2, 10)
        reactions = sum((4 if i in (1, 4) else 2) * d[i] for i in range(1, 9))
        self.assertAlmostEqual(reactions + 16*d[5] + d[1] + d[4], 30)
        self.assertGreater(d[6], 0)
        self.assertEqual(g.life[5], 13)

    def test_recovery_blocked_turn_and_demolition(self):
        g = _scoured()
        g.life[1:9] = 20
        g.step(1)
        g.step(0)
        g.step(9)
        self.assertEqual((g.front, g.rear), (1, 0))
        g.step(1)
        self.assertFalse(g.props)
        g.step(9)
        self.assertEqual(g.front, 5)
        self.assertTrue(_play(g, lambda _: 0))

    def test_blocked_turn_forecasts_stationary_shock(self):
        for rear, front, prop, action in ((0, 1, 1, 9), (7, 8, 4, 0)):
            g = Game(13)
            g.front, g.rear, g.phase = front, rear, 0
            g.props = {prop}
            g.life[1:9] = 20
            before = g.life.copy()
            forecast = g._forecast(action)
            g.step(action)
            self.assertEqual((g.front, g.rear), (front, rear))
            lost = before - g.life
            expected = ' '.join(f'{i}-{lost[i]}' for i in range(1, 9) if lost[i])
            self.assertEqual(forecast, 'BLOCK ' + (expected or 'CLEAR'))

    def test_transfer_under_load(self):
        g = _scoured()
        g.life[5] = 11
        g.phase = 2  # 5 takes a direct hit after three dock operations
        self.assertFalse(_play(deepcopy(g), lambda _: 0))
        self.assertFalse(_play(deepcopy(g), shortcut))
        while not g.done and g.front != 6:
            g.step(reference(g))
        self.assertEqual(g.props, {5, 6})
        self.assertTrue(_play(g, reference))
        self.assertEqual(g.props, {6, 8})
        self.assertEqual(g.panels, 0)
        self.assertLess(g.life[5], 13)

    def test_same_sag_different_repair(self):
        for frail, other in ((7, 8), (8, 7)):
            g = _scoured()
            g.sockets = {1, 4, 5, 6}
            g.life[other] = 19
            for action in (5, 6, 0, 9, 0):
                g.step(action)
            # Exchange the two wear histories under identical live loads.
            twin = deepcopy(g)
            twin.life[frail], twin.life[other] = twin.life[other], twin.life[frail]
            np.testing.assert_array_equal(g.sag, twin.sag)
            for style in (0, 1):
                self.assertFalse(np.array_equal(g.render(style), twin.render(style)))
            for bridge in (g, twin):
                bridge.step(frail + 5)
                self.assertEqual(bridge.panels, 0)
                self.assertEqual(_play(bridge, lambda _: 0), bridge is g)

    def test_shock_beats_nominal_cost(self):
        g = _scoured()
        g.life[2:4] = (12, 18)
        g.phase = 2  # impulse on entry to 2
        self.assertFalse(_play(deepcopy(g), shortcut))
        self.assertTrue(_play(g, reference))

    def test_both_routes(self):
        g = _scoured()
        g.sockets.update((2, 3))
        for action in (2, 3, 0, 0, 0, 0, 0):
            g.step(action)
        self.assertTrue(g.won)
        self.assertTrue(_play(_scoured(), reference))

    def test_views_and_contract(self):
        self.assertLessEqual(len(HELP), 350)
        a, b = Game(1), Game(1)
        for bad in (-1, len(ACTIONS), True, 0.5):
            with self.assertRaises(ValueError):
                a.step(bad)
        self.assertEqual(a.tick, 0)
        for _ in range(LIMIT):
            a.step(14)
        self.assertTrue(a.done)
        self.assertFalse(a.won)
        with self.assertRaises(RuntimeError):
            a.step(0)
        for g in (a, b):
            views = [g.render(style) for style in (0, 1)]
            self.assertFalse(np.array_equal(*views))
            for style, view in enumerate(views):
                self.assertEqual(view.dtype, np.uint8)
                self.assertEqual(view.shape, (336, 528, 3))
                view[:] = 0
                self.assertTrue(g.render(style).any())

    def test_witness_and_visual_replay(self):
        for seed in range(8):
            a, b = Game(seed), Game(seed)
            while not a.done:
                action = reference(a)
                self.assertIs(type(action), int)
                a.step(action)
                b.step(action)
                np.testing.assert_array_equal(a.life, b.life)
                if a.tick == 3 or a.done:
                    for style in (1, 0):
                        np.testing.assert_array_equal(a.render(style), b.render(style))
            self.assertTrue(a.won, seed)
