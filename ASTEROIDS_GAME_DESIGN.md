# Space Asteroids — Design and Requirements

Working title: **Space Asteroids** (not final).

## 0. Project purpose and reasons

To demonstrate how the use of AI can quickly regenerate a 1980s classic.   For this project, I did create the initial requirements.    I created this mark down refining the project, describing the game play, the rock shapes, the ship shapes, how all physics should work in general.  I defined most everything in this mark down, with the help of AI to evaulate and find holes, which I then answered.   What I didn't do, was write any code.   AI generated this 100% based on the requirements and design created in this mark down.   I also didn't write the exact words of this mark down.  I wrote prompts, and let the AI engine interept my prompts into this format, that I expected it would be able to read cleanly and genearte code based off of.    I created the classic version, made a few refinements, added upgrades, aliens, enjoyedthe aliens so much, decided to create a version specifically off that.    Future, I want a caputre the flag version that will require pickng up space objects to advance rather than shooting or destroying asteroids.   

## 1. Game Summary

Create a desktop 2D arcade space game in the space-rock-shooter genre. The game uses simple vector graphics and focuses on responsive, believable momentum-based physics rather than realistic 3D simulation.

The player controls a rocket-shaped ship, fires pulse lasers, breaks big rocks into smaller ones, and avoids collisions. The game should feel fast, readable, and immediately playable.

## 2. Visual Style

- Use a clean 2D vector-art style with solid shapes and clearly outlined silhouettes on a dark-space background.
- No 3D assets or 3D models.
- **Player ship:** a compact rocket, not a simple triangle. Reference look (it does not need to match exactly):
  - A pointed nose cone separated from the body by a thin band.
  - A tall body with rounded sides and one large round porthole window.
  - Two swept fins, one on each side near the base, plus a center fin or nozzle.
  - Engine flame (two or three short exhaust lines) visible only while thrusting.
  - Drawn light-on-dark so it reads clearly against space.
- Asteroids are irregular, rugged, roughly circular rocks, not perfect circles or squares.
- XL, L and S rocks share the same hand-drawn rock look and get progressively smaller.
- Explosions are bright, short and readable, and never hide gameplay.
- No screen shake.

## 3. Game Flow

### 3.1 Splash Screen

- Shown when the game launches and after every game over.
- Shows the game title, the top-10 high-score list (rank, name, score), and a **Start** button.
- Start can be clicked with the mouse or triggered with Enter/Space.

### 3.2 Starting a Round (countdown)

- Before play begins, the field is shown frozen exactly as it will start: ship in place, rocks in place.
- A large **3 – 2 – 1** countdown is shown in the center.
- When the countdown ends, rocks start moving and the player can turn, thrust and fire.
- This same countdown is used at the start of the game, at the start of each new round, and after every respawn.

### 3.3 Losing a Life

1. The ship collides with a rock and explodes. Player controls stop immediately.
2. The rest of the field keeps moving while the explosion plays (about 1–2 seconds).
3. If lives remain, the field freezes, a safe area is cleared at the center (see §7), and the ship is placed there.
4. The 3 – 2 – 1 countdown runs (§3.2) so the player can see the surroundings before play resumes.
5. Play resumes with 2 seconds of invulnerability. The ship blinks while invulnerable.

### 3.4 Game Over

- After the last life is lost, the final score is shown in the middle of the screen for about 5 seconds.
- If the score makes the top 10, the player enters a name (keyboard text entry, max ~12 characters, Enter to confirm).
- Then the game returns to the splash screen.

## 4. Core Gameplay

### 4.1 Round Progression

- Each round starts with XL rocks only.
- Round 1 begins with 2 XL rocks; each later round adds exactly 1 (Round 2 = 3, Round 3 = 4, and so on).
- Difficulty increases only through more rocks. Rock speed does not increase by round.
- New XL rocks are placed at or near the screen edge and travel in a random direction into the play area.
- **Safe placement:** a new rock must not be placed on top of the ship or on an imminent collision course with it (for example, reaching the ship within ~1.5 seconds). If it would be, choose another edge position.
- A round is complete when every rock has been destroyed. Completing a round awards 500 points.
- The ship keeps its position into the next round; its velocity is kept, but nothing moves until the countdown ends.

### 4.2 Asteroid Destruction

- A laser hit splits an XL rock into two L rocks.
- A laser hit splits an L rock into two S rocks.
- A laser hit pulverizes an S rock, with a short explosion effect.
- When a rock splits, the two pieces move at roughly ±45° from the parent's direction of travel.
- Pieces inherit the parent's general movement plus a size-appropriate separation speed.
- Pieces are spawned slightly apart, and sibling pieces ignore collisions with each other for a short moment (~0.3 s) so they don't bounce off each other immediately.
- Fragments always remain visible rocks, not just particles.

### 4.3 Asteroid-to-Asteroid Physics

- Rocks bounce off one another using 2D elastic collision physics.
- Mass scales with area (radius²), so larger rocks push smaller ones much harder.
- An XL rock hitting an S rock slows only moderately and keeps its general direction; the S rock deflects or reverses strongly.
- Rock collisions never destroy or split rocks; only lasers (and later, alien shots) do.
- Collision response includes a separation step so overlapping rocks don't stick together.
- Collision checks are wrap-aware: a rock at the left edge can collide with one at the right edge.

### 4.4 Laser Mechanics

- The basic gun allows **one laser on screen at a time** in Classic (`BASIC_SHOTS`) and **two** in Alien Mode (`ALIEN_MODE_BASIC_SHOTS`).
- A laser ends when it hits a rock or leaves the screen. Then the player can fire again immediately. Firing at nearby rocks therefore allows faster shooting; that's intended.
- A laser hits only the first rock it touches, then disappears.
- Lasers travel in a straight line in the direction the ship faces.
- Lasers do not wrap; they disappear at the screen edge.
- Laser speed: crosses the full screen width in about 2 seconds. Lasers are always much faster than the ship's top speed and far faster than any rock.
- Lasers look like bright short line segments or small capsules.

## 5. Ship Physics and Control

### 5.1 Movement

- The ship moves in continuous 2D space.
- When thrust ends, the ship keeps its velocity (coasts).
- Turning does not change the ship's current velocity.
- Thrust applies only while W or Up Arrow is held, in the direction the ship faces.
- Turning and then thrusting gradually bends the velocity toward the new direction; it never replaces existing momentum.
- Stopping requires turning about 180° and thrusting. There is no reverse thruster or brake.
- A maximum speed is enforced for balance (well below laser speed).
- Light drag only if needed for playability; it must never stop or turn the ship quickly on its own.

### 5.2 Turning

- Smooth 360° rotation at a constant, controllable speed, independent of movement direction. No snapping.

## 6. Controls

| Action | Keys |
|---|---|
| Thrust forward | W or Up Arrow |
| Rotate left | A or Left Arrow |
| Rotate right | D or Right Arrow |
| Fire laser | Space |
| S / Down Arrow | Not assigned (no reverse thrust or brake) |
| Start (splash screen) | Click Start, or Enter |

Pause may be added later; it's not required for the first playable version.

## 7. Collision, Lives and Respawn

- The player starts with 3 lives.
- The ship collides with rocks of every size; any collision costs a life (unless invulnerable).
- **Safe respawn:** the ship respawns at the center of the screen. A clear circle (radius several times the ship's size) is made around the center. Any rock inside that circle, or about to enter it, is moved to a random position outside the circle. Moved rocks keep their direction and speed.
- After respawn: 3 – 2 – 1 countdown (§3.2), then 2 seconds of invulnerability (ship blinks).
- After the last life is lost, go to Game Over (§3.4).

## 8. Screen and HUD

- Resizable desktop window with a fixed logical play area (starting point: 1280 × 720) scaled to fit.
- Ship and rocks wrap to the opposite edge, keeping direction and speed.
- Lasers disappear at the edges.
- **HUD (top right):** the score, and the remaining lives shown as small rocket-ship icons (3 at the start).
- No other UI during play.

## 9. Sound

Keep sounds soft; nothing loud.

| Event | Sound |
|---|---|
| Fire laser | Short soft "ping" |
| Laser hits a rock | Soft "pop" or small "boom" |
| Ship destroyed (every lost life) | Soft explosion |
| Game over | A game-over sound |

Sounds can be generated in code (Pygame can synthesize simple tones and noise bursts), so no sound files are required.

## 10. Scoring and High Scores

| Event | Points |
|---|---|
| XL rock hit | 100 |
| L rock hit | 150 |
| S rock hit | 200 |
| Round completed | 500 |

- Keep a persistent top-10 high-score list stored locally (for example a JSON file next to the game or in the user's app-data folder).
- A top-10 score prompts for a name at game over.
- The splash screen shows rank, name and score.

## 11. Technical Constraints

- Language: Python. Platform: desktop.
- Library: Pygame, unless a later iteration finds a better fit.
- Graphics: 2D vector / primitive drawing only.
- Separate modules or classes for ship, asteroid, laser, particles, sound, high scores, HUD and game state (splash, countdown, playing, dying, game over, name entry).
- Frame-rate-independent physics using elapsed time between frames.
- Consistent world-space coordinates in the fixed logical play area.
- A config/constants file for all tuning values. Starting values (to be tuned in playtesting):

| Setting | Starting value |
|---|---|
| Logical play area | 1280 × 720 |
| Laser speed | 640 px/s (crosses screen width in ~2 s) |
| Ship max speed | ~350 px/s |
| XL / L / S rock radius | ~60 / 35 / 18 px |
| Rock speed range | ~30–110 px/s (smaller rocks toward the faster end) |
| Ship length | ~20 px (tunable; see §13) |
| Countdown | 3 s |
| Respawn invulnerability | 2 s |
| Game-over score display | 5 s |

## 12. Minimum Viable Game

The first playable build includes:

1. A desktop window with a visible, scalable play area.
2. Splash screen with high scores and Start button.
3. Rocket-shaped player ship with thrust flame.
4. Smooth rotation and forward thrust with persistent momentum.
5. Arrow-key and WASD input.
6. One-laser-at-a-time firing (two in Alien Mode); can fire again as soon as a laser hits or leaves the screen.
7. XL → L → S → destroyed split behavior with ±45° splits.
8. Random rugged rock shapes.
9. Ship–rock collisions and mass-based rock–rock bouncing.
10. Ship explosion and rock pulverize effects.
11. Laser, rock-hit, ship-explosion and game-over sounds.
12. Edge wrapping for ship and rocks; lasers removed at edges.
13. Rounds starting at 2 XL rocks, +1 per round, with safe rock placement.
14. 3 – 2 – 1 countdown at game start, round start and respawn.
15. Scoring, HUD (score + rocket life icons, top right).
16. 3 lives, safe-area respawn, 2-second invulnerability.
17. Game-over score display, name entry for top 10, return to splash.
18. Stable frame-rate-independent motion.

## 13. Playtesting Aids

- **Ship size is undecided.** The prototype should let the ship size be adjusted live (for example, `[` and `]` keys in a debug mode) so the right size can be chosen by eye, then written into the config.
- Other tuning values in §11 should be easy to change in one place.

## 14. Definition of Done

The prototype is playable when:

- The player can start from the splash screen and return to it after game over.
- The ship rotates, thrusts, coasts, and changes course without losing momentum.
- One laser at a time (two in Alien Mode); a new shot is available as soon as one hits or leaves the screen.
- Rocks split and pulverize correctly, and bounce according to mass.
- Scores, round bonus and HUD are correct.
- New rounds add one XL rock and never spawn a rock onto the ship.
- Death → explosion → safe respawn → countdown → 2 s invulnerability works every time.
- Game over shows the score, handles top-10 name entry, and saves high scores between runs.
- The game runs repeatedly without crashes or physics instability.

## 15. Future Features (after the base game)

### 15.1 Weapon and Life Pickups

**Dropping and collecting**

- Only XL rocks drop pickups, at the moment they are first hit and split.
- Each XL hit has an independent chance of dropping a pickup. Two drops in a row are possible. Currently **25%** for playtesting (originally 10%; `PICKUP_CHANCE` in config.py).
- An alien shot down by the player drops a pickup (green 10%, red 50%, purple 100% of the time), where it was destroyed (kept inside the screen if it was hit at the edge).
- The pickup stays exactly where the XL rock was hit; it does not move. Rocks pass over it without affecting it.
- Lasers pass through pickups; a pickup can't be shot.
- The player must fly the ship onto it to collect it.
- An uncollected pickup lasts **30 seconds**. It blinks during its last 5 seconds, then disappears.

**Pickup types**

- **Split shot:** each press fires 3 lasers: one straight ahead, one 45° to the left of where the ship faces, and one 45° to the right.
  - Up to **2 sets** of 3 on screen at once. A set is gone once all three of its lasers have hit a rock or left the screen.
- **Multi shot:** up to 6 lasers on screen at once (originally 10). This replaces the basic one-at-a-time rule while active.
- **Laser beam:** an instant line from the ship's nose to the screen edge that stays on while Space is held.
  - **Cutting:** the beam stops at the **first rock** (or alien) it hits and cuts it instantly. Rocks behind it are shielded.
  - After each hit the beam switches off. To fire again the player must **release Space and press it again**, and a **0.25-second cooldown** must have passed. Holding Space fires until the first hit only.
  - The two new pieces from a cut fly off at ±45°. They aren't cut again while the beam stays still (the beam passes through them); turning the ship a few degrees (`BEAM_IMMUNE_ANGLE`) lets the beam hit them.
  - **Burns out:** the beam has **10 seconds** of firing in total (time only counts while it's on). Then the upgrade is gone and the ship is back to the basic gun. No refill, no overheat.
  - A bar in the HUD shows the beam time left.
- **Shield (battering ram):** works together with the basic gun. Pressing Space fires a normal laser (one at a time in Classic, two in Alien Mode, as usual) and raises a shield bubble around the ship.
  - Every press of Space raises the shield for exactly **0.25 seconds**. This happens whether or not a laser can be fired at that moment (for example, when the shots allowed are already on screen). Holding Space or pressing again while the shield is up does not extend it.
  - When the shield drops, it has a **0.5-second cooldown**. Presses during the cooldown fire a laser only. The first press after the cooldown raises the shield again.
  - While it's up, rocks the ship touches split or break (scoring points as usual) and the ship is unharmed. Aliens touched are destroyed, and alien shots are blocked.
  - Pieces knocked off are pushed just outside the shield and can't be hit by it for 0.25 s, so one touch doesn't grind a rock to dust. Ramming through them again breaks them.
  - If the shield drops while the ship is touching a rock, the ship is destroyed as normal.
  - A bar in the HUD shows the shield time left (red while cooling down).
- **Extra life**

**How long weapon upgrades last**

- A weapon upgrade lasts for the rest of the current life. It's lost when the ship is destroyed.
- Collecting a new weapon upgrade replaces the current one. Upgrades don't stack.

### 15.2 Alien Ships

**Appearance**

- Aliens are random and rare, starting in round 3. On average about one alien appears every **60 seconds** of play, at random times.
- From round 5, an alien can be either a passive or a shooting alien.
- A repeating soft "beep beep beep" sound plays while an alien is on screen.
- Touching an alien destroys the ship, just like touching a rock.

**Movement**

- Aliens fly across the screen in a straight line at about **twice rock speed**, then leave. They do not wrap. They enter from any edge (mostly the sides) and exit the opposite edge.
- If no clear path exists (a very crowded field), the alien waits and the game tries again 2 seconds later.
- Only one alien is on screen at a time. Aliens and their shots are removed when a round is completed.
- When an alien appears, the game picks an entry point and direction whose path won't cross any rock's predicted path, using current rock positions and velocities.
- A path can still become unsafe later, for example when a laser splits a rock and sends pieces into the alien's way. If an alien touches a rock, the alien disappears with no points awarded.

**Types**

| Type | First appears | Behavior | Points when shot |
|---|---|---|---|
| Passive alien | Round 3 | Just passes by and never shoots | 500 |
| Shooting alien | Round 5 | Shoots about **twice** per trip across the screen, at random moments, aimed at the ship's *current* position, so a moving ship will usually be missed | 1000 |

**Alien shots**

- Alien shots destroy the player's ship.
- An alien shot does not stop when it hits a rock. It splits every rock it passes through and keeps going, so aliens add more rocks and make the game harder.
- The player gets no points for rocks split or destroyed by alien shots.
- Alien shots disappear at the screen edge, like player lasers.

## 15.3 Game Options

The splash screen offers three game options side by side, each with its own **separate top-10 high-score list** and Start button. Left/Right choose, Enter or a click starts.

- **Option 1 — Classic:** the game described in §1–§15.2.
- **Option 2 — Alien Mode:** same engine, controls, rocks, pickups and scoring, with these differences:
  - **Alien kills per round:** round *n* needs *n*+1 aliens shot down, of which *n*÷2 (rounded down) must be red: round 1 = 2 green; round 2 = 2 green + 1 red; round 4 = 3 green + 2 red; round 5 = 4 green + 2 red; round 6 = 4 green + 3 red. A purple kill counts as a red. A counter at the top left shows the green and red kills still needed.
  - **At most 2 aliens on screen** (purple included), and **at most 1 that shoots** (red or purple).
  - Aliens fly in straight lines and **wrap around the screen like rocks**, staying until destroyed.
  - After the player shoots one down, the next arrives in **5–10 seconds**. An alien destroyed by a rock (no points) is replaced in **2–5 seconds**. New aliens enter at a safe spot on the screen edge.
  - Red aliens fire every 4.5–8 seconds at the ship's current position. Alien shots still split rocks.
  - A round is complete when every rock is destroyed **and** the alien kills are done.
  - The classic occasional passing alien is not used.
  - **Purple aliens (hunters):** random (one every 40–80 s on average), and only when the shooter slot and an on-screen place are free. They have thrusters: they steer to dodge rocks, roam the screen keeping some distance from the player, and fire at the ship every 1.5–2.5 seconds. Worth **2000** points. They don't respawn (they leave when the round ends).
  - The alien beep sound plays only while a purple alien is on screen.
- **Classic and Alien Mode:**
  - Only one alien that shoots (red or purple) is on screen at a time.
  - Alien pickup drop chance when shot down: **green 10%, yellow 25%, red 50%, purple 100%**.
  - **Yellow aliens:** whenever a green alien would appear, there's a 50% chance it's a yellow instead. A yellow is a green with thrusters. It doesn't target the player and never shoots; it just tries to get across the screen, swerving around rocks it sees coming and then turning back to its heading. That makes it harder to predict and harder to hit, so it's worth **750** (green 500). In Alien Mode a yellow counts as a green toward the kill quota.
  - Purple aliens also appear in Classic from **round 8**.
- **Option 3 — Rescue Mode:** same ship, controls and physics. The goal is to fly to stranded astronauts and pick them up against the clock, not to destroy rocks.
  - **Astronauts:** round *n* has *n*+1 astronauts at random spots, spread apart and never right next to the ship. They stay where they are, like pickups, and rocks drift over them. The ship picks one up by flying over it. Each has a pulsing beacon ring so it can be found among the rocks.
  - **Start of each round:** the ship is placed in the middle of the screen, stopped and nose up. The rocks, aliens and astronauts are placed after that, safely away from it. (Classic and Alien Mode keep the ship where it was.)
  - **Timer:** each round has 30 seconds plus 30 seconds per astronaut (round 1 = 1:30, round 2 = 2:00, round 3 = 2:30). It counts down only during play, not during the countdown or after a death. The clock and the astronauts still waiting are shown at the top left, and the clock flashes red in the last 10 seconds.
  - **Scoring:** **500** per astronaut picked up, plus **25 per whole second left** when the last astronaut of the round is rescued. Rocks and aliens score nothing.
  - **Running out of time** costs a life. The round restarts with a fresh clock, and the astronauts already rescued stay rescued.
  - **Rocks:** round *n* starts a fresh field of *n* XL, *n* L and *n* S rocks. **Each rock takes 3 shots to destroy**, whatever its size. A full-strength rock is light gray, and each hit makes it a shade darker. The third shot destroys it completely, with no smaller pieces. Rocks give no points; shooting them is only for clearing threats out of the way. Touching a rock still destroys the ship.
  - **Yellow aliens:** in Rescue Mode every green alien is a yellow. One more every 2 rounds: 1 in rounds 1–2, 2 in rounds 3–4, 3 in rounds 5–6, and so on. They don't target the player. Each keeps a heading across the screen (wrapping like rocks) but has thrusters, and swerves around rocks it sees coming, then turns back to its heading. This makes their paths hard to predict. The avoidance isn't perfect, so in crowded fields some still hit rocks.
  - **Red alien:** from round 4 there is one red alien. It flies straight, wraps, and fires every 3–5 seconds at where the ship is right now, so the player has to keep moving. Its shots pass through rocks and take one shade of strength off each rock they hit. If the player shoots it down it comes back after 5–10 seconds.
  - Aliens can be shot down for no points and no drops. One destroyed by a rock comes back in 2–5 seconds. No purple aliens.
  - **No pickups:** the basic gun only, one shot on screen at a time.
  - Its own top-10 high-score list (`highscores_rescue.json`).

## 16. Open Questions

- **Ship size:** decide during playtesting (§13).
- **Tuning during playtesting:** beam refill speed, the brief protection time for new rock pieces from the beam, and alien speed and frequency.
