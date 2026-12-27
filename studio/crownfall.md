# Crownfall — design brief

Three gold hill forts, two lances and a single mounted company. Clear two guards by a straight charge from two squares away; draw the third out in a mutual sacrifice. Their wreck blocks the approach: bring the standard round a different flank. The red marshal is a tempting extra capture but spends the same irreplaceable ammunition. It advances on each flag raising, so route the standard around the counterattack. Prefer held ground to a body count. Compare nearest safe captures, including the marshal, against conserving the two charges for hill defenders.

## Play

Use **0/1/2/3** for the blue flag F and **4/5/6/7** for the lancer L: up, down, left, right in each set. One order per turn; friendly pieces may share ground. Aim L down a lane with a red two squares away and it automatically jumps onto the enemy, consuming a charge. Triangular peaks and X wrecks block both units and charges. A blocked order still spends a turn.

After movement, the red guards G and marshal M attack orthogonal neighbours. Contact kills F first; otherwise one attacker trades with L on L's tile (up, down, left, right priority). Take a fort by landing F on the gold tile and surviving contact. It turns blue permanently. M then steps toward F, horizontally first, vertically if necessary, avoiding obstacles, guards and L. You have the next order to escape. Take all three in 48 turns. Losing F, running out of troops to clear the guards or running out of time loses.

Emerald March shows gold terraces, raised towers, a plumed helm and a pennant; red bars mark contact danger. Roll of Arms connects diamond seals with paths, uses tabs for forts, shields for red units, forked standards for blue and twin red diamonds for danger. Letters and the roster identify pieces in both.

## Variation and checks

The seed reflects the field on either axis and varies the pass, two hill locations, marshal and friendly deployment. If the pass is closed, save the sacrifice for that hill. A gap permits a charge instead. Either side of the last guard can make a different wreck. Try taking an early fort to draw M away, or wait to move F until the defenders are gone.

The test policies have **privileged board and rule access**. Both use short breadth-first routes to the next charge and then plan the standard's tour including the exact marshal reply. The shortcut also accepts a nearer marshal kill. At the test opening the left charge takes M and loses immediately; move M down one row and the same order preserves the shot. A separate branch leaves L in the path of a counterattack or withdraws it. These are supplied diagnostics, not RGB play. The rival is deterministic, not a strategic searcher; the resource constraint deliberately rules out killing all four enemies.

Unlike Clockwork Castle's timed duels, a safe kill here can lose the campaign by consuming the force needed at another objective. Unlike Forest Watch, the player can deliberately provoke contact and change which approach is passable; the counterattack is triggered by taking ground, not by a patrol clock. Live comparisons, independent checks and human playtesting remain open. Original development prototype only.

Both diagnostics clear guards before routing the flag. Do not infer that the game requires interleaving claims with combat; sequential clearance suffices on reviewed starts.
