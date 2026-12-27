# Dust Circuit — prototype brief

Beat two pace cars through five dusty bends. A lane change spends a tick at current speed: get into the banked lane while there's room, or brake early enough for the flatter line. Ride a wake for acceleration but pull out before being boxed in. Match a full-throttle run against reading the bends; swap the bank under an identical approach to isolate loss of grip.

Nearest decisions: **Little Courier** yields to crossing traffic on a route; here there's no junction and steering into a gap too fast can still spin you out. **Wind Loom** gains propulsion by adjusting heading and sail to the wind; here following another vehicle changes acceleration and a corner's safe entry depends on braking distance, not tacking. These are design comparisons, not measured policy transfers.

## Playing

0 Coast (clock default), 1 Gas, 2 Brake, 3 Left, 4 Right. Each input advances one tick, including in paused practice. Speed is metres per tick, 0–8. Finish ahead on the first tick anyone crosses; ties and the 150-tick timeout lose. Score is distance up to the finish plus 50 for winning.

Top strip: position, metres to finish, speed and incident. The gold underline under speed means Gas gives +2 rather than +1 (4–14 m behind a car in your lane). Within 4 m sideways entry is blocked (X); closing too far behind boxes you in at the rival's pace. Bottom strip: upcoming turn and distance, then three lane grip limits in road order. Mint marks your lane; small signed figures show rival gaps (+ ahead). NOW means the limit still applies. A skid drops speed to 1 and cuts gas for the next tick; use that tick to change lanes. From 8 with a limit of 4, braking now still covers 6 m above the limit. Either line up for the high-grip gold edge or keep a clearer lane and slow down more.

Mesa rally compresses distance into a sunset horizon. Timing loop uses a constant overhead scale, 5 m kerb ticks, open-wheel silhouettes and grip bars. Both show the same run; neither steers for you. Seeded straight lengths, bank sides, corner lengths, grip, starting gaps and outer rival lane vary. Rivals hold their lanes with different straight and bend speeds. This is an arcade lane race, not continuous steering or tyre simulation.

## Diagnostics only

The supplied stateless reference reads exact car positions, speed and course data to prefer a clear bank, exploit the wake and calculate braking distance. The full-throttle shortcut keeps that steering logic so it can pass but substitutes gas for braking/coasting. Neither is a learned or pixel-only driver. Replay, intervention and recovery tests are development checks; broader shortcut comparisons, solvability, independent review and human legibility/playtesting remain open. Original code and procedural artwork, Python standard library and NumPy only. Not admitted.
