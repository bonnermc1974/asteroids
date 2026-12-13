"""Pulse lasers fired by the ship. They do not wrap."""
import pygame
from pygame.math import Vector2

import config
from game.geometry import segment_point_distance, wrapped_delta


class Laser:
    def __init__(self, pos, direction, volley=0):
        self.volley = volley       # lasers fired by the same press share a volley id
        self.pos = Vector2(pos)
        self.prev = Vector2(pos)
        self.dir = Vector2(direction).normalize()
        self.vel = self.dir * config.LASER_SPEED
        self.life = config.LASER_MAX_LIFE
        self.alive = self._on_screen()

    def _on_screen(self):
        return 0 <= self.pos.x < config.WIDTH and 0 <= self.pos.y < config.HEIGHT

    def update(self, dt):
        self.prev = Vector2(self.pos)
        self.pos += self.vel * dt
        self.life -= dt
        if self.life <= 0 or not self._on_screen():
            self.alive = False

    def hits(self, rock):
        # Use the image of the rock nearest the laser, since rocks wrap.
        center = self.pos + wrapped_delta(self.pos, rock.pos)
        return segment_point_distance(self.prev, self.pos, center) < rock.collide_radius

    def draw(self, surf):
        tail = self.pos - self.dir * config.LASER_LENGTH
        pygame.draw.line(surf, config.LASER_COLOR, tail, self.pos, 3)
        pygame.draw.line(surf, (255, 255, 255), tail, self.pos, 1)
