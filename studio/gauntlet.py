"""Development probes for expansion games. Supplied policies, not visual learners."""
from collections import Counter
from importlib import import_module
import json
import random
import sys
import time

from studio.catalog import GAMES
from studio.review import play, check


def probe(slug, count=128):
    if slug not in GAMES[9:]:
        raise ValueError('expected an expansion game')
    m = import_module('studio.' + slug)
    test = import_module('studio.test_' + slug)
    totals = Counter()
    outcomes = Counter()
    commands = Counter()
    previous = []
    lengths = []
    for i, seed in enumerate(random.Random(34260).sample(range(20000000, 21000000), count)):
        begin = time.monotonic()
        win, tape, trace = play(m, seed, test.reference, True)
        weak = play(m, seed, test.shortcut)[0]
        again = iter(tape)
        check(play(m, seed, lambda _: next(again), True) == (win, tape, trace), (slug, seed))
        totals.update(reference=win, shortcut=weak, gain=win > weak, loss=win < weak)
        commands.update(tape)
        lengths.append(len(tape))
        if i < 16:
            previous.append(tape)
        else:
            # Pick the most common opening plan on a disjoint prefix only.
            if i == 16:
                common = Counter(previous).most_common(1)[0][0]
            outcomes['blind'] += play(m, seed, lambda g: common[min(g.tick, len(common)-1)])[0]
        time.sleep((time.monotonic() - begin) * .5)
    print(json.dumps(dict(game=slug, n=count, **totals, blind=outcomes['blind'], blind_n=count-16,
                          used=sorted(commands), lengths=[min(lengths), max(lengths)])), flush=True)


if __name__ == '__main__':
    for game in sys.argv[1:] or GAMES[9:]:
        probe(game)


def additional():
    """Post-review challenges on independent starts, not admission tests."""
    for slug, key in [('cloud_hopper','fixed_route'), ('orbit_breaker','sweep'),
                      ('tangle_tail','no_cut'), ('dust_circuit','camp'), ('deep_salvage','cache_only'),
                      ('wildering','sunshine'), ('odd_machine','survey'),
                      ('frontier_exchange','counter_only')]:
        m = import_module('studio.' + slug)
        t = import_module('studio.test_' + slug)
        alt = (lambda g: t.reference(g, cuts=False)) if key == 'no_cut' else getattr(t, key)
        totals = Counter()
        for seed in random.Random(7812).sample(range(31000000, 32000000), 256):
            start = time.monotonic()
            win = play(m, seed, t.reference)[0]
            other = play(m, seed, alt)[0]
            totals.update(reference=win, alternative=other, gain=win>other, loss=win<other)
            time.sleep(.5*(time.monotonic()-start))
        print(slug, key, dict(totals), flush=True)
    from studio import parcel_panic as game, test_parcel_panic as test
    grouped = Counter()
    for seed in random.Random(7812).sample(range(31000000, 32000000), 256):
        start = time.monotonic()
        wide = any(abs(box.offset) > 2 for box in game.Game(seed).cargo)
        grouped[wide, 'n'] += 1
        for policy in (test.self_balance, test.reference):
            grouped[wide, policy.__name__] += play(game, seed, policy)[0]
        time.sleep(.5*(time.monotonic()-start))
    print('parcel_panic', dict(grouped))


def repair(slug):
    """Diagnostic only: can a single altered action rescue reference losses?

    Search uses eventual outcome and is not a playable policy. Verify the first
    successful tape by replay without invoking the controller.
    """
    from copy import deepcopy
    m = import_module('studio.'+slug)
    reference = import_module('studio.test_'+slug).reference
    counts = Counter()
    for draw, lo, n in [(260113,100000,48), (34260,20000000,128)]:
        for seed in random.Random(draw).sample(range(lo, 1000000 if n==48 else 21000000),n):
            start = time.monotonic()
            won, tape, _ = play(m, seed, reference)
            time.sleep((time.monotonic()-start)*.5)
            if won:
                continue
            counts['failed'] += 1
            states = []
            g = m.Game(seed)
            for action in tape:
                states.append(deepcopy(g))
                g.step(action)
            for i in reversed(range(len(tape))):
                start = time.monotonic()
                for a in range(len(m.ACTIONS)):
                    if a == tape[i]:
                        continue
                    b = deepcopy(states[i])
                    b.step(a)
                    commands = list(tape[:i])+[a]
                    while not b.done:
                        commands.append(int(reference(b)))
                        b.step(commands[-1])
                    if b.won:
                        check(play(m,seed,lambda x:commands[x.tick])[:2]==(1,tuple(commands)),seed)
                        counts['rescued'] += 1
                        break
                time.sleep((time.monotonic()-start)*.5)
                if b.won:
                    break
    print(slug,dict(counts),flush=True)
