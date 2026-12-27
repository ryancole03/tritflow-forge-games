# Wind Loom · `sailcloth`

Original standalone Forge prototype. Cross three buoy lines in order, then the checked finish, within 510 ticks. Race the clock; the last tick still counts. The mast centre, not the tip of the sail, must cross **between** the two markers. Either direction works, so a miss can be repaired by rounding back. No collecting a later line early. Score is lines cleared plus the best approach fraction to the next line (up to .99); a win instead adds the fraction of time left.

## At the helm

- Hold (0) keeps the helm and sheet set; it doesn't stop time. Port/starboard (1/2) rotate 10° left/right per tick. Bearings run clockwise from north. Sheet in/ease (3/4) close/open the sail in 10° steps, 5–85°. Heave to (5) drops drive for that tick and keeps 35% of velocity.
- **The boat starts in irons with a loose sail.** The first buoy line is almost dead upwind. Turn away from it, bring the sheet in and watch DRIVE rise. Keep clear of the red sector on the dial except when turning through it to the opposite tack. DRIVE shows the speed the wind and sheet would sustain; SPEED is how fast you're actually going. Momentum survives the turn.
- On a long reach, ease out to catch more wind. Close to the wind, shorten the sheet. A wide fast tack can carry you onto a bank; a closer one may leave you barely moving if the breeze shifts. Begin turns early or brake near a tight gap. Grounding stops motion, not steering: turn toward clear water and rebuild speed. AGROUND flashes for eight ticks after contact.

## Reading the two views

Both maps stay north-up. The instrument arrow points **toward the source** of the wind. The split pointer is the bow. The panel shows course, sail opening, drive, speed, lines passed, ticks remaining and sailing state. There is no suggested track.

* **Sounding sheet:** hatched ochre shoals, depth contours and chart grid. Cross the red dashed line between numbered diamonds; navy is future, muted green is past. The plotted hull points where you're steering, the red velocity vector where you're drifting. The compass stays north-up and the bow rotates. The triangular sheet index and continuous bars show trim and propulsion.
* **Blue hour:** foam skirts basalt crowns. Follow gold pennants on striped floats and a string of lights. The checked line turns gold last. The sail swings with the boom; the wake traces recent movement. The mast streamer and moving streaks point **downwind**, opposite the source. The deck vane is bow-relative (bow fixed at twelve, wind rotates); read absolute heading at BOW. The movable bead shows sail opening and the lamp strips show drive and speed.

## Generator, physics and decisions

A local seeded RNG chooses a prevailing source within 8° of north, a phase for slow ±3° veering, broken banks, a blocked side of the starting fork, outcrop locations and gate offsets. The two middle gates alternate sides. Crossing a gate takes you into a new reach. The first reach is upwind; the last three have one of seven tailwind patterns, always including at least one reversal. The source flips 180° on a reversal. Watch the dial after each line. All courses share a layout family; no claim of independent mechanic variants. Shoals are discs with three pixels of mast clearance. A proposed endpoint inside one or outside the inset map is rejected and velocity zeroed. Gate tests interpolate the crossing along accepted movement. Artwork extends beyond the collision point; depth bands and foam are warnings, not additional obstacles.

A true-wind speed polar, not fluid simulation: no propulsion inside 35°, rising to 2.5 pixels/tick at 50° and 3.3 at 90°, falling to 2.1 dead downwind. The preferred sheet is half the angle off wind minus 5°. A 15° error halves speed; the penalty is exponential in squared error. Each tick blends 25% of the resulting heading vector into 75% of existing velocity. There is no rudder lock at rest, separate current, hull damage or weather forecast.

Unlike a direct-bearing steering or landing challenge (brief comparisons: Storm Landing and Dogleg), aligning with the objective can remove all drive. The skipper must create lateral separation and decide where to spend it turning back. Options include several short tacks inside the banks or one long board followed by a turn through the wind; aim for the nearer end of a gate to save distance or its centre for margin. Re-trim after the change of wind; braking, corner cutting and alternate routes need timed human comparisons. This is not evidence that every control is necessary.

## Development checks, not player aids

`studio/test_sailcloth.py` supplies privileged diagnostic helms. `reference` sees exact position, heading, sheet, next gate, course geometry and which side of the fork is blocked. It uses the dial to set 25° or 55° sheet after steering, uses ±60° courses and starts turning 16 horizontal pixels before the geometric return line to allow for inertia. It neither reads seed IDs nor simulates future choices. `direct` uses 25° sheet but steers at gate centres. Tests propose paired runs, moving the fork under the same first-tack commands, changing wind alone under a fixed helm, braking and residual drift, missed-line recovery, shoal escape, timeout, visible trim and target changes, replay and rendering independence. The witness is not a recovery policy for arbitrary states.

See the batch review for observed outcomes. No general solvability, human comprehension or transfer claims. Review both views in motion and compare fresh starts, constant/random input, cross-seed tape transfer and live alternatives before admission. All raster art, lettering and rules are authored in the module; Python standard library and NumPy only. No downloaded assets or historical game material.
