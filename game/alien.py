"""Alien ships.

- Classic: an occasional green or red alien crosses the screen once, on a path
  planned to miss the rocks.
- Alien Mode: green and red aliens wrap around the screen like rocks, and rare
  purple hunters steer with thrusters, dodge rocks, and hunt the player.
"""
import random

import pygame
from pygame.math import Vector2

import config
from game.geometry import draw_offsets, segment_hits_circle, wrap_position, wrapped_delta

W, H = config.WIDTH, config.HEIGHT
BODY_COLORS = {"passive": (90, 200, 140), "yellow": (240, 210, 70), "shooter": (230, 95, 95),
               "hunter": config.HUNTER_COLOR}


def draw_saucer(surf, pos, r, body, time):
    cx, cy = pos
    dome = pygame.Rect(0, 0, r * 1.1, r * 1.0)
    dome.midbottom = (cx, cy + 1)
    pygame.draw.ellipse(surf, (160, 220, 255), dome)
    pygame.draw.ellipse(surf, (230, 245, 255), dome, 1)
    hull = pygame.Rect(0, 0, r * 2.4, r * 0.8)
    hull.center = (cx, cy + r * 0.15)
    pygame.draw.ellipse(surf, body, hull)
    pygame.draw.ellipse(surf, (240, 240, 240), hull, 1)
    for i in range(4):
        on = (int(time * 6) + i) % 2 == 0
        x = cx - r * 0.75 + i * r * 0.5
        pygame.draw.circle(surf, (255, 240, 150) if on else (90, 80, 50), (x, cy + r * 0.15), 2)


def rock_avoidance(pos, vel, radius, rocks, lookahead):
    """Steering away from rocks that will come close within `lookahead` seconds."""
    avoid = Vector2()
    for r in rocks:
        if not r.alive:
            continue
        rel = wrapped_delta(pos, r.pos)          # from me to the rock
        rv = r.vel - vel
        vv = rv.length_squared()
        t = 0.0
        if vv > 1e-6:
            t = max(0.0, min(lookahead, -rel.dot(rv) / vv))
        closest = rel + rv * t
        danger = r.collide_radius + radius + 40
        d = closest.length()
        if d >= danger:
            continue
        away = -closest if d > 1e-3 else Vector2(-rel.y, rel.x)
        if away.length_squared() < 1e-6:
            away = Vector2(1, 0)
        urgency = (danger - d) / danger * (1.0 + lookahead - t)
        avoid += away.normalize() * urgency
    return avoid


def draw_flame(surf, center, thrust, radius):
    """Thruster flame on the side opposite the thrust."""
    if thrust.length_squared() > 0:
        base = center - thrust * radius * 1.1
        tip = base - thrust * random.uniform(6, 14)
        pygame.draw.line(surf, random.choice(config.FLAME_COLORS), base, tip, 3)


class Alien:
    """Green (passive) or red (shooter) alien flying in a straight line.
    A yellow alien is a green with thrusters: it keeps its heading but steers around rocks.
    It still counts as a green ("passive") for quotas and never shoots."""

    def __init__(self, kind, pos, vel, cross_time=0.0, wraps=False):
        self.kind = kind
        self.radius = config.ALIEN_RADIUS
        self.pos = Vector2(pos)
        self.vel = Vector2(vel)
        self.age = 0.0
        self.alive = True
        self.hit_rock = False
        self.wraps = wraps          # Alien Mode: wraps like a rock and stays until destroyed
        self.respawns = wraps       # ...and comes back if a rock destroys it
        self.required = wraps       # ...and must be shot down to finish the round
        self.thrusters = False      # yellow aliens: see enable_thrusters()
        self.cruise = Vector2(vel)
        self.thrust = Vector2()
        self.fire_range = config.ALIEN_MODE_SHOOTER_FIRE
        self.fire_times = []
        self.fire_timer = 0.0
        if kind == "shooter":
            if wraps:
                self.fire_timer = random.uniform(*self.fire_range)
            else:
                self.fire_times = sorted(random.uniform(0.15, 0.85) * cross_time
                                         for _ in range(config.ALIEN_SHOTS_PER_PASS))

    @property
    def points(self):
        return config.ALIEN_SCORE[self.color_key]

    @property
    def color_key(self):
        return "yellow" if self.thrusters else self.kind

    def enable_thrusters(self):
        self.thrusters = True
        self.cruise = Vector2(self.vel)

    def set_fire_range(self, fire_range):
        self.fire_range = fire_range
        self.fire_timer = random.uniform(*fire_range)

    def _steer(self, dt, rocks):
        """Head back toward the cruise velocity, but swerve around rocks coming close."""
        steer = self.cruise - self.vel
        avoid = rock_avoidance(self.pos, self.vel, self.radius, rocks, config.YELLOW_LOOKAHEAD)
        if avoid.length_squared() > 0:
            steer = avoid.normalize() * config.YELLOW_MAX_SPEED * 2 + steer * 0.3
        if steer.length() > 10:
            self.thrust = steer.normalize()
            self.vel += self.thrust * min(config.YELLOW_THRUST, steer.length() * 3) * dt
        else:
            self.thrust = Vector2()
        if self.vel.length_squared() > config.YELLOW_MAX_SPEED ** 2:
            self.vel.scale_to_length(config.YELLOW_MAX_SPEED)

    def update(self, dt, game=None):
        if self.thrusters and game is not None:
            self._steer(dt, game.world.rocks)
        self.pos += self.vel * dt
        self.age += dt
        if self.wraps:
            wrap_position(self.pos)
            self.fire_timer -= dt
        else:
            margin = self.radius * 2
            if not (-margin <= self.pos.x <= W + margin and -margin <= self.pos.y <= H + margin):
                self.alive = False   # flew off the screen; classic aliens do not wrap

    def shot_due(self):
        if self.kind != "shooter":
            return False
        if self.wraps:
            if self.fire_timer <= 0:
                self.fire_timer = random.uniform(*self.fire_range)
                return True
            return False
        if self.fire_times and self.age >= self.fire_times[0]:
            self.fire_times.pop(0)
            return True
        return False

    def draw(self, surf, time):
        offsets = draw_offsets(self.pos, self.radius * 1.3) if self.wraps else [(0, 0)]
        for ox, oy in offsets:
            c = Vector2(self.pos.x + ox, self.pos.y + oy)
            if self.thrusters:
                draw_flame(surf, c, self.thrust, self.radius)
            draw_saucer(surf, c, self.radius, BODY_COLORS[self.color_key], time)


class Hunter:
    """Purple alien with thrusters: dodges rocks, roams the screen, and fires at the player."""
    kind = "hunter"
    respawns = False
    required = False
    wraps = True

    def __init__(self, pos):
        self.radius = config.HUNTER_RADIUS
        self.pos = Vector2(pos)
        self.vel = Vector2()
        self.alive = True
        self.hit_rock = False
        self.thrust = Vector2()            # current thrust direction (for the flame)
        self.fire_timer = random.uniform(*config.HUNTER_FIRE) + 1.0
        self.waypoint = None
        self.waypoint_timer = 0.0

    @property
    def points(self):
        return config.HUNTER_SCORE

    def _pick_waypoint(self, ship_pos):
        lo, hi = config.HUNTER_DISTANCE
        for _ in range(20):
            p = ship_pos + Vector2(random.uniform(lo, hi), 0).rotate(random.uniform(0, 360))
            if 60 < p.x < W - 60 and 60 < p.y < H - 60:
                return p
        return Vector2(random.uniform(100, W - 100), random.uniform(100, H - 100))

    def _avoidance(self, rocks):
        return rock_avoidance(self.pos, self.vel, self.radius, rocks, config.HUNTER_LOOKAHEAD)

    def update(self, dt, game):
        ship_pos = game.ship.pos
        self.waypoint_timer -= dt
        if (self.waypoint is None or self.waypoint_timer <= 0
                or wrapped_delta(self.pos, self.waypoint).length() < 60):
            self.waypoint = self._pick_waypoint(ship_pos)
            self.waypoint_timer = random.uniform(2.0, 4.0)

        to_wp = wrapped_delta(self.pos, self.waypoint)
        desired = Vector2()
        if to_wp.length_squared() > 1:
            desired = to_wp.normalize() * config.HUNTER_MAX_SPEED * min(1.0, to_wp.length() / 150)
        steer = desired - self.vel
        avoid = self._avoidance(game.world.rocks)
        if avoid.length_squared() > 0:
            steer = avoid.normalize() * config.HUNTER_MAX_SPEED * 2 + steer * 0.3

        if steer.length() > 10:
            self.thrust = steer.normalize()
            self.vel += self.thrust * min(config.HUNTER_THRUST, steer.length() * 3) * dt
        else:
            self.thrust = Vector2()
        if self.vel.length_squared() > config.HUNTER_MAX_SPEED ** 2:
            self.vel.scale_to_length(config.HUNTER_MAX_SPEED)
        self.pos += self.vel * dt
        wrap_position(self.pos)
        self.fire_timer -= dt

    def shot_due(self):
        if self.fire_timer <= 0:
            self.fire_timer = random.uniform(*config.HUNTER_FIRE)
            return True
        return False

    def draw(self, surf, time):
        for ox, oy in draw_offsets(self.pos, self.radius * 1.3):
            c = Vector2(self.pos.x + ox, self.pos.y + oy)
            draw_flame(surf, c, self.thrust, self.radius)
            draw_saucer(surf, c, self.radius, config.HUNTER_COLOR, time)
            pygame.draw.circle(surf, (220, 180, 255), c, self.radius * 1.35, 1)


class AlienShot:
    def __init__(self, pos, direction):
        self.pos = Vector2(pos)
        self.prev = Vector2(pos)
        self.vel = Vector2(direction).normalize() * config.ALIEN_SHOT_SPEED
        self.alive = True
        self.ignore = set()   # rocks this shot already split (and their pieces)

    def update(self, dt):
        self.prev = Vector2(self.pos)
        self.pos += self.vel * dt
        if not (0 <= self.pos.x < W and 0 <= self.pos.y < H):
            self.alive = False

    def hits(self, center, radius):
        return segment_hits_circle(self.prev, self.pos, center, radius)

    def draw(self, surf):
        tail = self.pos - self.vel.normalize() * 10
        pygame.draw.line(surf, (255, 90, 160), tail, self.pos, 3)
        pygame.draw.circle(surf, (255, 200, 230), self.pos, 3)


# --- placement ------------------------------------------------------------------
def plan_alien(kind, rocks):
    """Classic: pick an entry point and direction whose straight path misses every
    rock's predicted path. Returns an Alien, or None if no clear path was found."""
    radius = config.ALIEN_RADIUS
    speed = config.ALIEN_SPEED
    rock_data = [(r.pos.x, r.pos.y, r.vel.x, r.vel.y, r.collide_radius) for r in rocks]
    for _ in range(80):
        pos, target = _entry_and_exit(radius * 1.5)
        travel = target - pos
        vel = travel.normalize() * speed
        cross_time = travel.length() / speed
        if _path_clear(pos, vel, cross_time, rock_data, radius):
            return Alien(kind, pos, vel, cross_time)
    return None


def _entry_and_exit(out):
    """A point just outside one edge and a point just outside the opposite edge."""
    if random.random() < 0.6:   # mostly side to side
        y1, y2 = random.uniform(H * 0.1, H * 0.9), random.uniform(H * 0.1, H * 0.9)
        a, b = Vector2(-out, y1), Vector2(W + out, y2)
    else:
        x1, x2 = random.uniform(W * 0.1, W * 0.9), random.uniform(W * 0.1, W * 0.9)
        a, b = Vector2(x1, -out), Vector2(x2, H + out)
    return (a, b) if random.random() < 0.5 else (b, a)


def _path_clear(pos, vel, cross_time, rock_data, radius):
    step = 0.1
    for k in range(int(cross_time / step) + 1):
        t = k * step
        ax, ay = pos.x + vel.x * t, pos.y + vel.y * t
        for x, y, vx, vy, rr in rock_data:
            dx = (x + vx * t) - ax
            dy = (y + vy * t) - ay
            dx -= W * round(dx / W)
            dy -= H * round(dy / H)
            limit = rr + radius + 8
            if dx * dx + dy * dy < limit * limit:
                return False
    return True


def _safe_edge_spot(radius, rocks, ship, others, min_ship_distance, vel_fn):
    """A spot on the screen edge away from the ship and not overlapping rocks or aliens."""
    from game.world import World
    pos, vel = Vector2(0, 0), Vector2(0, 0)
    for _ in range(150):
        if random.uniform(0, W + H) < W:
            pos = Vector2(random.uniform(0, W), 0)
        else:
            pos = Vector2(0, random.uniform(0, H))
        vel = vel_fn()
        rel = wrapped_delta(ship.pos, pos)
        if rel.length() < min_ship_distance:
            continue
        if not World._safe_from_ship(pos, vel, radius, ship):
            continue
        if World._overlaps_any(pos, radius, rocks) or World._overlaps_any(pos, radius, others):
            continue
        break
    return pos, vel


def spawn_field_alien(kind, rocks, ship, others):
    """Alien Mode: a wrapping green/red alien entering at a safe spot on the edge."""
    def vel_fn():
        return Vector2(0, -1).rotate(random.uniform(0, 360)) * config.ALIEN_SPEED
    pos, vel = _safe_edge_spot(config.ALIEN_RADIUS, rocks, ship, others, 250, vel_fn)
    return Alien(kind, pos, vel, wraps=True)


def spawn_hunter(rocks, ship, others):
    pos, _ = _safe_edge_spot(config.HUNTER_RADIUS, rocks, ship, others, 400, lambda: Vector2())
    return Hunter(pos)
