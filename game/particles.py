"""Explosion and dust effects."""
import random

import pygame
from pygame.math import Vector2


def _lerp_color(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


class Particle:
    __slots__ = ("pos", "vel", "life", "max_life", "c1", "c2", "size", "drag")

    def __init__(self, pos, vel, life, c1, c2, size, drag):
        self.pos, self.vel = pos, vel
        self.life = self.max_life = life
        self.c1, self.c2, self.size, self.drag = c1, c2, size, drag


class Debris:
    """A spinning line segment, used for pieces of the destroyed ship."""
    __slots__ = ("pos", "vel", "angle", "spin", "half", "life", "max_life")

    def __init__(self, pos, vel, half):
        self.pos, self.vel, self.half = pos, vel, half
        self.angle = random.uniform(0, 360)
        self.spin = random.uniform(-360, 360)
        self.life = self.max_life = random.uniform(1.0, 1.8)


class ParticleSystem:
    def __init__(self):
        self.particles = []
        self.debris = []

    def clear(self):
        self.particles.clear()
        self.debris.clear()

    def _emit(self, pos, count, speed, life, c1, c2, size, base_vel=None, drag=1.5):
        for _ in range(count):
            v = Vector2(1, 0).rotate(random.uniform(0, 360)) * random.uniform(*speed)
            if base_vel is not None:
                v += base_vel * 0.5
            self.particles.append(Particle(Vector2(pos), v, random.uniform(*life), c1, c2,
                                           random.uniform(*size), drag))

    def rock_hit(self, pos, radius, vel):
        s = radius / 60
        self._emit(pos, int(10 + 14 * s), (30, 90 + 60 * s), (0.3, 0.7),
                   (200, 200, 210), (60, 60, 70), (1.5, 3.0), vel)
        self._emit(pos, 6, (60, 160), (0.15, 0.35), (255, 240, 180), (255, 120, 40), (1.0, 2.0))

    def pulverize(self, pos, vel):
        self._emit(pos, 26, (40, 170), (0.3, 0.8), (255, 230, 150), (200, 60, 20), (1.5, 3.5), vel)
        self._emit(pos, 14, (20, 80), (0.4, 0.9), (190, 190, 200), (50, 50, 60), (1.5, 2.5), vel)

    def spark(self, pos):
        """A laser glancing off a rock that can't be broken."""
        self._emit(pos, 6, (40, 120), (0.1, 0.25), (220, 255, 255), (80, 140, 200), (1.0, 2.0))

    def rescue(self, pos):
        """An astronaut beamed aboard."""
        self._emit(pos, 24, (30, 140), (0.4, 0.9), (200, 245, 255), (60, 140, 255), (1.5, 3.0), drag=2.0)

    def ship_explosion(self, pos, vel, length):
        self._emit(pos, 60, (40, 220), (0.5, 1.4), (255, 255, 220), (255, 80, 20), (1.5, 4.0), vel, drag=1.0)
        self._emit(pos, 25, (20, 90), (0.8, 1.6), (255, 180, 80), (120, 30, 10), (2.0, 5.0), vel)
        for _ in range(7):
            v = Vector2(1, 0).rotate(random.uniform(0, 360)) * random.uniform(20, 90) + vel * 0.5
            self.debris.append(Debris(Vector2(pos), v, length * random.uniform(0.1, 0.25)))

    def update(self, dt):
        for p in self.particles:
            p.life -= dt
            p.vel *= max(0.0, 1 - p.drag * dt)
            p.pos += p.vel * dt
        self.particles = [p for p in self.particles if p.life > 0]
        for d in self.debris:
            d.life -= dt
            d.pos += d.vel * dt
            d.angle += d.spin * dt
        self.debris = [d for d in self.debris if d.life > 0]

    def draw(self, surf):
        for p in self.particles:
            t = 1 - p.life / p.max_life
            size = max(1, round(p.size * (1 - t * 0.6)))
            pygame.draw.circle(surf, _lerp_color(p.c1, p.c2, t), (int(p.pos.x), int(p.pos.y)), size)
        for d in self.debris:
            t = 1 - d.life / d.max_life
            offset = Vector2(d.half, 0).rotate(d.angle)
            pygame.draw.line(surf, _lerp_color((230, 235, 250), (60, 60, 80), t),
                             d.pos - offset, d.pos + offset, 2)
