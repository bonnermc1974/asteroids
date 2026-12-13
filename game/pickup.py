"""Pickups dropped by XL rocks. They stay put until collected or expired."""
import math

import pygame
from pygame.math import Vector2

import config
from game.ship import draw_rocket

COLORS = {
    "split": (255, 200, 90),
    "multi": (120, 255, 160),
    "beam": (120, 200, 255),
    "shield": config.SHIELD_COLOR,
    "life": (255, 130, 170),
}


class Pickup:
    def __init__(self, pos, kind):
        self.pos = Vector2(pos)
        self.kind = kind
        self.radius = config.PICKUP_RADIUS
        self.life = config.PICKUP_LIFE
        self.age = 0.0

    @property
    def alive(self):
        return self.life > 0

    def update(self, dt):
        self.life -= dt
        self.age += dt

    def draw(self, surf, time):
        if self.life < config.PICKUP_BLINK_TIME and int(time * 8) % 2 == 0:
            return
        color = COLORS[self.kind]
        cx, cy = self.pos
        r = self.radius + math.sin(self.age * 4) * 1.5
        pygame.draw.circle(surf, (15, 20, 35), (cx, cy), r)
        pygame.draw.circle(surf, color, (cx, cy), r, 2)
        if self.kind == "split":
            base = (cx, cy + 7)
            for end in ((cx, cy - 8), (cx - 7, cy - 4), (cx + 7, cy - 4)):
                pygame.draw.line(surf, color, base, end, 2)
        elif self.kind == "multi":
            for i, dx in enumerate((-6, 0, 6)):
                top = cy - 7 + (i % 2) * 4
                pygame.draw.line(surf, color, (cx + dx, top), (cx + dx, top + 6), 2)
        elif self.kind == "beam":
            pygame.draw.line(surf, color, (cx, cy - 9), (cx, cy + 9), 4)
            pygame.draw.line(surf, (255, 255, 255), (cx, cy - 9), (cx, cy + 9), 1)
        elif self.kind == "shield":
            pygame.draw.circle(surf, color, (cx, cy), 9, 2)
            draw_rocket(surf, self.pos, 0, 11)
        else:
            draw_rocket(surf, self.pos, 0, 20)
