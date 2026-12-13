"""Game options: Classic, Alien Mode and Rescue Mode share the same engine with different rules."""
from dataclasses import dataclass

import config


@dataclass(frozen=True)
class Mode:
    key: str
    title: str
    highscore_file: str
    first_round_rocks: int
    rocks_added_per_round: int
    passing_aliens: bool        # Classic: an occasional alien crosses the screen
    alien_hunt: bool            # Alien Mode: each round needs a number of alien kills
    hunter_first_round: int     # first round purple aliens can appear
    basic_shots: int            # default cannon: lasers on screen at once
    rescue: bool = False        # Rescue Mode: pick up astronauts against the clock
    rock_hits: int = 1          # shots to destroy a rock
    rock_points: bool = True    # rocks score points and can drop upgrades
    pickups: bool = True        # upgrade drops from rocks and aliens
    alien_points: bool = True   # shooting an alien scores points

    def rocks_for_round(self, n):
        return self.first_round_rocks + (n - 1) * self.rocks_added_per_round

    def astronauts_for_round(self, n):
        if not self.rescue:
            return 0
        return config.RESCUE_FIRST_ROUND_ASTRONAUTS + (n - 1) * config.RESCUE_ASTRONAUTS_ADDED_PER_ROUND

    def time_for_round(self, n):
        return config.RESCUE_BASE_TIME + self.astronauts_for_round(n) * config.RESCUE_TIME_PER_ASTRONAUT

    def greens_for_round(self, n):
        """Rescue Mode: 1 green alien in rounds 1-2, 2 in rounds 3-4, and so on."""
        return (n + config.RESCUE_GREENS_EVERY - 1) // config.RESCUE_GREENS_EVERY

    def kills_for_round(self, n):
        """Alien Mode: (green kills, red kills) needed to finish round n.
        A purple kill counts as a red."""
        if not self.alien_hunt:
            return 0, 0
        total = config.ALIEN_MODE_FIRST_ROUND_KILLS + (n - 1)
        reds = n // config.ALIEN_MODE_RED_KILLS_DIVISOR
        return total - reds, reds


CLASSIC = Mode(
    key="classic", title="CLASSIC", highscore_file=config.HIGHSCORE_FILE,
    first_round_rocks=config.FIRST_ROUND_ROCKS, rocks_added_per_round=config.ROCKS_ADDED_PER_ROUND,
    passing_aliens=True, alien_hunt=False,
    hunter_first_round=config.HUNTER_FIRST_ROUND_CLASSIC,
    basic_shots=config.BASIC_SHOTS)

ALIEN = Mode(
    key="alien", title="ALIEN MODE", highscore_file=config.ALIEN_MODE_HIGHSCORE_FILE,
    first_round_rocks=config.ALIEN_MODE_FIRST_ROUND_ROCKS,
    rocks_added_per_round=config.ALIEN_MODE_ROCKS_ADDED_PER_ROUND,
    passing_aliens=False, alien_hunt=True,
    hunter_first_round=config.HUNTER_FIRST_ROUND_ALIEN_MODE,
    basic_shots=config.ALIEN_MODE_BASIC_SHOTS)

RESCUE = Mode(
    key="rescue", title="RESCUE MODE", highscore_file=config.RESCUE_HIGHSCORE_FILE,
    first_round_rocks=0, rocks_added_per_round=0,
    passing_aliens=False, alien_hunt=False,
    hunter_first_round=10 ** 9,              # no purple aliens
    basic_shots=config.RESCUE_BASIC_SHOTS,
    rescue=True, rock_hits=config.RESCUE_ROCK_HITS, rock_points=False,
    pickups=False, alien_points=False)

MODES = [CLASSIC, ALIEN, RESCUE]
