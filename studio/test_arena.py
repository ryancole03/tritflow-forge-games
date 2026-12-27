"""Headless checks against two original Studio games, without game policies."""
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
from io import BytesIO, StringIO, TextIOWrapper
import json
import unittest
from unittest.mock import patch

import numpy as np

from studio import arena, berry_basket, pocket_putt


class StudioArena(unittest.TestCase):
    def test_reset_metadata_and_lazy_views(self):
        with patch.object(berry_basket.Game, 'render', side_effect=AssertionError('unexpected render')):
            session = arena.Session('berry_basket', 7)
            start = session.replay()
            self.assertEqual(session.metadata['actions'], ['Left', 'Stay', 'Right'])
            self.assertEqual(session.metadata['neutral'], 1)
            self.assertEqual(session.step(0)['tick'], 1)
            self.assertEqual(session.reset(), start['trace'][0])
            self.assertEqual(session.replay(), start)
            self.assertNotIn('rgb', start['trace'][0])
            session.reset(12)
            self.assertEqual(session.replay(), arena.Session('berry_basket', 12).replay())
        reference = berry_basket.Game(12)
        reference.step(2)
        session.step(2)
        before = session.replay()
        for style in (0, 1):
            image = session.render(style)
            self.assertEqual(image.dtype, np.uint8)
            np.testing.assert_array_equal(image, reference.render(style))
            image[:] = 0
            np.testing.assert_array_equal(session.render(style), reference.render(style))
        self.assertEqual(session.replay(), before)

    def test_reject_invalid_inputs_without_advancing(self):
        with patch.object(arena, 'import_module') as load:
            with self.assertRaises(ValueError):
                arena.Session('test_arena')
            load.assert_not_called()
        session = arena.Session('pocket_putt')
        start = session.replay()
        for action in (-1, 3, False, 1.0, '1'):
            with self.assertRaises(ValueError):
                session.step(action)
        for seed in (-1, True, 0.5):
            with self.assertRaises(ValueError):
                session.reset(seed)
        with self.assertRaises(ValueError):
            session.render(2)
        self.assertEqual(session.replay(), start)

    def test_mixed_batch_skips_and_termination(self):
        batch = arena.Batch([('berry_basket', 8), ('pocket_putt', 9), ('berry_basket', 8)])
        left, putt, right = batch.sessions
        self.assertIsNone(putt.metadata['neutral'])
        for actions in ([1], [1, 3, 0]):
            with self.assertRaises(ValueError):
                batch.step(actions)
        self.assertEqual(left.status['tick'], 0)
        reference = pocket_putt.Game(9)
        for _ in range(pocket_putt.LIMIT):
            reference.step(0)
            states = batch.step([1, 0, None])
            self.assertEqual(states[1], dict(tick=reference.tick, score=reference.score,
                                             done=reference.done, won=reference.won))
            if reference.done:
                break
        self.assertTrue(putt.done)
        self.assertEqual(right.status['tick'], 0)
        final = putt.replay()
        self.assertEqual(arena.verify_replay(final), putt.status)
        with self.assertRaises(ValueError):
            batch.step([0, 1, 2])
        self.assertEqual(left.status['tick'], reference.tick)
        batch.step([None, None, 2])
        self.assertEqual(putt.replay(), final)
        self.assertEqual(right.status['tick'], 1)
        putt.reset()
        self.assertFalse(putt.done)
        self.assertEqual(left.status['tick'], reference.tick)

    def test_frame_replay_covers_reset_and_each_view(self):
        session = arena.Session('pocket_putt', 2, frames=True)
        reference = pocket_putt.Game(2)
        while not session.done:
            session.step(1)
        record = json.loads(json.dumps(session.replay()))
        self.assertEqual(len(record['trace']), len(record['actions']) + 1)
        for tick, state in enumerate(record['trace']):
            if tick:
                reference.step(1)
            for style in (0, 1):
                rgb = reference.render(style)
                self.assertEqual(state['rgb'][style], dict(shape=list(rgb.shape),
                                 sha256=sha256(rgb.tobytes()).hexdigest()))
        self.assertEqual(arena.verify_replay(record), session.status)
        with patch.object(pocket_putt.Game, 'render', return_value=np.zeros_like(rgb)):
            with self.assertRaises(ValueError):
                arena.verify_replay(record)
        record['trace'][0]['rgb'][0]['sha256'] = 'altered'
        self.assertNotEqual(session.replay(), record)
        with self.assertRaises(ValueError):
            arena.verify_replay(record)

    def test_reject_digest_tampering_and_rehashed_false_trace(self):
        session = arena.Session('berry_basket', 6)
        session.step(1)
        record = session.replay()
        for change in ({'seed': None}, {'version': 2}, {'actions': [0]}, {'sha256': '0' * 64}):
            with self.assertRaises(ValueError):
                arena.verify_replay(record | change)
        record.pop('sha256')
        record['trace'][0]['score'] = 100.0
        payload = json.dumps(record, sort_keys=True, separators=(',', ':')).encode()
        record['sha256'] = sha256(payload).hexdigest()
        with self.assertRaises(ValueError):
            arena.verify_replay(record)

    def test_cli_json_lines_and_rgb(self):
        with redirect_stdout(StringIO()) as output:
            arena.main(['run', 'berry_basket', '--seed', '7', '8', '--actions', '0', '2'])
        lines = output.getvalue()
        self.assertEqual([json.loads(line)['seed'] for line in lines.splitlines()], [7, 8])
        with patch('sys.stdin', StringIO(lines)), redirect_stdout(StringIO()) as checked:
            arena.main(['check'])
        self.assertEqual([json.loads(line)['tick'] for line in checked.getvalue().splitlines()], [2, 2])
        with patch('sys.stdin', StringIO('{}\n')), redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit) as error:
                arena.main(['check'])
            self.assertNotEqual(error.exception.code, 0)
        with TextIOWrapper(BytesIO()) as stream, redirect_stdout(stream):
            arena.main(['run', 'pocket_putt', '--rgb', '1'])
            rgb = pocket_putt.Game(0).render(1)
            h, w = rgb.shape[:2]
            self.assertEqual(stream.buffer.getvalue(), f'P6\n{w} {h}\n255\n'.encode() + rgb.tobytes())


class CatalogueReplay(unittest.TestCase):
    def test_mixed_complete_batch(self):
        from studio.catalog import GAMES
        import random
        rng = random.Random(1212)
        batch = arena.Batch([(name, 43812) for name in GAMES])
        sessions = batch.sessions
        specs = [s.metadata for s in sessions]
        self.assertEqual(len({x['title'] for x in specs}), len(GAMES))
        for meta in specs:
            self.assertEqual(len(set(meta['styles'])), 2)
        for _ in range(max(x['limit'] for x in specs)):
            if all(s.done for s in sessions):
                break
            batch.step([None if s.done else rng.randrange(len(x['actions']))
                        for s, x in zip(sessions, specs)])
        for s in sessions:
            with self.subTest(title=s.metadata['title']):
                self.assertTrue(s.done)
                self.assertEqual(arena.verify_replay(s.replay()), s.status)
                for style in (0, 1):
                    self.assertGreater(s.render(style).size, 0)
