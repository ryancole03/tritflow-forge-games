# Rift Runner — original intermediate clock prototype

Brief: in a first-person corridor, track a moving tear with a two-axis sight while paired bolts rush down three lanes. Sidestepping shifts the sight as well as the camera. Decide when to break lock or finish a seal before impact. Manual practice and clocked play use the same ticks.

0 wait, 1/2 strafe left/right, 3/4 aim left/right, 5/6 aim up/down, 7 fire. Put the cross on the luminous ring (LOCK); fire five hits before CONTACT reaches zero. Each press takes a tick. Rifts shift a notch every four ticks (three in the final two encounters). The small pointer outside the ring shows its next move. Dodge the two projectiles: on the lower strip, the triangle marks your lane and X marks threatened lanes. At BOLTS 1 move into the opening **this tick**, or finish the seal to cancel the volley. A hit costs one hull; zero hull or contact ends the run. Seal five rifts to win.

Seeds vary target origin, bouncing horizontal and vertical motion and volley openings. The first volley arrives in five ticks, subsequent ones in eight; the opening is never your lane at launch. Firing resolves before impact and target motion. Body and sight positions persist across seals. Strafe toward a target to combine movement with aiming, or hold your sight on it and dodge late. A boundary clips sight movement. A miss spends time, not ammo. Progress counts landed shots.

Views: inset panels, illuminated floor, swirling fissure and fireballs in a shaded corridor versus an octagonal depth cage, angular aperture, wire darts and separate lane diagram. Both use original procedural shapes and lettering; no external assets.

Unlike Berry Basket, moving into the open lane alone cannot score: a two-axis lock is needed, and a final shot can cancel a collision. Unlike Clockwork Castle's windup/counter brief, there is no stamina or counter window; the two projectile paths determine **where** to evade and motion may break or establish alignment. Test the same imminent volley with one versus two hits remaining, and compare stationary tracking on matched starts.

Test policies are supplied controls with exact state access, not RGB players. The reference combines pursuit with timed dodges; the shortcut aims and fires but stands still. No search or seed tapes. Pending independent checks, closest-policy comparisons and human readability/playtesting; not admitted or cleared for training.
