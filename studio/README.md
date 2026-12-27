# Local playtest: Quick play and longer games

From the parent of `studio/`, using Python 3.10+, NumPy and Tk with a working display:

```sh
python -B -m studio.play
```

Select a game in the Game menu. Add `--game borrowed_rooms --seed 12` to the command above to open a specific scenario directly. Begin paused. Click controls or use the keys printed next to them. V switches the artwork on the same state and pauses the clock. R restarts, N changes seed. When a clock is shown, P runs the adjustable clock; Esc pauses. A clock tick without a command uses the neutral input (the world can still move). Try the first run without reading the design notes, which contain spoilers.

## Start here

The first three games have no clock. Try **Berry Basket** first; one key advances one row.

* [Berry Basket](berry_basket.md): 0 left, 1 stay, 2 right. Catch fruit and avoid thorns.
* [Mirror Moth](mirror_moth.md): tap either key while watching, then repeat the flashes with 0 and 1.
* [Pocket Putt](pocket_putt.md): 0 soft, 1 medium, 2 hard. Get the ball into the cup in four shots.

## Longer games

* [Witness Room](soundings_lab.md): interrogate unreliable witnesses. Do all eight IDs, truth tests and unanswered questions read clearly?
* [Wind Loom](sailcloth.md): tack around shoals. Can you distinguish the wind source from the direction of motion and notice wind reversals?
* [Glassworks](foundry_line.md): keep multiple heat windows open without double booking a machine. Can you tell a locked press from a batch too cold to press?

* [Load Choir](load_choir.md): move a load across a structure. Is weakening support visible early enough to act?
* [Far Lanterns](far_lanterns.md): coordinate with another pilot in fog. Can you tell whether a signal was understood?
* [Borrowed Rooms](borrowed_rooms.md): carry fragile cargo in first person. Can you distinguish connected spaces and tell what a latch changed?

## Expansion guide

Select by difficulty in the browser. Click a title below for its rules and known shortcuts.

| Game | Difficulty | Decision | Views |
|---|---|---|---|
| [Cloud Hopper](cloud_hopper.md) | Elementary | Time takeoff from moving ledges | Pixel Peaks / Lift Works |
| [Orbit Breaker](orbit_breaker.md) | Elementary | Deflect sparks toward moving targets | Neon planetarium / Mechanical clockwork |
| [Paint Parade](paint_parade.md) | Elementary | Sort masks by the examples | Puppet show / Print room |
| [Little Courier](little_courier.md) | Elementary | Deliver parcels through crossing traffic | Town / Metro |
| [Tangle Tail](tangle_tail.md) | Elementary | Thread rings without trapping the tail | Embroidery / LED tubes |
| [Pop Garden](pop_garden.md) | Elementary | Pick ripe flowers without disturbing pollinators | Clay cutaway / Petal scope |
| [Dust Circuit](dust_circuit.md) | Intermediate | Brake for corners and pass rivals | Mesa rally / Timing loop |
| [Deep Salvage](deep_salvage.md) | Intermediate | Recover cargo and return before air runs out | Sonar / Reef |
| [Clockwork Castle](clockwork_castle.md) | Intermediate | Dodge attacks and counter at the right time | Shadow theatre / Sunlit battlements |
| [Parcel Panic](parcel_panic.md) | Intermediate | Stack uneven parcels without tipping | Copper Wharf / Force Lab |
| [Forest Watch](forest_watch.md) | Intermediate | Evade patrols with cover and distractions | Fern hollow / Night surveillance |
| [Rift Runner](rift_runner.md) | Intermediate | Evade projectiles while lining up shots | Ember vault / Depth scope |
| [Paper Town](paper_town.md) | Advanced | Connect growing neighbourhoods to services | Folded coast / Power grid |
| [Wildering](wildering.md) | Advanced | Prepare shelter and supplies before weather changes | Woodland cutaway / Field journal |
| [Crownfall](crownfall.md) | Advanced | Outmanoeuvre a responding opponent | Emerald March / Roll of Arms |
| [Signal Garden](signal_garden.md) | Advanced | Wire sensors into a working irrigation system | Patch bay / Greenhouse |
| [Frontier Exchange](frontier_exchange.md) | Advanced | Negotiate for a profitable inventory | Painted bazaar / Trade ledger |
| [Odd Machine](odd_machine.md) | Advanced | Probe an unknown machine before committing | Brass press / Pulse bench |
| [Deskbound](deskbound.md) | Intermediate | Manage overlapping windows and files | Retro / Tiles |
| [Strange Alphabet](strange_alphabet.md) | Advanced | Translate new phrases from examples | Stone reliefs / Illustrated phrasebook |
| [Wild Orchard](wild_orchard.md) | Advanced | Manage growth across seasons | Hillside / Root sections |

For feedback record game, seed, style, the first unclear decision, how you recovered, and any repeatable shortcut. Compare each style first on different starts, then switch views on a single paused decision. These are prototypes, not admitted independent families. Test policies are diagnostic only and are not loaded by the player.

Run `python -m unittest discover -s studio`, `python -m studio.review`, `python -m studio.challenge`, `python -m studio.challenge_b`, `python -m studio.challenge_c`, `python -m studio.pilot_probe`, `python -m studio.room_probe` and `python -m studio.gauntlet` separately. A working display is needed for the GUI test.

## Headless simulation

From the same checkout in a Python + NumPy environment, `studio.arena.Session(name, seed)` follows the same rules as the player. Call `step(index)` once per decision, `render(0)` or `render(1)` for RGB, `reset()` to restart, and `replay()` to export a trace. `Batch([(name, seed), ...])` advances independent sessions with one action each (`None` for completed games). No Tk, wall-clock sleeps or test policies in this path. For deterministic verification, for example:

```sh
python -m studio.arena run berry_basket --seed 7 8 --actions 1 0 2 --frames | python -m studio.arena check
```

Frame checks are optional and more expensive. Digests detect replay differences, not tampering by an author who can regenerate the digest. Headless stepping does not simulate reaction time. Use the level filter for a shorter list in the player. Levels are design estimates, not measured human difficulty.
