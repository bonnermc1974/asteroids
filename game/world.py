"""The rock field: spawning, safe placement, and per-frame rock physics."""
import random

from pygame.math import Vector2

import config
from game.asteroid import Asteroid, resolve_rock_collisions
from game.geometry import threatens, wrapped_delta

W, H = config.WIDTH, config.HEIGHT


class World:
    def __init__(self):
        self.rocks = []
        self.lasers = []
        self.new_rocks = []   # pieces created this frame, added by commit_new_rocks()

    def clear(self):
        self.rocks.clear()
        self.lasers.clear()
        self.new_rocks.clear()

    def update_rocks(self, dt):
        for rock in self.rocks:
            rock.update(dt)
        resolve_rock_collisions(self.rocks)

    def commit_new_rocks(self):
        self.rocks = [r for r in self.rocks if r.alive] + self.new_rocks
        self.new_rocks = []

    def draw(self, surf):
        for rock in self.rocks:
            rock.draw(surf)
        for laser in self.lasers:
            laser.draw(surf)

    # --- placement helpers ---------------------------------------------------
    @staticmethod
    def _overlaps_any(pos, radius, rocks, margin=10):
        return any(wrapped_delta(pos, r.pos).length() < radius + r.radius + margin for r in rocks)

    @staticmethod
    def _edge_spawn(tier="XL"):
        """A spot on the screen edge, heading into the play area."""
        # Because the field wraps, the top/bottom and left/right edges are the same line.
        if random.uniform(0, W + H) < W:
            pos = Vector2(random.uniform(0, W), 0)
        else:
            pos = Vector2(0, random.uniform(0, H))
        target = Vector2(random.uniform(W * 0.2, W * 0.8), random.uniform(H * 0.2, H * 0.8))
        direction = wrapped_delta(pos, target).normalize().rotate(random.uniform(-25, 25))
        return pos, direction * random.uniform(*config.ROCK_SPEED[tier])

    @staticmethod
    def _safe_from_ship(pos, vel, radius, ship):
        rel = wrapped_delta(ship.pos, pos)
        if rel.length() < radius + ship.radius + config.SPAWN_SAFE_DISTANCE:
            return False
        return not threatens(rel, vel - ship.vel, radius + ship.radius + 40, config.SPAWN_THREAT_TIME)

    # --- spawning ------------------------------------------------------------
    def spawn_round(self, count, ship):
        """Add `count` XL rocks at the screen edge, never on or heading straight at the ship."""
        radius = config.ROCK_RADIUS["XL"]
        for _ in range(count):
            for _attempt in range(200):
                pos, vel = self._edge_spawn()
                if self._safe_from_ship(pos, vel, radius, ship) and not self._overlaps_any(pos, radius, self.rocks):
                    break
            self.rocks.append(Asteroid("XL", pos, vel))

    def spawn_mixed(self, counts, ship):
        """Rescue Mode: rocks of several sizes, e.g. {"XL": 2, "L": 2, "S": 2}, from the edges."""
        for tier, count in counts.items():
            radius = config.ROCK_RADIUS[tier]
            for _ in range(count):
                for _attempt in range(200):
                    pos, vel = self._edge_spawn(tier)
                    if (self._safe_from_ship(pos, vel, radius, ship)
                            and not self._overlaps_any(pos, radius, self.rocks)):
                        break
                self.rocks.append(Asteroid(tier, pos, vel))

    def spawn_decorative(self, count):
        """Drifting rocks behind the splash screen."""
        for _ in range(count):
            tier = random.choice(["XL", "XL", "L", "L", "S"])
            radius = config.ROCK_RADIUS[tier]
            for _attempt in range(100):
                pos = Vector2(random.uniform(0, W), random.uniform(0, H))
                if not self._overlaps_any(pos, radius, self.rocks):
                    break
            vel = Vector2(0, -1).rotate(random.uniform(0, 360)) * random.uniform(*config.ROCK_SPEED[tier])
            self.rocks.append(Asteroid(tier, pos, vel))

    # --- respawn -------------------------------------------------------------
    @staticmethod
    def _in_the_way(pos, vel, radius, center, ship_radius):
        rel = wrapped_delta(center, pos)
        if rel.length() < config.RESPAWN_CLEAR_RADIUS + radius:
            return True
        return threatens(rel, vel, radius + ship_radius + 40, config.RESPAWN_THREAT_TIME)

    def clear_area(self, center, ship_radius):
        """Move rocks out of a circle around `center`, keeping their direction and speed."""
        for rock in self.rocks:
            if not self._in_the_way(rock.pos, rock.vel, rock.radius, center, ship_radius):
                continue
            others = [r for r in self.rocks if r is not rock]
            for _attempt in range(300):
                pos = Vector2(random.uniform(0, W), random.uniform(0, H))
                if (not self._in_the_way(pos, rock.vel, rock.radius, center, ship_radius)
                        and not self._overlaps_any(pos, rock.radius, others)):
                    break
            rock.pos = pos
