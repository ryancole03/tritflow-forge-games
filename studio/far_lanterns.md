# Far Lanterns — prototype brief

You steer a string of lightships. A pilot beyond the weather controls the three
lock doors. You alone see the moving sandbank; the pilot alone knows which
winch is jammed. Learn the meaning of incoming light counts on sheltered
approaches, decide when to warn the pilot away from a channel, and get the
whole tow through before the diesel runs out. At relief the old agreement is
useless; rebuild it or go round. No clock.

Unlike a Two Crews-style fixed handoff, the same two lights can demand a
different turn after relief. Unlike best responding to a known Bluff Market
rival, this is a cooperative exchange: an unneeded warning now can prevent a
bad offer later, and an attempted passage can itself change the offer. Compare
paired starts with identical visible lights but swapped interpretations, and
identical passages with and without an early warning. These are strategy
comparisons, not ports or tests of historical games. Independent review, live
comparison and human play in both views remain open.

## At the helm

Each key takes one turn. In Rain glass, count the gold lights hanging above
the channel. A red cross marks the shoal; labels below it are ordered L/M/R.
In Echo scope the same incoming message is a large numeral at right. The tow
is the triangle with three barges; the cross on hatched returns blocks one
of the three bearings. Neither view shows the winch, door, next lock, or
pilot preference. The log pairs light counts with **observed** lanes, not
predictions. Question marks mean untested, not necessarily unknowable.

* **0 Scout**: nose up to the doors and return. Log the currently open lane.
  Costs 1 in the lee of a headland, 5 in exposed water.
* **1–3 Warn**: send that light count. The pilot avoids the lane it means
  **instead of** the previous warning, starting immediately. Check OPEN again!
  WARNED shows the current agreement. Price 1–3 per message.
* **4/5/6 Sail L/M/R**: passing through the open door without grounding costs
  1 and logs the correspondence. HIT replaces that price on failure (2 in
  lee, 9 exposed). Grounding leaves the pilot none the wiser. If you reach a
  closed boom, the pilot sees your turn, cancels the warning and tries to
  follow it. Another light isn't guaranteed: a broken winch may stop them.
* **7 Bypass**: pay 5 to tow round the cape. No new log entry or heading.

Clear lock 15 to win. Spending exactly the last fuel on arrival is fine;
running out earlier strands the convoy. Progress counts cleared locks.

## Generator and diagnostic reasoning (spoilers)

Each seed draws watches of four, five and six locks in shuffled order. The
first approach of each watch and one other are sheltered. The shoal shifts
once per watch, with at least two locks on each side of the change. Warning
prices on the two stretches sum to four. Each lock has an independently
jammed door. The far pilot chooses the usable unflagged lane nearest the last
passage or attempted gate (initially middle), breaking ties towards their
preferred bank. Each relief resets heading, warning and log and changes the
permutation. Sight never extends to future locks; the sweeps and rain are
decorative, independent of the private information.

The test reference reads only the same structured signal, shoal and log seen
on screen. Scout unknown offers unless two pairs already imply the third.
If the offer is on sand, echo its count as a warning, then read the reply.
Otherwise sail. This needs at most two scouts per watch (first costs 1),
one warning per stretch, and one passage per lock: 15 + 3 × (6 + 4) = 45
of 46 fuel under these rules. It is not a pixel policy or a claim about
human difficulty. Alternative lines: warn in advance, deliberately use a
cheap lee miss to redirect a pilot, or bypass an uncertain exposed late lock
rather than buy a scout. The log removes rote memory and echoing a bad offer
can work without mastering the entire dictionary. Budget slack varies;
playtest whether generous starts let players bypass too much negotiation.

`shortcut` assumes fixed 1=L, 2=M, 3=R with the same warning rule. Tests also
challenge all six frozen permutations. Only fixture construction and test
assertions inspect private conditions; neither controller sees them. These
checks do not rule out stronger shortcuts or establish a need for explicit
partner modelling.
