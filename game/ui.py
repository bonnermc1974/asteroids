"""Text, HUD, and full-screen overlays (splash, countdown, game over, name entry)."""
import math
import random

import pygame
from pygame.math import Vector2

import config
from game.ship import draw_rocket

W, H = config.WIDTH, config.HEIGHT
TEXT = (235, 240, 255)
DIM = (140, 150, 175)
GOLD = (255, 210, 120)


class Fonts:
    def __init__(self):
        self._cache = {}

    def get(self, size, bold=False):
        key = (size, bold)
        if key not in self._cache:
            self._cache[key] = pygame.font.SysFont("consolas", size, bold=bold)
        return self._cache[key]


def text(surf, font, s, color, pos, anchor="center"):
    img = font.render(s, True, color)
    rect = img.get_rect(**{anchor: pos})
    surf.blit(img, rect)
    return rect


def make_starfield():
    surf = pygame.Surface((W, H))
    surf.fill(config.BG_COLOR)
    rng = random.Random(7)
    for _ in range(config.STAR_COUNT):
        b = rng.randint(60, 200)
        color = (b, b, min(255, b + 30))
        pos = (rng.randrange(W), rng.randrange(H))
        if rng.random() < 0.1:
            pygame.draw.circle(surf, color, pos, 1)
        else:
            surf.set_at(pos, color)
    return surf


_dim_overlay = None


def dim(surf, alpha=130):
    global _dim_overlay
    if _dim_overlay is None:
        _dim_overlay = pygame.Surface((W, H), pygame.SRCALPHA)
    _dim_overlay.fill((0, 0, 0, alpha))
    surf.blit(_dim_overlay, (0, 0))


def draw_hud(surf, fonts, score, lives, weapon=None):
    text(surf, fonts.get(34, True), f"{score:,}", TEXT, (W - 20, 12), "topright")
    for i in range(lives):
        draw_rocket(surf, Vector2(W - 30 - i * 22, 70), 0, 22)
    if weapon is None or not weapon.name:
        return
    text(surf, fonts.get(18, True), weapon.name, GOLD, (W - 20, 92), "topright")
    info = weapon.bar()
    if info is None:
        return
    frac, state = info
    if state == "cooldown":
        color = (255, 90, 70)
    elif weapon.kind == "shield":
        color = config.SHIELD_COLOR
    else:
        color = config.BEAM_COLOR
    bar = pygame.Rect(0, 0, 130, 8)
    bar.topright = (W - 20, 116)
    pygame.draw.rect(surf, (40, 50, 80), bar)
    fill = bar.copy()
    fill.width = int(bar.width * max(0.0, min(1.0, frac)))
    fill.topright = bar.topright
    pygame.draw.rect(surf, color, fill)
    pygame.draw.rect(surf, (150, 170, 210), bar, 1)


def mode_column_x(index, count=2):
    spacing = 600 if count <= 2 else 420
    return W / 2 + (index - (count - 1) / 2) * spacing


def draw_alien_quota(surf, fonts, need, time):
    """Alien Mode, top left: green and red aliens still to shoot down this round."""
    from game.alien import BODY_COLORS, draw_saucer
    font = fonts.get(24, True)
    x = 28
    for kind in ("passive", "shooter"):
        draw_saucer(surf, (x, 24), 10, BODY_COLORS[kind], time)
        rect = text(surf, font, f"x{max(0, need[kind])}", TEXT, (x + 18, 26), "midleft")
        x = rect.right + 28


def draw_rescue_status(surf, fonts, seconds, astronauts_left, total_time, time):
    """Rescue Mode, top left: the round clock and the astronauts still waiting."""
    from game.astronaut import Astronaut
    secs = max(0, math.ceil(seconds))
    warn = seconds <= config.RESCUE_TIME_WARNING
    color = (255, 90, 70) if warn and int(time * 4) % 2 == 0 else TEXT
    rect = text(surf, fonts.get(34, True), f"{secs // 60}:{secs % 60:02d}", color, (20, 12), "topleft")
    bar = pygame.Rect(20, rect.bottom + 4, 130, 6)
    pygame.draw.rect(surf, (40, 50, 80), bar)
    fill = bar.copy()
    fill.width = int(bar.width * max(0.0, min(1.0, seconds / max(1, total_time))))
    pygame.draw.rect(surf, (255, 90, 70) if warn else (120, 230, 255), fill)
    icon = Astronaut(Vector2(32, bar.bottom + 26))
    icon.angle, icon.phase = 0, 0
    icon.draw(surf, 0.4)
    text(surf, fonts.get(24, True), f"x{astronauts_left}", TEXT, (52, bar.bottom + 26), "midleft")


def draw_time_up(surf, fonts):
    text(surf, fonts.get(64, True), "TIME UP", (255, 120, 90), (W / 2, H / 2 - 120))


def draw_splash(surf, fonts, modes, scores, buttons, selected, mouse_pos):
    """Title, then one column per game mode: its high scores and its Start button."""
    dim(surf, 120)
    title = text(surf, fonts.get(80, True), config.TITLE.upper(), TEXT, (W / 2 + 30, 90))
    draw_rocket(surf, Vector2(title.left - 55, 90), 35, 70, thrusting=True)

    row_font = fonts.get(24 if len(modes) <= 2 else 22)
    half = 180 if len(modes) <= 2 else 160         # half width of a high-score column
    for i, mode in enumerate(modes):
        cx = mode_column_x(i, len(modes))
        is_selected = i == selected
        text(surf, fonts.get(32, True), mode.title, GOLD if is_selected else DIM, (cx, 175))
        text(surf, fonts.get(18), "HIGH SCORES", DIM, (cx, 205))
        entries = scores[mode.key].entries
        if not entries:
            text(surf, row_font, "No high scores yet", DIM, (cx, 260))
        for r, entry in enumerate(entries):
            y = 240 + r * 30
            text(surf, row_font, f"{r + 1}.", DIM, (cx - half + 10, y), "midright")
            text(surf, row_font, entry["name"], TEXT, (cx - half + 22, y), "midleft")
            text(surf, row_font, f"{entry['score']:,}", TEXT, (cx + half, y), "midright")

        button = buttons[i]
        hover = button.collidepoint(mouse_pos)
        fill = (40, 60, 110) if (hover or is_selected) else (20, 28, 55)
        pygame.draw.rect(surf, fill, button, border_radius=10)
        pygame.draw.rect(surf, (150, 190, 255) if is_selected else (80, 100, 140), button,
                         3 if is_selected else 2, border_radius=10)
        text(surf, fonts.get(30, True), "START", TEXT, button.center)

    text(surf, fonts.get(18), "Left/Right choose  |  Enter or click START  |  W/Up thrust   "
         "A/D turn   Space fire  |  Esc quit", DIM, (W / 2, 690))


def draw_countdown(surf, fonts, timer, round_number, mode_title=""):
    number = max(1, math.ceil(timer))
    label = f"{mode_title}  -  ROUND {round_number}" if mode_title else f"ROUND {round_number}"
    text(surf, fonts.get(36, True), label, GOLD, (W / 2, H / 2 - 270))
    text(surf, fonts.get(140, True), str(number), TEXT, (W / 2, H / 2 - 180))


def draw_round_clear(surf, fonts, round_number, bonus, label=""):
    text(surf, fonts.get(48, True), f"ROUND {round_number} COMPLETE", TEXT, (W / 2, H / 2 - 130))
    shown = f"{label}  +{bonus:,}" if label else f"+{bonus:,}"
    text(surf, fonts.get(36, True), shown, GOLD, (W / 2, H / 2 - 80))


def draw_game_over(surf, fonts, score):
    text(surf, fonts.get(90, True), "GAME OVER", TEXT, (W / 2, H / 2 - 50))
    text(surf, fonts.get(44), f"SCORE  {score:,}", GOLD, (W / 2, H / 2 + 40))


def draw_name_entry(surf, fonts, score, name, time, mode_title=""):
    dim(surf, 150)
    text(surf, fonts.get(64, True), "NEW HIGH SCORE!", GOLD, (W / 2, H / 2 - 150))
    if mode_title:
        text(surf, fonts.get(24), mode_title, DIM, (W / 2, H / 2 - 205))
    text(surf, fonts.get(40), f"{score:,}", TEXT, (W / 2, H / 2 - 80))
    text(surf, fonts.get(28), "Enter your name:", DIM, (W / 2, H / 2 - 10))
    box = pygame.Rect(0, 0, 420, 60)
    box.center = (W / 2, H / 2 + 60)
    pygame.draw.rect(surf, (20, 28, 55), box, border_radius=8)
    pygame.draw.rect(surf, (150, 190, 255), box, 2, border_radius=8)
    cursor = "_" if int(time * 2) % 2 == 0 else " "
    text(surf, fonts.get(36, True), name + cursor, TEXT, box.center)
    text(surf, fonts.get(20), "Press Enter to save", DIM, (W / 2, H / 2 + 130))


def draw_debug(surf, fonts, fps, ship_length, rock_count):
    lines = [f"DEBUG (F1 to hide)   FPS {fps:.0f}   rocks {rock_count}",
             f"Ship length: {ship_length}px   [ smaller   ] larger",
             "To keep a size, set SHIP_LENGTH in config.py",
             "1 split  2 multi  3 beam  7 shield  4 extra life   5 green  9 yellow  6 red  8 purple alien",
             "(upgrade keys are off in Rescue Mode)"]
    for i, line in enumerate(lines):
        text(surf, fonts.get(18), line, (120, 255, 160), (12, 10 + i * 22), "topleft")
