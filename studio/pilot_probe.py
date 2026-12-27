"""Can a public-state pilot treat the partner as a passive signpost?"""
from random import Random
from time import monotonic, sleep
from studio import far_lanterns as game
from studio.review import play


def pilot(g, warn=False):
    # Never decode a reply by looking at the actual lock. Deduce the last
    # entry by exclusion. Take the detour instead of making an unsafe guess.
    notes = g.notes.copy()
    if notes.count('?') == 1:
        notes[notes.index('?')] = next(c for c in game.LANES if c not in notes)
    reply = notes[g.signal - 1]
    if reply == '?':
        return 0
    lane = game.LANES.index(reply)
    if lane != g.shoal:
        return 4 + lane
    return g.signal if warn else 7


if __name__ == '__main__':
    results = []
    for seed in Random(41290).sample(range(5000000, 6000000), 256):
        t = monotonic()
        results.append([play(game, seed, lambda g: pilot(g, w))[0] for w in (False, True)])
        sleep(.5 * (monotonic() - t))
    print('passive / warning:', *map(sum, zip(*results)))
