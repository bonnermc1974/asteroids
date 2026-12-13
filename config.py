"""Tuning values for Space Asteroids.

Change the numbers here to adjust how the game feels. All distances are in
pixels of the logical play area, all times are in seconds, and all speeds are
in pixels per second.
"""
import os

TITLE = "Space Asteroids"

# --- Screen -----------------------------------------------------------------
WIDTH, HEIGHT = 1280, 720      # logical play area (the window scales to fit)
FPS = 120                      # frame-rate cap; physics uses elapsed time
BG_COLOR = (6, 7, 16)
STAR_COUNT = 220

# --- Ship -------------------------------------------------------------------
SHIP_LENGTH = 24               # nose to base. Resize live: F1, then [ and ]
SHIP_TURN_SPEED = 270          # degrees per second
SHIP_THRUST = 320              # acceleration while thrusting
SHIP_MAX_SPEED = 350
SHIP_DRAG = 0.0                # fraction of speed lost per second (0 = none)
SHIP_COLOR = (225, 232, 245)
SHIP_DETAIL_COLOR = (10, 12, 24)
SHIP_WINDOW_COLOR = (40, 70, 130)
FLAME_COLORS = [(255, 220, 120), (255, 160, 60), (255, 110, 40)]

# --- Laser ------------------------------------------------------------------
BASIC_SHOTS = 1                # Classic: lasers on screen at once with the default cannon
LASER_SPEED = 640             # crosses the screen width in about 2 seconds
LASER_MAX_LIFE = 3.0           # safety limit; lasers normally leave the screen first
LASER_LENGTH = 12
LASER_COLOR = (150, 255, 240)

# --- Rocks ------------------------------------------------------------------
ROCK_RADIUS = {"XL": 60, "L": 35, "S": 18}
ROCK_SPEED = {"XL": (30, 60), "L": (45, 85), "S": (60, 110)}
ROCK_MAX_SPEED = 180           # cap after bounces
ROCK_BOUNCE = 1.0              # 1.0 = perfectly elastic rock-to-rock bounces
SPLIT_ANGLE = 45               # pieces fly off at +/- this angle from the parent
SPLIT_SPEED_FACTOR = 1.25      # piece speed relative to the parent's speed
SIBLING_NO_COLLIDE_TIME = 0.3  # fresh pieces ignore each other this long
ROCK_FILL_COLOR = (58, 58, 68)
ROCK_OUTLINE_COLOR = (200, 200, 212)
ROCK_CRATER_COLOR = (40, 40, 48)

# --- Rounds -----------------------------------------------------------------
FIRST_ROUND_ROCKS = 2
ROCKS_ADDED_PER_ROUND = 1
ROUND_CLEAR_TIME = 2.0         # pause between "round complete" and the next round
SPAWN_SAFE_DISTANCE = 150      # new rocks are kept at least this far from the ship
SPAWN_THREAT_TIME = 1.5        # ...and must not reach the ship within this time

# --- Lives and respawn ------------------------------------------------------
START_LIVES = 3
DEATH_TIME = 1.5               # explosion plays this long before respawn
COUNTDOWN_TIME = 3             # 3-2-1 before play starts or resumes
INVULN_TIME = 2.0              # invulnerability after a respawn
RESPAWN_CLEAR_RADIUS = 170     # rocks are moved out of this circle on respawn
RESPAWN_THREAT_TIME = 2.5      # ...along with rocks about to enter it
GAME_OVER_TIME = 5.0

# --- Scoring ----------------------------------------------------------------
SCORE = {"XL": 100, "L": 150, "S": 200}
ROUND_BONUS = 500

# --- High scores ------------------------------------------------------------
HIGHSCORE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "highscores.json")
HIGHSCORE_COUNT = 10
NAME_MAX_LENGTH = 12

# --- Pickups ----------------------------------------------------------------
PICKUP_CHANCE = 0.25           # chance an XL rock drops a pickup when first hit (design: 0.10)
ALIEN_PICKUP_CHANCE = {        # chance an alien shot down by the player drops a pickup
    "passive": 0.10,           # green
    "yellow": 0.25,            # yellow (green with thrusters)
    "shooter": 0.50,           # red
    "hunter": 1.00,            # purple
}
PICKUP_KINDS = ["split", "multi", "beam", "shield", "life"]   # picked with equal chance
PICKUP_LIFE = 30.0
PICKUP_BLINK_TIME = 5.0        # blinks during its last seconds
PICKUP_RADIUS = 16
MAX_LIVES = 9

# --- Weapon upgrades --------------------------------------------------------
SPLIT_SHOT_ANGLE = 45
SPLIT_SHOT_SETS = 2            # sets of 3 lasers allowed on screen at once
MULTI_SHOT_MAX = 6           # lasers on screen at once with multi shot
BEAM_TOTAL_TIME = 10.0         # seconds of beam in total, then the upgrade burns out
BEAM_HIT_PAUSE = 0.25          # after each hit: release and re-press Space, and wait this long
BEAM_IMMUNE_ANGLE = 4.0        # fresh pieces stay uncut until the ship turns this many degrees
BEAM_COLOR = (90, 180, 255)
SHIELD_TIME = 0.25             # each press of Space raises the shield for exactly this long
SHIELD_COOLDOWN = 0.5          # after the shield drops, before a press can raise it again
SHIELD_RADIUS = 0.9            # shield bubble radius, as a fraction of ship length
SHIELD_PIECE_IMMUNE = 0.25     # pieces knocked off by the shield can't be hit by it this long
SHIELD_COLOR = (180, 140, 255)

# --- Aliens -----------------------------------------------------------------
ALIEN_FIRST_ROUND = 3
SHOOTING_ALIEN_FIRST_ROUND = 5
ALIEN_DELAY = (35, 85)         # random wait between aliens (averages 60 s)
ALIEN_SPEED = 130              # about twice rock speed
ALIEN_RADIUS = 18
ALIEN_SHOTS_PER_PASS = 2
ALIEN_SHOT_SPEED = 380
ALIEN_SCORE = {"passive": 500, "yellow": 750, "shooter": 1000}
YELLOW_CHANCE = 0.5            # Classic and Alien Mode: chance a green alien comes as a yellow
YELLOW_THRUST = 220            # yellow aliens steer around rocks with thrusters
YELLOW_MAX_SPEED = 190
YELLOW_LOOKAHEAD = 0.9         # seconds ahead they watch for rocks (lower = clumsier)

# --- Alien Mode (game option 2) ---------------------------------------------
ALIEN_MODE_HIGHSCORE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                         "highscores_alien.json")
ALIEN_MODE_FIRST_ROUND_ROCKS = 2
ALIEN_MODE_ROCKS_ADDED_PER_ROUND = 1
ALIEN_MODE_BASIC_SHOTS = 2             # Alien Mode: default cannon fires two at a time
ALIEN_MODE_FIRST_ROUND_KILLS = 2      # aliens to shoot down in round 1; +1 each round
ALIEN_MODE_RED_KILLS_DIVISOR = 2       # red kills needed = round // this (round 4 -> 2, 6 -> 3)
ALIEN_MODE_MAX_ON_SCREEN = 2           # aliens on screen at once (purple included)
ALIEN_MODE_RESPAWN_AFTER_KILL = (5, 10)
ALIEN_MODE_RESPAWN_AFTER_ROCK = (2, 5)
ALIEN_MODE_SHOOTER_FIRE = (4.5, 8.0)   # seconds between shots for each red alien

# --- Rescue Mode (game option 3) ---------------------------------------------
RESCUE_HIGHSCORE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                     "highscores_rescue.json")
RESCUE_BASIC_SHOTS = 1
RESCUE_ROCKS_PER_ROUND = {"XL": 1, "L": 1, "S": 1}   # round n has n of each
RESCUE_GREENS_EVERY = 2                # one more yellow alien every 2 rounds: 1,1,2,2,3,3...
RESCUE_RED_FIRST_ROUND = 4             # one red alien from round 4 (after level 3)
RESCUE_RED_FIRE = (3.0, 5.0)           # seconds between its shots
RESCUE_RED_RETURN = (5, 10)            # a red the player shoots down comes back after this
RESCUE_ROCK_HITS = 3                   # shots to destroy a rock (no points, no pieces)
# Rock colours by damage: full strength is lightest, each hit darker. (fill, crater, outline)
RESCUE_ROCK_SHADES = [((118, 118, 130), (92, 92, 104), (225, 225, 235)),
                      ((80, 80, 92), (60, 60, 70), (165, 165, 178)),
                      ((46, 46, 54), (32, 32, 38), (110, 110, 122))]
RESCUE_FIRST_ROUND_ASTRONAUTS = 2      # round n has n + 1 astronauts
RESCUE_ASTRONAUTS_ADDED_PER_ROUND = 1
RESCUE_BASE_TIME = 30                  # seconds per round: base + per astronaut
RESCUE_TIME_PER_ASTRONAUT = 30
RESCUE_POINTS = 500                    # per astronaut picked up
RESCUE_TIME_BONUS = 25                 # per whole second left when the round is cleared
RESCUE_TIME_WARNING = 10               # timer turns red with this many seconds left
ASTRONAUT_RADIUS = 14                  # pickup reach (added to the ship's radius)
ASTRONAUT_MIN_SHIP_DISTANCE = 200      # never placed right next to the ship
ASTRONAUT_SPACING = 140                # astronauts are spread at least this far apart
ASTRONAUT_EDGE_MARGIN = 40

# --- Purple hunter aliens (Alien Mode) ---------------------------------------
HUNTER_DELAY = (40, 80)                # random wait between purple aliens
HUNTER_FIRST_ROUND_CLASSIC = 8         # Classic: purple aliens start after round 7
HUNTER_FIRST_ROUND_ALIEN_MODE = 1
HUNTER_SCORE = 2000
HUNTER_RADIUS = 18
HUNTER_THRUST = 260                    # acceleration from its thrusters
HUNTER_MAX_SPEED = 230
HUNTER_FIRE = (1.5, 2.5)               # seconds between shots
HUNTER_DISTANCE = (220, 420)           # likes to stay this far from the player
HUNTER_LOOKAHEAD = 1.2                 # seconds ahead it watches for rocks
HUNTER_COLOR = (170, 90, 230)

# --- Sound ------------------------------------------------------------------
SOUND_VOLUME = 0.6             # master volume, 0.0 to 1.0

# --- Debug ------------------------------------------------------------------
DEBUG_START = False            # F1 toggles the debug overlay in game
