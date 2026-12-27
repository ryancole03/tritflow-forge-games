"""Headless Studio sessions. One explicit action advances one tick, even for clock games.

python -m studio.arena run berry_basket --seed 7 8 --actions 1 0 2 --frames
python -m studio.arena check < replays.jsonl
python -m studio.arena run pocket_putt --seed 4 --actions 0 --rgb 1 > shot.ppm

A replay covers reset and every accepted step, including unfinished prefixes.
SHA-256 checks reproducibility of the public trace, not authorship or hidden state.
"""
import argparse
from copy import deepcopy
from hashlib import sha256
from importlib import import_module
import json
import sys
from typing import Sequence

import numpy as np

from studio.catalog import GAMES


def _canonical(record: dict) -> str:
    return json.dumps(record, sort_keys=True, separators=(',', ':'), allow_nan=False)


class Session:
    """One independent game. Set frames=True to hash both views at every tick."""

    def __init__(self, game: str, seed: int = 0, *, frames: bool = False):
        if type(game) is not str or game not in GAMES:
            raise ValueError('unknown Studio game')
        if type(frames) is not bool:
            raise ValueError('frames must be boolean')
        self._slug = game
        self._module = import_module(f'studio.{game}')
        self._frames = frames
        self._seed = seed
        self.reset()

    @property
    def metadata(self) -> dict:
        """Actions and styles are indexed from zero. There need not be a no-op."""
        m = self._module
        return dict(title=m.TITLE, help=m.HELP, limit=m.LIMIT, actions=list(m.ACTIONS),
                    neutral=getattr(m, 'NEUTRAL', None), styles=list(m.STYLES))

    @property
    def done(self) -> bool:
        return bool(self._game.done)

    @property
    def status(self) -> dict:
        g = self._game
        return dict(tick=int(g.tick), score=float(g.score), done=self.done, won=bool(g.won))

    def reset(self, seed: int | None = None) -> dict:
        """Restart at the current seed unless a replacement is supplied."""
        if seed is None:
            seed = self._seed
        if type(seed) is not int or seed < 0:
            raise ValueError('expected a nonnegative integer seed')
        self._game = self._module.Game(seed)
        self._seed = seed
        self._actions = []
        self._trace = []
        return self._record()

    def render(self, style: int = 0) -> np.ndarray:
        """Fresh HWC uint8 RGB, including on the terminal tick."""
        if type(style) is not int or style not in (0, 1):
            raise ValueError('expected style 0 or 1')
        image = self._game.render(style)
        if image.dtype != np.uint8 or image.ndim != 3 or image.shape[2] != 3:
            raise ValueError('expected HWC uint8 RGB')
        return image

    def _record(self) -> dict:
        state = self.status
        entry = state.copy()
        if self._frames:
            entry['rgb'] = []
            for style in (0, 1):
                image = self.render(style)
                entry['rgb'].append(dict(shape=list(image.shape), sha256=sha256(image.tobytes()).hexdigest()))
        self._trace.append(entry)
        return state

    def _validate(self, action: int) -> None:
        if self.done:
            raise ValueError('game over; reset before stepping')
        if type(action) is not int or not 0 <= action < len(self._module.ACTIONS):
            raise ValueError('invalid action index')

    def step(self, action: int) -> dict:
        self._validate(action)
        self._game.step(action)
        self._actions.append(action)
        return self._record()

    def replay(self) -> dict:
        """Return a detached JSON-ready record, not a reference to live history."""
        record = dict(version=1, game=self._slug, seed=self._seed, metadata=self.metadata,
                      frames=self._frames, actions=self._actions.copy(), trace=deepcopy(self._trace))
        record['sha256'] = sha256(_canonical(record).encode()).hexdigest()
        return record


class Batch:
    """Ordered independent sessions. None skips a slot without advancing its clock."""

    def __init__(self, starts: Sequence[tuple[str, int]], *, frames: bool = False):
        self.sessions = tuple(Session(game, seed, frames=frames) for game, seed in starts)

    def step(self, actions: Sequence[int | None]) -> list[dict]:
        if len(actions) != len(self.sessions):
            raise ValueError('expected one action or None per session')
        # Reject bad input before advancing any of the slots.
        for session, action in zip(self.sessions, actions):
            if action is not None:
                session._validate(action)
        return [s.status if a is None else s.step(a) for s, a in zip(self.sessions, actions)]


def verify_replay(record: dict) -> dict:
    """Regenerate all observations and the digest; raise ValueError on mismatch."""
    if not isinstance(record, dict) or not isinstance(record.get('actions'), list):
        raise ValueError('expected a Studio replay with an action list')
    session = Session(record.get('game'), record.get('seed'), frames=record.get('frames'))
    for action in record['actions']:
        session.step(action)
    if _canonical(session.replay()) != _canonical(record):
        raise ValueError('Studio replay mismatch')
    return session.status


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description='Headless local Studio games')
    commands = parser.add_subparsers(dest='command', required=True)
    run = commands.add_parser('run', help='emit one replay per seed as JSON lines')
    run.add_argument('game', choices=GAMES)
    run.add_argument('--seed', type=int, nargs='+', default=[0])
    run.add_argument('--actions', type=int, nargs='*', default=[], help='exact action indices, no padding')
    views = run.add_mutually_exclusive_group()
    views.add_argument('--frames', action='store_true', help='include both RGB hashes at every tick')
    views.add_argument('--rgb', type=int, choices=(0, 1), help='emit final view as binary PPM instead of a replay')
    commands.add_parser('check', help='verify replay JSON lines from stdin and emit final statuses')
    args = parser.parse_args(argv)
    try:
        if args.command == 'check':
            count = 0
            for count, line in enumerate(sys.stdin, 1):
                print(_canonical(verify_replay(json.loads(line))))
            if not count:
                parser.error('expected at least one replay')
            return
        if args.rgb is not None and len(args.seed) != 1:
            parser.error('--rgb requires a single seed')
        batch = Batch([(args.game, seed) for seed in args.seed], frames=args.frames)
        for action in args.actions:
            batch.step([action] * len(batch.sessions))
        for session in batch.sessions:
            if args.rgb is None:
                print(_canonical(session.replay()))
            else:
                rgb = session.render(args.rgb)
                height, width = rgb.shape[:2]
                sys.stdout.buffer.write(f'P6\n{width} {height}\n255\n'.encode() + rgb.tobytes())
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
