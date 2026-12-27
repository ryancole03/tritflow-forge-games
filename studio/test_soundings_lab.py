"""Independent logic checks and a structured-state (not RGB) diagnostic player."""

import unittest
from itertools import combinations

import numpy as np

from studio.soundings_lab import (
    ACCUSE, ACTIONS, ASK_A, ASK_B, CHECK, Game, LIMIT, NEXT_ID, NEXT_MIC, PREV_ID,
    PREV_MIC, STRIKE,
)


def _consistent(game, kit):
    for (a, b), known, replies in zip(game.channels, game.rehearsal, game.replies):
        facts = (kit[a], kit[b], known)
        mismatches = {said != fact for said, fact in zip(replies, facts) if said is not None}
        if len(mismatches) > 1:
            return False
    return True


def _accuse(game, target):
    return ACCUSE if game.suspect == target else NEXT_ID


def reference(game) -> int:
    """Halve remaining kits by within-mic agreement, then orient the last pair."""
    live = [i for i, kit in enumerate(game.kits) if _consistent(game, kit)]
    if len(live) > 1 and game.credits:
        for i, (a, b) in enumerate(game.channels):
            if 2 * sum(game.kits[j][a] == game.kits[j][b] for j in live) == len(live):
                if game.mic != i:
                    return NEXT_MIC
                return ASK_A if game.replies[i][0] is None else ASK_B
        if game.credits >= 2:
            for i, (left, right, check) in enumerate(game.replies):
                if (left is not None or right is not None) and check is None:
                    return CHECK if game.mic == i else NEXT_MIC
    return _accuse(game, live[0])


def _blind_majority(game):
    """Vote per prop; skip ties and unknowns, minimise discrepancies, first ID wins ties."""
    votes = [0] * 5
    for pair, row in zip(game.channels, game.replies):
        for prop, said in zip(pair, row):
            if said is not None:
                votes[prop] += 1 if said else -1

    def errors(i):
        return sum((v > 0) != bit for bit, v in zip(game.kits[i], votes) if v)

    return min(range(len(game.kits)), key=errors)


def _finish(game, policy=reference):
    tape = []
    while not game.done:
        tape.append(policy(game))
        game.step(tape[-1])
    return tape


def _opposite(game):
    kit = game.kits[game._culprit]
    game._culprit = game.kits.index(tuple(not bit for bit in kit))
    game._inverted = tuple(not bit for bit in game._inverted)


class WitnessRoomTests(unittest.TestCase):
    def test_question_costs_record_and_recovery(self):
        g = Game(3)
        for action in (NEXT_ID, STRIKE, PREV_ID, PREV_MIC, NEXT_MIC):
            g.step(action)
        self.assertTrue(g.struck[1])
        self.assertEqual((g.mic, g.suspect, g.credits), (0, 0, 6))
        g.step(NEXT_ID)
        g.step(STRIKE)
        self.assertFalse(any(g.struck))
        g.step(ASK_B)
        g.step(ASK_B)
        self.assertEqual(g.credits, 5)
        self.assertEqual(g.score, 1)
        g.step(CHECK)
        truth = g.kits[g._culprit][g.channels[0][1]]
        self.assertEqual(g.replies[0][1] == truth, g.replies[0][2] == g.rehearsal[0])
        g.step(NEXT_MIC)
        g.step(CHECK)
        g.step(NEXT_MIC)
        g.step(CHECK)
        self.assertIsNone(g.replies[2][2])
        self.assertEqual(g.credits, 1)
        g.step(ASK_A)
        g.step(ASK_B)
        self.assertEqual(g.credits, 0)
        self.assertIsNone(g.replies[2][1])
        self.assertFalse(g.done)
        _finish(g, lambda state: _accuse(state, state._culprit))
        self.assertTrue(g.won)

    def test_illegal_timeout_and_final_tick(self):
        g = Game(7)
        for invalid in (-1, len(ACTIONS), 1.5, True):
            with self.assertRaises(ValueError):
                g.step(invalid)
        self.assertEqual(g.tick, 0)
        for last in (NEXT_MIC, ACCUSE):
            g = Game(7)
            g._culprit = 0
            for _ in range(LIMIT - 1):
                g.step(NEXT_MIC)
            self.assertFalse(g.done)
            g.step(last)
            self.assertTrue(g.done)
            self.assertEqual(g.won, last == ACCUSE)
            with self.assertRaises(RuntimeError):
                g.step(ACCUSE)

    def test_winning_witness_and_replay(self):
        starts = set()
        for seed in range(32):
            g = Game(seed)
            tape = _finish(g)
            self.assertTrue(g.won, (seed, tape))
            self.assertLessEqual(g.tick, 25)  # three mic searches, five answers, ID search and arrest
            self.assertEqual(tape.count(CHECK), 1)
            self.assertEqual(g.credits, 0)
            starts.add(g.channels)
            replay = Game(seed)
            for action in tape:
                replay.step(action)
            self.assertEqual(vars(g), vars(replay))
        self.assertGreater(len(starts), 1)

    def test_no_fixed_pair_of_interviews_but_both_branches_solvable(self):
        for seed in range(32):
            g = Game(seed)
            pairs = {min(kit, tuple(not bit for bit in kit)) for kit in g.kits}
            self.assertEqual(len(set(g.kits)), 8)
            self.assertEqual(len(pairs), 4)
            self.assertTrue(all(0 < sum(kit) < 5 for kit in pairs))
            relations = [tuple(kit[a] == kit[b] for kit in pairs) for a, b in g.channels]
            self.assertEqual(len(set(zip(*relations))), 4)
            for first, second in combinations(relations, 2):
                self.assertLess(len(set(zip(first, second))), 4)
            first = next(row for row in relations if sum(row) == 2)
            for branch in (True, False):
                i, j = [i for i, bit in enumerate(first) if bit == branch]
                self.assertTrue(any(row[i] != row[j] for row in relations))

    def test_reference_changes_followup_with_first_answer_relation(self):
        followups = {}
        for culprit in range(8):
            g = Game(19)
            g._culprit = culprit
            interviews = []
            while not g.done:
                action = reference(g)
                if action == ASK_A:
                    interviews.append(g.mic)
                g.step(action)
            self.assertTrue(g.won)
            first, second = interviews
            left, right, _ = g.replies[first]
            followups.setdefault((first, left == right), []).append(second)
        self.assertEqual(len({mic for mic, _ in followups}), 1)
        self.assertEqual(len(followups), 2)
        self.assertTrue(all(len(group) == 4 for group in followups.values()))
        a, b = followups.values()
        self.assertTrue(set(a).isdisjoint(b))

    def test_all_credibility_assignments_and_kit_choices(self):
        for culprit in range(8):
            for flags in range(32):
                g = Game(19)
                g._culprit = culprit
                g._inverted = tuple(bool(flags & (1 << i)) for i in range(5))
                _finish(g)
                self.assertTrue(g.won, (culprit, flags))

    def test_same_statements_opposite_check_defeats_blind_majority(self):
        # Three independent accounts of BELL, with a 2:1 vote. DOVE also saw HARP.
        left, right = Game(8), Game(8)
        for g in (left, right):
            singles = tuple(tuple(j == i for j in range(5)) for i in range(3))
            bases = singles + ((False, True, False, False, True),)
            g.kits = bases + tuple(tuple(not b for b in kit) for kit in bases)
            g.channels = ((0, 1), (1, 2), (2, 3), (3, 0), (0, 4))
            g._culprit = 2
            g._inverted = (True, False, True, True, False)
        _opposite(right)
        for action in (ASK_A, ASK_B, PREV_MIC, ASK_A, PREV_MIC, ASK_B, NEXT_MIC, NEXT_MIC):
            left.step(action)
            right.step(action)
        self.assertEqual(left.replies, right.replies)
        self.assertEqual(left.credits, 2)
        self.assertEqual(_blind_majority(left), 6)
        for style in (0, 1):
            np.testing.assert_array_equal(left.render(style), right.render(style))
        for g in (left, right):
            g.step(CHECK)
            g.step(NEXT_MIC)  # clear transient message; persistent evidence must still differ
        self.assertNotEqual(left.replies[0][2], right.replies[0][2])
        for style, (ys, xs) in enumerate(((slice(378, 399), slice(95, 116)),
                                          (slice(80, 118), slice(545, 584)))):
            self.assertFalse(np.array_equal(left.render(style)[ys, xs], right.render(style)[ys, xs]))
        self.assertEqual(_blind_majority(left), _blind_majority(right))
        self.assertEqual(sum(_blind_majority(g) == g._culprit for g in (left, right)), 1)
        for g in (left, right):
            _finish(g)
            self.assertTrue(g.won)
        self.assertNotEqual(left.suspect, right.suspect)

    def test_every_kit_slot_is_visible_in_both_layouts(self):
        g, other = Game(21), Game(21)
        other.kits = tuple(tuple(not bit for bit in kit) for kit in g.kits)
        for style in (0, 1):
            changed = np.any(g.render(style) != other.render(style), axis=2)
            for i in range(8):
                for j in range(5):
                    if style == 0:
                        x = 34 + 144 * (i % 4) + 25 * j
                        y = 136 + 108 * (i // 4) + (i * 3 % 4)
                    else:
                        x, y = 113 + 38 * j, 95 + 41 * i
                    self.assertTrue(changed[y-7:y+8, x-7:x+8].any(), (style, i, j))

    def test_styles_show_persistent_testimony_without_render_side_effects(self):
        for style, (ys, xs) in enumerate(((slice(335, 354), slice(95, 116)),
                                          (slice(99, 117), slice(354, 416)))):
            g, other = Game(13), Game(13)
            other._inverted = (not g._inverted[0], *g._inverted[1:])
            start = g.render(style)
            self.assertEqual(start.shape, (458, 600, 3))
            self.assertEqual(start.dtype, np.uint8)
            np.testing.assert_array_equal(start, other.render(style))
            start[:] = 0
            self.assertTrue(g.render(style).any())
            for action in (ASK_A, NEXT_MIC):
                g.step(action)
                other.step(action)
            self.assertFalse(np.array_equal(g.render(style)[ys, xs], other.render(style)[ys, xs]))
            untouched = Game(13)
            for action in (ASK_A, NEXT_MIC, ACCUSE):
                untouched.step(action)
            g.step(ACCUSE)
            self.assertEqual(vars(g), vars(untouched))
            np.testing.assert_array_equal(g.render(style), untouched.render(style))
            self.assertFalse(np.array_equal(g.render(style), g.render(1 - style)))


if __name__ == "__main__":
    unittest.main()
