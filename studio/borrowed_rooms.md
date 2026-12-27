# Borrowed Rooms — studio prototype

**Question.** Can a courier plan with the *effects of its own route*? Two
cloisters borrow one another's exits. Repeated lamps and bell alcoves invite
ordinary first-person mapping. But the route that worked on foot may close
its own door when you carry the glass. Test the latches, remember the results
and choose where to leave the cargo. No model or training is involved.

## Play

One key per turn, 150 turns. 0 walks, 1/2 turn left/right, 3 backs up,
4 lifts or rests the flask, 5 pulls the local bell. Take the flask from bench
1 to any **lit** exit; step into it to deliver. Crossbars mean shut. W, C, E
are west, centre and east spurs of the northern hall; all three doors face
the approaching northbound courier. Read the compass, immediate side openings,
front contact and local inscription. The benches are numbered; each shows the
current light and its own last manual pull. Nothing marks a distant target
through walls. Scout empty-handed and count paces, including the exit step.

* Each bell swaps two lights and leaves the third alone. A pull changes
  the actual door, not just its display. Even a result like C>C tells you
  which two swap. The other bell can have different wiring.
* Pull only empty-handed at a bench. **Leaving a bench north with the flask
  pulls its bell automatically**, even when backing north. Other crossings,
  including side walks around the pressure strip, do not. You hear about
  the ring, not the result. It doesn't overwrite the manual test.
* Every successful carried pace spends one step. Zero left is safe until
  another pace breaks the glass. Resting it on either bench restores the
  full allowance and frees your hand. Turns, failed actions and walking empty
  use time but no glass steps. You can return to the other bell without it.
  Time out loses. Only delivery scores 100; intermediate score tracks rough
  northward glass progress and pickup, not distance to the correct door.

## Starts, strategies and counterexamples

A local seed generates two 4–6 pace bays with west, east or paired return
walks 2–4 paces off-axis. Walks meet in a transverse gallery at bench 2.
The north hall branches 3–4 paces either way. On ordinary starts, centre is another 2–5 paces;
one side requires 2–3 and the other 4. The allowance from rest is the second
bay plus the lateral span plus 3 or 4. Only the long side can exceed it;
when it does, at least one bell can move its light. On deep-water starts
(half in expectation), the allowance is second bay plus span plus two.
Only one of three exits is within reach and it starts dark. The two bells
connect the initial exit to it via the remaining light in one of two orders.
Scout to find the reachable door. You may need to leave the glass at bench 2
and walk back to the first bell before preparing the last crossing. Initial light and the
bells' fixed doors vary. Generation uses this feasibility argument, not a
catalogue of starts or a stored solution.

* A quick courier can cancel a north crossing with one manual pull, or use
  a shorter-than-budget side walk to preserve the light without a pull.
  A cautious one can scout, stage halfway, then choose a reachable exit.
  If the long side is out of range and fixed at bench 2, leave the glass
  there and go back to ring bench 1. A premature crossing can be reversed
  physically, but southbound movement doesn't undo its effect.
* The nearest simpler tasks are static corridor navigation and fetching a
  key. A wall follower may find a door but cannot rely on reaching it with
  enough steps or with the right light. A fixed tape also loses alignment
  when the bay lengths change. The stronger `shortcut(g)` knows the original
  lit exit, geometry and pose; it takes the initial shortest passage with
  a rest but never revises. Sometimes it works, e.g. when both rings cancel.
* In the controlled order test, W starts lit and the second bell swaps W/E.
  Rest then pull cancels the coming ring; pull then rest wastes the pull.
  Both reach the same-looking junction on the same tick with the same
  allowance, but the west route only works in the former. A separate paired
  intervention changes hidden wiring, yielding different probe observations
  and later identical views requiring opposite shortest turns. Committing
  all the way to the wrong spur leaves too little to cross to the other.
* `reference(g)` is a supplied, privileged diagnostic, not evidence of RGB
  play. It uses exact pose, geometry, glass state, stored bench observations
  and the current light even out of view (standing in for player memory).
  It probes both bells, predicts the next crossing from the observed swap,
  selects the shorter reachable outcome and can revisit the first bench.
  Neither policy reads the hidden wiring or searches per turn. The tests
  compare reset policies across seeds and also directly intervene on game
  states; interventions are not ordinary gameplay results.

## Presentation and limits

Original NumPy artwork: depth-buffered tile rays, inverse-perspective paving,
wall-clipped hanging bells and staged glass. The drowned cloister has coursed
masonry, brass courses, torches and round arches onto water. Etched folio
uses a wider lens, pointed lancets, engraved paving, crossed hatching and
lozenge seals. The compass and near-contact lettering supplement both.

Both use the same underlying projection technique and navigation grammar.
These are discrete turns with a predictable main spine, not unrestricted
3-D exploration. On ordinary starts a player can often cancel both rings without inference;
there is no claim every start needs probing. Check ordinary keyboard play,
legibility, shortcut frequency and recovery on fresh starts before deciding
whether the causal challenge earns a place. Not yet playtested or admitted.
