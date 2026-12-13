"""The ship's current weapon: basic gun, split shot, multi shot, laser beam, or shield."""
import itertools

import config
from game.laser import Laser

BASIC, SPLIT, MULTI, BEAM, SHIELD = "basic", "split", "multi", "beam", "shield"
NAMES = {BASIC: "", SPLIT: "SPLIT SHOT", MULTI: "MULTI SHOT", BEAM: "LASER BEAM", SHIELD: "SHIELD"}
_volley_ids = itertools.count(1)


class Weapon:
    def __init__(self):
        self.basic_shots = config.BASIC_SHOTS   # set per game mode
        self.reset()

    def reset(self):
        self.set(BASIC)

    def set(self, kind):
        """Switch weapon. A new upgrade replaces the old one."""
        self.kind = kind
        self.beam_left = config.BEAM_TOTAL_TIME
        self.beam_pause = 0.0
        self.beam_locked = False   # after a hit, Space must be released and pressed again
        self.shield_up = False
        self.shield_time = 0.0     # seconds the shield has left while up
        self.shield_cooldown = 0.0

    @property
    def name(self):
        return NAMES[self.kind]

    # --- lasers --------------------------------------------------------------
    def fire(self, ship, lasers):
        """Return the new lasers fired by one press of Space (may be empty).
        The shield also fires the basic gun; the beam fires no lasers."""
        if self.kind == BEAM:
            return []
        if self.kind == MULTI:
            if len(lasers) >= config.MULTI_SHOT_MAX:
                return []
            angles = [0]
        elif self.kind == SPLIT:
            if len({l.volley for l in lasers}) >= config.SPLIT_SHOT_SETS:
                return []
            angles = [-config.SPLIT_SHOT_ANGLE, 0, config.SPLIT_SHOT_ANGLE]
        else:
            if len(lasers) >= self.basic_shots:   # default cannon (also used with the shield)
                return []
            angles = [0]
        volley = next(_volley_ids)
        shots = [Laser(ship.nose(), ship.forward.rotate(a), volley) for a in angles]
        return [s for s in shots if s.alive]

    # --- beam ----------------------------------------------------------------
    def update_beam(self, dt, held):
        """Returns True while the beam is on. Burns through BEAM_TOTAL_TIME in total."""
        if self.kind != BEAM:
            return False
        if not held:
            self.beam_locked = False
        if self.beam_pause > 0:
            self.beam_pause -= dt
            return False
        if held and not self.beam_locked and self.beam_left > 0:
            self.beam_left -= dt
            return True
        return False

    def beam_hit(self):
        """The beam hit something: it shuts off until Space is pressed again,
        and can't fire again until the cooldown has passed."""
        self.beam_locked = True
        self.beam_pause = config.BEAM_HIT_PAUSE

    @property
    def burned_out(self):
        return self.kind == BEAM and self.beam_left <= 0

    # --- shield --------------------------------------------------------------
    def press(self):
        """Space was pressed. If the shield is ready, it goes up for SHIELD_TIME, whether
        or not a shot can be fired. Presses while it's up or cooling down change nothing."""
        if self.kind == SHIELD and not self.shield_up and self.shield_cooldown <= 0:
            self.shield_up = True
            self.shield_time = config.SHIELD_TIME

    def update_shield(self, dt, held=False):
        """Returns True while the shield is up. Holding Space does not extend it."""
        if self.kind != SHIELD:
            return False
        if self.shield_up:
            self.shield_time -= dt
            if self.shield_time <= 0:
                self._drop_shield()
            return self.shield_up
        if self.shield_cooldown > 0:
            self.shield_cooldown -= dt
        return False

    def _drop_shield(self):
        self.shield_up = False
        self.shield_cooldown = config.SHIELD_COOLDOWN

    # --- HUD -----------------------------------------------------------------
    def bar(self):
        """(fraction, state) for the HUD bar, or None. state: 'ready', 'active' or 'cooldown'."""
        if self.kind == BEAM:
            return self.beam_left / config.BEAM_TOTAL_TIME, "ready"
        if self.kind == SHIELD:
            if self.shield_cooldown > 0:
                return 1 - self.shield_cooldown / config.SHIELD_COOLDOWN, "cooldown"
            if self.shield_up:
                return self.shield_time / config.SHIELD_TIME, "active"
            return 1.0, "ready"
        return None
