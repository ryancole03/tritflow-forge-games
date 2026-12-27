"""Wildering feasibility diagnostic with privileged access to the entire weather deck."""
from copy import copy, deepcopy
import unittest

from studio.wildering import ACTIONS, Game, LIMIT


_JOBS = range(len(ACTIONS))
_EXPOSURE = {'SUN': 0, 'GALE': 2, 'SNOW': 1}


def _state(g):
    return g.life, g.food, g.bush, g.wood, g.axe, g.roof


def _advance(state, sky, job):
    """Independent one-night transition, including blocked jobs and fatal nights."""
    life, food, bush, wood, axe, roof = state
    if job == 0 and sky != 'SNOW':
        picked = min(bush, 4, 6 - food)
        food += picked
        bush -= picked
    elif job == 1 and sky != 'SNOW' and wood < 6:
        wood = min(6, wood + (4 if axe else 1))
        axe = max(0, axe - 1)
    elif job == 2 and wood >= 2 and roof < 4:
        wood -= 2
        roof = min(4, roof + 2)
    elif job == 3 and wood and axe < 2:
        wood -= 1
        axe = 2
    elif job == 4 and life < 4 and food >= 2:
        food -= 1
        life += 1

    food -= 1
    roof -= _EXPOSURE[sky]
    life += min(0, food) + min(0, roof)
    if sky == 'SUN':
        bush = min(6, bush + 2)
    return max(0, life), max(0, food), bush, wood, axe, max(0, roof)


def _survivors(g):
    """Return the surviving frontier, retaining one witness per store combination."""
    initial = _state(g)
    frontier = {initial[1:]: (initial[0], ())}
    for sky in g.weather[g.tick:LIMIT]:
        following = {}
        for stores, (life, path) in frontier.items():
            state = (life, *stores)
            for job in _JOBS:
                result = _advance(state, sky, job)
                if not result[0]:
                    continue
                # More life with identical stores can follow any surviving suffix.
                # Even if full life skips a stew, it only saves food. With equal
                # wood/axe/roof, every job preserves componentwise >= on life,
                # food and bush: extra food can only reduce how much is picked,
                # and a newly affordable stew still leaves at least one meal.
                key = result[1:]
                if key not in following or result[0] > following[key][0]:
                    following[key] = (result[0], path + (job,))
        frontier = following
        if not frontier:
            break
    return frontier


def solve(g: Game) -> tuple[int, ...] | None:
    """Return a replay-verified winning suffix, or None if none exists. Leave g intact."""
    if g.done:
        return () if g.won else None
    survivors = _survivors(g)
    if not survivors:
        return None
    stores, (life, path) = next(iter(survivors.items()))
    replay = copy(g)
    for job in path:
        replay.step(job)
    if not replay.won or _state(replay) != (life, *stores):
        raise AssertionError('Wildering witness did not reproduce its predicted win')
    return path


class SurvivalTests(unittest.TestCase):
    def test_tiny_prefixes_against_unpruned_game_tree(self):
        for weather, state in [
            (('SUN', 'SUN', 'SUN', 'GALE'), (3, 4, 6, 0, 0, 0)),
            (('GALE', 'SNOW', 'SUN', 'GALE'), (2, 2, 4, 5, 1, 3)),
            (('SUN', 'SNOW', 'GALE', 'SNOW'), (1, 1, 2, 2, 0, 0)),
        ]:
            for length in range(1, len(weather) + 1):
                with self.subTest(weather=weather, length=length):
                    # Place each prefix at the end so Game.step judges the win.
                    g = Game(0)
                    g.tick = LIMIT - length
                    g.weather[g.tick:] = weather[:length]
                    g.life, g.food, g.bush, g.wood, g.axe, g.roof = state
                    branches = [g]
                    for sky in weather[:length]:
                        children = []
                        for parent in branches:
                            for job in _JOBS:
                                child = copy(parent)
                                child.step(job)
                                self.assertEqual(_advance(_state(parent), sky, job), _state(child))
                                if child.life:
                                    children.append(child)
                        branches = children
                    # A skipped stew can change final stores, but pruning must
                    # preserve feasibility and the best achievable life total.
                    expected = max((child.life for child in branches if child.won), default=0)
                    actual = max((life for life, _ in _survivors(g).values()), default=0)
                    self.assertEqual(actual, expected)
                    self.assertEqual(solve(g) is not None, bool(expected))

    def test_beyond_visible_forecast_and_terminal_states(self):
        g = Game(1)
        g.tick = LIMIT - 6
        g.weather[g.tick:] = ['SNOW'] * 5 + ['SUN']
        g.life, g.food, g.wood, g.roof = 2, 5, 0, 4
        before = deepcopy(g)
        path = solve(g)
        self.assertEqual(vars(g), vars(before))
        self.assertIsInstance(path, tuple)
        self.assertEqual(len(path), 6)
        for job in path:
            g.step(job)
        self.assertTrue(g.won)
        self.assertEqual(solve(g), ())

        before.weather[-1] = 'SNOW'
        self.assertIsNone(solve(before))
        while not before.done:
            before.step(0)
        self.assertFalse(before.won)
        self.assertIsNone(solve(before))
