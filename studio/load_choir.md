# Load Choir — development prototype

Carry a two-axle bell foundry wagon across the gorge in 15 strokes. The far flag is the front wheel target; the last joint still carries the trailing wheel on the winning stroke. A broken joint anywhere ends the crossing. Score measures progress, not remaining material or safety. No clock required. No human playtest or admission yet.

* `0` advances one span. At 1, `0` takes rigid spans 2–3; `9` turns onto replaceable 5–8. Keep using `0` to return at 4. A prop at 1 blocks the first turn, one at 4 blocks the return from 8.
* `1`–`8` fit or dismantle that prop remotely. There are two props. `+` permits mounting, `X` has no footing, `=` is installed. `A`–`D` spend the single fresh panel on joints 5–8 respectively, restoring 20 life **before** this stroke's load. `E` holds. Blocked work, waiting and blocked turns still load both axles. You can prepare safely on the starting cliff.
* Each numbered joint shows remaining life and a live sag gauge. Red warns of high strain or low life. Read the wear strip as `joint-loss` for **one** immediate movement, not total crossing cost. `BLOCK` shows wear in place instead. No guarantee about the next axle. The header counts down to a +6 impulse every third stroke, always on the indicated axle. F and R are the base front/rear loads.

## Structure and strategies

Each stroke solves vertical equilibrium, not a connectivity check. For each joint, anchor stiffness times displacement plus the sum of link stiffness times relative displacement equals applied force. Anchor stiffness is 4 at the two junctions and 2 elsewhere; props add 16. The docks are fixed. Rigid links have stiffness 1, flexible links 1/2. Each joint loses `max(0, round_half_up(2 * sag) - 3)` life, irreversibly until replaced. A prop also relieves neighbours. This is a scalar quasi-static spring network; no rebound, buckling or mass dynamics. Wear doesn't soften the deck before fracture.

Seeded starts vary residual life, usable rock, weight split and shock phase/direction. Some have a fresh low panel; others have a scoured exit, forward impulses and a light rear axle. Try a fast reinforced high crossing, repair the more flexible deck, shift shock timing with idle strokes at the dock, or hold the front wheel on a prop and recover the one behind it for later spans. Building everything before rolling is safer when feasible, not mandatory.

## Comparisons still to verify

`test_load_choir` has diagnostic policies using exact internal state and the supplied physics, not RGB players. Immediate connectivity (always haul) ignores strain. `shortcut` plans a low-cost static installation under nominal axle loads, including cumulative wear but ignoring aftershocks. `reference` projects actual timed loads and can redeploy a prop. These are local analogues for the Field Workshop/Patch Grid comparisons, not executions of historical policies. The paired intervention exchanges fatigue at equal displacement, changing where a scarce repair rescues the crossing. Check independent starts, stronger live neighbours and comprehension in both views before any breadth claim. The generator and witness policy are not a proof of solvability or required strategy.
