"""Rescue Mode: astronauts stranded in space. They stay put; rocks drift over them."""
import math
import random

import pygame
from pygame.math import Vector2

import config
from game.geometry import wrapped_delta

W, H = config.WIDTH, config.HEIGHT

SUIT = (235, 238, 245)
SUIT_SHADE = (170, 178, 195)
VISOR = (255, 190, 80)
PACK = (210, 120, 70)
BEACON = (120, 230, 255)


class Astronaut:
    def __init__(self, pos):
        self.pos = Vector2(pos)
        self.radius = config.ASTRONAUT_RADIUS
        self.alive = True
        self.angle = random.uniform(-30, 30)
        self.spin = random.choice((-1, 1)) * random.uniform(10, 25)   # a slow tumble
        self.phase = random.uniform(0, 10)

    def update(self, dt):
        self.angle += self.spin * dt

    def draw(self, surf, time):
        t = time + self.phase
        cx, cy = self.pos
        # A soft pulsing beacon ring, so astronauts can be spotted among the rocks.
        pulse = (t * 0.8) % 1.0
        ring = pygame.Surface((80, 80), pygame.SRCALPHA)
        alpha = int(160 * (1 - pulse))
        pygame.draw.circle(ring, (*BEACON, alpha), (40, 40), 12 + pulse * 26, 2)
        surf.blit(ring, (cx - 40, cy - 40))

        def p(x, y):
            v = Vector2(x, y).rotate(self.angle)
            return (cx + v.x, cy + v.y)

        wave = math.sin(t * 5) * 25            # one arm waves for help
        # backpack
        pygame.draw.polygon(surf, PACK, [p(-7, -3), p(7, -3), p(7, 9), p(-7, 9)])
        # legs
        pygame.draw.line(surf, SUIT_SHADE, p(-3, 9), p(-5, 17), 4)
        pygame.draw.line(surf, SUIT_SHADE, p(3, 9), p(5, 17), 4)
        # body
        pygame.draw.polygon(surf, SUIT, [p(-6, -4), p(6, -4), p(5, 11), p(-5, 11)])
        # arms: left hangs, right waves
        pygame.draw.line(surf, SUIT, p(-6, -2), p(-11, 7), 4)
        hand = Vector2(0, -11).rotate(30 + wave)
        pygame.draw.line(surf, SUIT, p(6, -2), p(6 + hand.x, -2 + hand.y), 4)
        # helmet and visor
        pygame.draw.circle(surf, SUIT, p(0, -10), 7)
        pygame.draw.circle(surf, VISOR, p(1, -10), 4)
        pygame.draw.circle(surf, (255, 240, 200), p(2, -11), 1)
        # blinking suit light
        if int(t * 3) % 2 == 0:
            pygame.draw.circle(surf, (255, 80, 80), p(0, 3), 2)


def place_astronauts(count, ship_pos, others=()):
    """Random spots, away from the ship and spread out from each other."""
    m = config.ASTRONAUT_EDGE_MARGIN
    placed = list(others)
    result = []
    for _ in range(count):
        pos = None
        for attempt in range(400):
            spacing = config.ASTRONAUT_SPACING * (1.0 if attempt < 300 else 0.5)
            cand = Vector2(random.uniform(m, W - m), random.uniform(m, H - m))
            if wrapped_delta(ship_pos, cand).length() < config.ASTRONAUT_MIN_SHIP_DISTANCE:
                continue
            if any(wrapped_delta(a.pos, cand).length() < spacing for a in placed):
                continue
            pos = cand
            break
        if pos is None:
            pos = cand
        a = Astronaut(pos)
        placed.append(a)
        result.append(a)
    return result
