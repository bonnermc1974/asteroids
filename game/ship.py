"""The player's rocket ship: drawing, momentum movement, and collision points."""
import random

import pygame
from pygame.math import Vector2

import config
from game.geometry import draw_offsets, wrap_position, wrapped_delta

# Rocket outline in units of ship length, nose pointing up (negative y).
BODY = [(0, -0.5), (0.06, -0.43), (0.11, -0.33), (0.15, -0.2), (0.17, -0.05),
        (0.165, 0.1), (0.15, 0.22), (0.12, 0.32), (0.08, 0.38),
        (-0.08, 0.38), (-0.12, 0.32), (-0.15, 0.22), (-0.165, 0.1),
        (-0.17, -0.05), (-0.15, -0.2), (-0.11, -0.33), (-0.06, -0.43)]
FIN_RIGHT = [(0.15, 0.04), (0.26, 0.2), (0.29, 0.46), (0.12, 0.33)]
FIN_LEFT = [(-x, y) for x, y in FIN_RIGHT]
CENTER_FIN = [(-0.035, 0.16), (0.035, 0.16), (0.04, 0.47), (-0.04, 0.47)]
BAND = ((-0.12, -0.31), (0.12, -0.31))
WINDOW_CENTER, WINDOW_RADIUS = (0, -0.12), 0.075
FLAME_X = (-0.06, 0.0, 0.06)
HIT_POINTS = [(0, -0.5), (0.11, -0.33), (-0.11, -0.33), (0.17, -0.05), (-0.17, -0.05),
              (0.15, 0.25), (-0.15, 0.25), (0.29, 0.46), (-0.29, 0.46), (0, 0.1), (0, 0.4)]


def _tx(points, pos, angle, length):
    return [pos + Vector2(x, y).rotate(angle) * length for x, y in points]


def draw_rocket(surf, pos, angle, length, thrusting=False):
    """Draw a rocket at pos. Also used for the lives icons and the splash screen."""
    pos = Vector2(pos)
    line_w = max(1, int(length / 22))
    if thrusting:
        for x in FLAME_X:
            flame = random.uniform(0.12, 0.35) * (1.3 if x == 0 else 1.0)
            a = pos + Vector2(x, 0.42).rotate(angle) * length
            b = pos + Vector2(x, 0.42 + flame).rotate(angle) * length
            pygame.draw.line(surf, random.choice(config.FLAME_COLORS), a, b, max(1, int(length / 10)))
    for fin in (FIN_LEFT, FIN_RIGHT):
        pts = _tx(fin, pos, angle, length)
        pygame.draw.polygon(surf, config.SHIP_COLOR, pts)
        pygame.draw.polygon(surf, config.SHIP_DETAIL_COLOR, pts, line_w)
    body = _tx(BODY, pos, angle, length)
    pygame.draw.polygon(surf, config.SHIP_COLOR, body)
    pygame.draw.polygon(surf, config.SHIP_DETAIL_COLOR, body, line_w)
    a, b = _tx(BAND, pos, angle, length)
    pygame.draw.line(surf, config.SHIP_DETAIL_COLOR, a, b, line_w)
    window = _tx([WINDOW_CENTER], pos, angle, length)[0]
    pygame.draw.circle(surf, config.SHIP_WINDOW_COLOR, window, max(1, WINDOW_RADIUS * length))
    pygame.draw.circle(surf, config.SHIP_DETAIL_COLOR, window, max(1, WINDOW_RADIUS * length), line_w)
    fin = _tx(CENTER_FIN, pos, angle, length)
    pygame.draw.polygon(surf, config.SHIP_COLOR, fin)
    pygame.draw.polygon(surf, config.SHIP_DETAIL_COLOR, fin, line_w)


class Ship:
    def __init__(self):
        self.length = config.SHIP_LENGTH
        self.reset(Vector2(config.WIDTH / 2, config.HEIGHT / 2))

    def reset(self, pos):
        self.pos = Vector2(pos)
        self.vel = Vector2()
        self.angle = 0.0          # 0 = nose up, increases clockwise
        self.thrusting = False
        self.invuln = 0.0
        self.alive = True

    @property
    def radius(self):
        return self.length * 0.4

    @property
    def forward(self):
        return Vector2(0, -1).rotate(self.angle)

    def nose(self):
        return self.pos + self.forward * self.length * 0.5

    def update(self, dt, keys):
        turn = 0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            turn -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            turn += 1
        self.angle = (self.angle + turn * config.SHIP_TURN_SPEED * dt) % 360

        self.thrusting = bool(keys[pygame.K_w] or keys[pygame.K_UP])
        if self.thrusting:
            self.vel += self.forward * config.SHIP_THRUST * dt
        if config.SHIP_DRAG:
            self.vel *= max(0.0, 1 - config.SHIP_DRAG * dt)
        if self.vel.length_squared() > config.SHIP_MAX_SPEED ** 2:
            self.vel.scale_to_length(config.SHIP_MAX_SPEED)

        self.pos += self.vel * dt
        wrap_position(self.pos)
        if self.invuln > 0:
            self.invuln -= dt

    def collides_with(self, rock):
        return self.touches(rock.pos, rock.collide_radius)

    def touches(self, center, radius):
        """True if any part of the ship is inside the circle (wrap-aware)."""
        for p in _tx(HIT_POINTS, self.pos, self.angle, self.length):
            if wrapped_delta(center, p).length() < radius:
                return True
        return False

    def draw(self, surf, time):
        if not self.alive:
            return
        if self.invuln > 0 and int(time * 12) % 2 == 0:
            return  # blink while invulnerable
        for ox, oy in draw_offsets(self.pos, self.length * 0.6):
            draw_rocket(surf, self.pos + Vector2(ox, oy), self.angle, self.length, self.thrusting)
