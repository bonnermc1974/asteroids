"""Asteroids: rugged rock shapes, splitting, and rock-to-rock bounce physics."""
import itertools
import math
import random

import pygame
from pygame.math import Vector2

import config
from game.geometry import draw_offsets, wrap_position

W, H = config.WIDTH, config.HEIGHT
NEXT_TIER = {"XL": "L", "L": "S", "S": None}
_family_ids = itertools.count(1)


class Asteroid:
    def __init__(self, tier, pos, vel, family=None):
        self.tier = tier
        self.radius = config.ROCK_RADIUS[tier]
        self.collide_radius = self.radius * 0.9
        self.mass = self.radius ** 2          # mass scales with area
        self.pos = Vector2(pos)
        self.vel = Vector2(vel)
        self.alive = True
        self.angle = random.uniform(0, 360)
        self.spin = random.uniform(-35, 35) * math.sqrt(60 / self.radius)
        # Pieces from the same split share a family and ignore each other briefly.
        self.family = family
        self.family_timer = config.SIBLING_NO_COLLIDE_TIME if family else 0.0
        # Set on pieces cut by the beam: the ship angle at the cut (see App.update_beam).
        self.beam_immune_angle = None
        self.shield_immune = 0.0   # seconds the shield can't hit this piece
        self.hits_taken = 0        # Rescue Mode: rocks take several shots
        self.shades = None         # Rescue Mode: colours by damage, lightest first
        self.shape = self._make_shape()
        self.craters = self._make_craters()

    def _make_shape(self):
        n = random.randint(11, 15)
        points = []
        for i in range(n):
            a = 360 * i / n + random.uniform(-0.35, 0.35) * 360 / n
            r = self.radius * random.uniform(0.78, 1.05)
            points.append(Vector2(0, -r).rotate(a))
        return points

    def _make_craters(self):
        count = {"XL": 3, "L": 2, "S": 1}[self.tier]
        craters = []
        for _ in range(count):
            offset = Vector2(0, -random.uniform(0, 0.45) * self.radius).rotate(random.uniform(0, 360))
            craters.append((offset, random.uniform(0.1, 0.2) * self.radius))
        return craters

    def update(self, dt):
        self.pos += self.vel * dt
        wrap_position(self.pos)
        self.angle = (self.angle + self.spin * dt) % 360
        if self.family_timer > 0:
            self.family_timer -= dt
        if self.shield_immune > 0:
            self.shield_immune -= dt

    def split(self):
        """Return the two pieces this rock breaks into (empty for S rocks)."""
        nxt = NEXT_TIER[self.tier]
        if nxt is None:
            return []
        speed = self.vel.length()
        if speed > 1:
            base = self.vel / speed
        else:
            base = Vector2(0, -1).rotate(random.uniform(0, 360))
        lo, hi = config.ROCK_SPEED[nxt]
        child_speed = max(lo, min(hi, speed * config.SPLIT_SPEED_FACTOR + random.uniform(5, 20)))
        family = next(_family_ids)
        child_radius = config.ROCK_RADIUS[nxt]
        children = []
        for sign in (-1, 1):
            direction = base.rotate(sign * config.SPLIT_ANGLE)
            pos = self.pos + direction * child_radius * 0.9
            wrap_position(pos)
            children.append(Asteroid(nxt, pos, direction * child_speed, family))
        return children

    def draw(self, surf):
        local = [p.rotate(self.angle) for p in self.shape]
        craters = [(off.rotate(self.angle), r) for off, r in self.craters]
        if self.shades:
            fill, crater, outline = self.shades[min(self.hits_taken, len(self.shades) - 1)]
            rim = outline
        else:
            fill, crater, outline = config.ROCK_FILL_COLOR, config.ROCK_CRATER_COLOR, config.ROCK_OUTLINE_COLOR
            rim = (85, 85, 98)
        for ox, oy in draw_offsets(self.pos, self.radius * 1.1):
            cx, cy = self.pos.x + ox, self.pos.y + oy
            pts = [(cx + p.x, cy + p.y) for p in local]
            pygame.draw.polygon(surf, fill, pts)
            for off, r in craters:
                pygame.draw.circle(surf, crater, (cx + off.x, cy + off.y), r)
                pygame.draw.circle(surf, rim if not self.shades else fill, (cx + off.x, cy + off.y), r, 1)
            pygame.draw.polygon(surf, outline, pts, 2)


def resolve_rock_collisions(rocks):
    """Bounce overlapping rocks off each other using their masses (wrap-aware)."""
    n = len(rocks)
    e = config.ROCK_BOUNCE
    for i in range(n):
        a = rocks[i]
        for j in range(i + 1, n):
            b = rocks[j]
            if a.family and a.family == b.family and (a.family_timer > 0 or b.family_timer > 0):
                continue
            dx = b.pos.x - a.pos.x
            dy = b.pos.y - a.pos.y
            dx -= W * round(dx / W)
            dy -= H * round(dy / H)
            rsum = a.collide_radius + b.collide_radius
            d2 = dx * dx + dy * dy
            if d2 >= rsum * rsum or d2 == 0:
                continue
            d = math.sqrt(d2)
            nx, ny = dx / d, dy / d
            total = a.mass + b.mass
            # Separation step: push apart so they don't stay stuck together.
            overlap = rsum - d
            a.pos.x -= nx * overlap * b.mass / total
            a.pos.y -= ny * overlap * b.mass / total
            b.pos.x += nx * overlap * a.mass / total
            b.pos.y += ny * overlap * a.mass / total
            # Impulse along the collision normal, only if moving toward each other.
            vn = (b.vel.x - a.vel.x) * nx + (b.vel.y - a.vel.y) * ny
            if vn < 0:
                jimp = -(1 + e) * vn / (1 / a.mass + 1 / b.mass)
                a.vel.x -= jimp * nx / a.mass
                a.vel.y -= jimp * ny / a.mass
                b.vel.x += jimp * nx / b.mass
                b.vel.y += jimp * ny / b.mass
    for r in rocks:
        wrap_position(r.pos)
        if r.vel.length_squared() > config.ROCK_MAX_SPEED ** 2:
            r.vel.scale_to_length(config.ROCK_MAX_SPEED)
