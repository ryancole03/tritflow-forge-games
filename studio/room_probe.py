"""Geometry-aware cancellation: no inference from the first bell or wiring."""
from random import Random
from time import monotonic, sleep
from studio import borrowed_rooms as rooms
from studio.test_borrowed_rooms import _deliver, HANDLE, PULL
from studio.review import play


def cancel(g):
    a, b = g.benches
    if g.cargo == a:
        return HANDLE
    if g.cargo is None:
        if g.pos == b and g.steps < g.capacity:
            return HANDLE
        return _deliver(g, g.lit)
    if g.tests[1] is None:
        return PULL
    # After pulling once, leaving north restores the lamp seen on arrival.
    return HANDLE


if __name__ == '__main__':
    outcomes = []
    for seed in Random(41290).sample(range(6000000, 7000000), 256):
        t = monotonic()
        outcomes.append(play(rooms, seed, cancel)[0])
        sleep(.5 * (monotonic() - t))
    print('cancel second bell:', sum(outcomes), '/', len(outcomes))
