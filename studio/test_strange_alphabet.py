"""Structured-page diagnostics, not RGB policies."""

import unittest

import numpy as np

from studio.strange_alphabet import ACTIONS, Game, LIMIT


def _enter(game, words):
    n = len(game.draft)
    if tuple(game.draft) != words[:n]:
        return 6
    return words[n] if n < 3 else 7


def _translate(game):
    # Repetitions reveal each role's column even before any sign is named.
    pictures, spellings = zip(*game.examples)

    def pattern(column):
        return tuple(column.index(word) for word in column)

    positions = {pattern(column): i for i, column in enumerate(zip(*pictures))}
    order = [positions[pattern(column)] for column in zip(*spellings)]
    lexicon = {picture[role]: sign for picture, words in game.examples
               for role, sign in zip(order, words)}
    return tuple(lexicon[game.target[role]] for role in order)


def reference(g):
    return _enter(g, _translate(g))


def shortcut(g):
    _, words = max(g.examples, key=lambda row: sum(a == b for a, b in zip(row[0], g.target)))
    return _enter(g, words)


class StrangeAlphabetTest(unittest.TestCase):
    def test_new_phrases_and_replay(self):
        for seed in range(12):
            game, copy = Game(seed), Game(seed)
            targets = []
            while not game.done:
                if not game.draft:
                    self.assertNotIn(game.target, dict(game.examples))
                    targets.append(game.target)
                    self.assertNotIn(_translate(game), dict(game.examples).values())
                move = reference(game)
                game.step(move)
                copy.step(move)
                self.assertEqual((game.examples, game.target, game.score, game.draft),
                                 (copy.examples, copy.target, copy.score, copy.draft))
            for page in (targets[:3], targets[3:]):
                self.assertTrue(any(s[::-1] in page for s in page))
            self.assertTrue(game.won and copy.won)
            self.assertEqual(game.tick, 24)
            with self.assertRaises(ValueError):
                game.step(0)

    def test_reverse_roles_and_repair(self):
        g = Game(23)
        solved = {}
        while g.target[::-1] not in solved:
            solved[g.target] = _translate(g), [g.render(i) for i in (0, 1)]
            for _ in range(4):
                g.step(reference(g))
        old, before = solved[g.target[::-1]]
        self.assertCountEqual(_translate(g), old)
        self.assertNotEqual(_translate(g), old)
        for i, (x, y) in enumerate(((368, 88), (374, 148))):
            region = np.s_[y-13:y+14, x-54:x+55]
            self.assertFalse(np.array_equal(before[i][region], g.render(i)[region]))
        for action in old:
            g.step(action)
        filled = [g.render(i) for i in (0, 1)]
        score = g.score
        g.step(7)
        self.assertEqual(g.message, 'TRY AGAIN')
        self.assertEqual(g.score, score)
        for i in (0, 1):
            self.assertFalse(np.array_equal(filled[i][:24, 345:], g.render(i)[:24, 345:]))
        while not g.done:
            g.step(reference(g))
        self.assertTrue(g.won)

    def test_visible_alphabet_and_examples(self):
        for style in (0, 1):
            g = Game(4)
            frame = g.render(style)
            self.assertEqual(frame.shape, (284, 456, 3))
            self.assertEqual(frame.dtype, np.uint8)
            self.assertFalse(np.shares_memory(frame, g.render(style)))
            x, y = (336, 195) if style else (330, 165)
            masks = set()
            for sign in range(6):
                g.step(sign)
                key = 31 + 56*sign
                written = g.render(style)[y-10:y+11, x-10:x+11].max(axis=2) < 120
                printed = frame[253:274, key-10:key+11].max(axis=2) < 120
                np.testing.assert_array_equal(written, printed)
                masks.add(written.tobytes())
                g.step(6)
            self.assertEqual(len(masks), 6)
            # Alter only example evidence, not the query or keyboard.
            g.examples[0], g.examples[1] = g.examples[1], g.examples[0]
            self.assertFalse(np.array_equal(frame[26:119], g.render(style)[26:119]))

    def test_invalid_and_whole_phrase_control(self):
        g = Game(5)
        for invalid in (-1, len(ACTIONS)):
            with self.assertRaises(ValueError):
                g.step(invalid)
        self.assertEqual(g.tick, 0)
        while not g.done:
            g.step(shortcut(g))
        self.assertEqual((g.tick, g.score, g.won), (LIMIT, 0, False))
