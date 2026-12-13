"""Game states and the main loop."""
import math
import random

import pygame
from pygame.math import Vector2

import config
from game import ui
from game.alien import AlienShot, plan_alien, spawn_field_alien, spawn_hunter
from game.astronaut import place_astronauts
from game.geometry import (angle_difference, draw_offsets, ray_circle_entry, ray_to_edge,
                           segment_point_distance, wrap_position, wrapped_delta)
from game.highscores import HighScores
from game.modes import CLASSIC, MODES
from game.particles import ParticleSystem
from game.pickup import Pickup
from game.ship import Ship
from game.sound import Sounds
from game.weapons import BEAM, MULTI, SHIELD, SPLIT, Weapon
from game.world import World

W, H = config.WIDTH, config.HEIGHT
CENTER = Vector2(W / 2, H / 2)

SPLASH = "splash"
COUNTDOWN = "countdown"
PLAYING = "playing"
DYING = "dying"
ROUND_CLEAR = "round_clear"
GAME_OVER = "game_over"
NAME_ENTRY = "name_entry"

ENTER_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER)


def new_alien_delay():
    return random.uniform(*config.ALIEN_DELAY)


def new_hunter_delay():
    return random.uniform(*config.HUNTER_DELAY)


class App:
    def __init__(self):
        pygame.display.set_caption(config.TITLE)
        self.window = pygame.display.set_mode((W, H), pygame.RESIZABLE)
        self.screen = pygame.Surface((W, H))
        self.clock = pygame.time.Clock()
        self.view = (1.0, 0, 0)                  # scale, x offset, y offset
        self.fonts = ui.Fonts()
        self.stars = ui.make_starfield()
        self.sounds = Sounds()
        self.scores = {m.key: HighScores(m.highscore_file) for m in MODES}
        self.mode = CLASSIC
        self.selected = 0                        # highlighted mode on the splash screen
        self.world = World()
        self.particles = ParticleSystem()
        self.ship = Ship()
        self.weapon = Weapon()
        self.pickups = []
        self.aliens = []
        self.alien_shots = []
        self.alien_timer = new_alien_delay()     # Classic: next passing alien
        self.hunter_timer = new_hunter_delay()   # next purple alien
        self.need = {"passive": 0, "shooter": 0} # Alien Mode: kills still needed this round
        self.spawn_timers = []                   # Alien Mode: pending alien arrivals
        self.astronauts = []                     # Rescue Mode: still waiting for pickup
        self.level_time = 0.0                    # Rescue Mode: seconds left this round
        self.time_up = False                     # Rescue Mode: the clock ran out
        self.round_bonus = 0                     # bonus shown on the round-complete screen
        self.rescue_timers = []                  # Rescue Mode: [seconds, kind] alien returns
        self.beam = None                         # (start, end) while the beam is on
        self.beam_held = False
        self.shield_on = False
        self.debug = config.DEBUG_START
        self.running = True
        self.time = 0.0
        self.score = 0
        self.lives = 0
        self.round = 1
        self.timer = 0.0
        self.pending_invuln = False
        self.name = ""
        self.start_buttons = []
        for i in range(len(MODES)):
            b = pygame.Rect(0, 0, 240, 60)
            b.center = (int(ui.mode_column_x(i, len(MODES))), 600)
            self.start_buttons.append(b)
        self.go_to_splash()

    # --- state changes -------------------------------------------------------
    def clear_aliens(self):
        self.aliens.clear()
        self.alien_shots.clear()

    def go_to_splash(self):
        self.state = SPLASH
        self.world.clear()
        self.particles.clear()
        self.pickups.clear()
        self.astronauts.clear()
        self.clear_aliens()
        self.beam = None
        self.world.spawn_decorative(6)

    def start_game(self, mode=None):
        self.mode = mode or MODES[self.selected]
        self.score = 0
        self.lives = config.START_LIVES
        self.round = 1
        self.world.clear()
        self.particles.clear()
        self.pickups.clear()
        self.clear_aliens()
        self.alien_timer = new_alien_delay()
        self.hunter_timer = new_hunter_delay()
        self.weapon.basic_shots = self.mode.basic_shots
        self.weapon.reset()
        self.ship.reset(CENTER)
        self.setup_round()
        self.begin_countdown(invuln=False)

    def setup_round(self):
        if self.mode.rescue:
            self.setup_rescue_round()
            return
        self.world.spawn_round(self.mode.rocks_for_round(self.round), self.ship)
        greens, reds = self.mode.kills_for_round(self.round)
        self.need = {"passive": greens, "shooter": reds}
        self.spawn_timers = []
        if self.mode.alien_hunt:
            for _ in range(config.ALIEN_MODE_MAX_ON_SCREEN):
                self.spawn_needed_alien()

    def setup_rescue_round(self):
        """Rescue Mode: a fresh field each round. Round n has n rocks of each size, n green
        aliens and n + 1 astronauts, and (1 + astronauts) minutes on the clock."""
        n = self.round
        self.ship.reset(CENTER)                  # every Rescue round starts mid-screen, at rest
        self.world.clear()
        self.clear_aliens()
        self.spawn_timers = []
        self.rescue_timers = []
        self.world.spawn_mixed({t: c * n for t, c in config.RESCUE_ROCKS_PER_ROUND.items()}, self.ship)
        for rock in self.world.rocks:
            rock.shades = config.RESCUE_ROCK_SHADES
        for _ in range(self.mode.greens_for_round(n)):
            self.spawn_rescue_alien("passive")
        if n >= config.RESCUE_RED_FIRST_ROUND:
            self.spawn_rescue_alien("shooter")
        self.astronauts = place_astronauts(self.mode.astronauts_for_round(n), self.ship.pos)
        self.level_time = self.mode.time_for_round(n)
        self.time_up = False

    def spawn_rescue_alien(self, kind):
        """Rescue Mode: every green is a yellow (thrusters); the one red fires at you."""
        alien = spawn_field_alien(kind, self.world.rocks, self.ship, self.live_aliens())
        if kind == "passive":
            alien.enable_thrusters()
        else:
            alien.set_fire_range(config.RESCUE_RED_FIRE)
        self.aliens.append(alien)

    def begin_countdown(self, invuln):
        self.state = COUNTDOWN
        self.timer = config.COUNTDOWN_TIME
        self.pending_invuln = invuln
        self.ship.thrusting = False
        self.beam = None
        self.beam_held = False
        self.shield_on = False

    def kill_ship(self):
        self.ship.alive = False
        self.lives -= 1
        self.weapon.reset()                      # upgrades last for the current life only
        self.beam = None
        self.beam_held = False
        self.shield_on = False
        self.particles.ship_explosion(self.ship.pos, self.ship.vel, self.ship.length)
        self.sounds.play("explosion")
        self.state = DYING
        self.timer = config.DEATH_TIME

    def after_death(self):
        self.world.lasers.clear()
        self.alien_shots.clear()
        if self.time_up:                         # out of time: retry with a fresh clock
            self.time_up = False
            self.level_time = self.mode.time_for_round(self.round)
        if self.lives > 0:
            self.ship.reset(CENTER)
            self.world.clear_area(CENTER, self.ship.radius)
            self.clear_aliens_from_center()
            self.begin_countdown(invuln=True)
        else:
            self.sounds.play("gameover")
            self.clear_aliens()
            self.pickups.clear()
            self.state = GAME_OVER
            self.timer = config.GAME_OVER_TIME

    def clear_aliens_from_center(self):
        """On respawn, move wrapping aliens out of the safe circle, like rocks."""
        for alien in self.aliens:
            if not alien.wraps:
                continue
            if not World._in_the_way(alien.pos, alien.vel, alien.radius, CENTER, self.ship.radius):
                continue
            for _ in range(300):
                pos = Vector2(random.uniform(0, W), random.uniform(0, H))
                if (not World._in_the_way(pos, alien.vel, alien.radius, CENTER, self.ship.radius)
                        and not World._overlaps_any(pos, alien.radius, self.world.rocks)):
                    break
            alien.pos = pos

    @property
    def scoreboard(self):
        return self.scores[self.mode.key]

    def finish_game_over(self):
        if self.scoreboard.qualifies(self.score):
            self.state = NAME_ENTRY
            self.name = ""
            pygame.key.start_text_input()
        else:
            self.go_to_splash()

    def save_name(self):
        self.scoreboard.add(self.name.strip() or "PLAYER", self.score)
        self.go_to_splash()

    def round_cleared(self):
        """Every rock is destroyed (and, in Alien Mode, enough aliens have been shot down)."""
        if self.mode.rescue:
            return not self.astronauts
        if self.world.rocks:
            return False
        return not self.mode.alien_hunt or (self.need["passive"] <= 0 and self.need["shooter"] <= 0)

    def round_complete(self):
        if self.mode.rescue:
            self.round_bonus = int(self.level_time) * config.RESCUE_TIME_BONUS
        else:
            self.round_bonus = config.ROUND_BONUS
        self.score += self.round_bonus
        self.clear_aliens()
        self.state = ROUND_CLEAR
        self.timer = config.ROUND_CLEAR_TIME

    def next_round(self):
        self.round += 1
        self.world.lasers.clear()
        self.setup_round()
        self.begin_countdown(invuln=False)

    # --- weapons and pickups -------------------------------------------------
    def try_fire(self):
        if not self.ship.alive:
            return
        self.weapon.press()                      # shield: a press raises it briefly
        shots = self.weapon.fire(self.ship, self.world.lasers)
        if shots:
            self.world.lasers.extend(shots)
            self.sounds.play("ping")

    def give(self, kind):
        if kind == "life":
            self.lives = min(config.MAX_LIVES, self.lives + 1)
        else:
            self.weapon.set(kind)

    def update_pickups(self, dt, can_collect):
        for p in self.pickups:
            p.update(dt)
            if (can_collect and self.ship.alive and p.alive
                    and wrapped_delta(self.ship.pos, p.pos).length() < self.ship.radius + p.radius):
                p.life = 0
                self.give(p.kind)
                self.sounds.play("pickup")
        self.pickups = [p for p in self.pickups if p.alive]

    def update_astronauts(self, dt, can_collect):
        for a in self.astronauts:
            a.update(dt)
            if (can_collect and self.ship.alive
                    and wrapped_delta(self.ship.pos, a.pos).length() < self.ship.radius + a.radius):
                a.alive = False
                self.score += config.RESCUE_POINTS
                self.particles.rescue(a.pos)
                self.sounds.play("pickup")
        self.astronauts = [a for a in self.astronauts if a.alive]

    # --- destruction ----------------------------------------------------------
    def destroy_rock(self, rock, by_player=True):
        """Split or pulverize a rock. Returns the new pieces."""
        rock.alive = False
        if by_player:
            self.score += config.SCORE[rock.tier]
            if rock.tier == "XL" and random.random() < config.PICKUP_CHANCE:
                self.pickups.append(Pickup(rock.pos, random.choice(config.PICKUP_KINDS)))
        children = rock.split()
        self.world.new_rocks.extend(children)
        if children:
            self.particles.rock_hit(rock.pos, rock.radius, rock.vel)
        else:
            self.particles.pulverize(rock.pos, rock.vel)
        self.sounds.play("pop_" + rock.tier)
        return children

    def shoot_rock(self, rock, at):
        """A laser hit. Most modes split the rock at once; Rescue Mode rocks take several
        shots, darken with each one, and then crumble away completely for no points."""
        if self.mode.rock_hits <= 1:
            self.destroy_rock(rock)
            return
        rock.hits_taken += 1
        if rock.hits_taken < self.mode.rock_hits:
            self.particles.spark(at)
            self.particles.rock_hit(at, rock.radius * 0.4, rock.vel)
            self.sounds.play("pop_S")
            return
        rock.alive = False
        self.particles.rock_hit(rock.pos, rock.radius, rock.vel)
        self.particles.pulverize(rock.pos, rock.vel)
        self.sounds.play("pop_" + rock.tier)

    def destroy_alien(self, alien):
        """The player shot or rammed an alien."""
        alien.alive = False
        if self.mode.alien_points:
            self.score += alien.points
        if self.mode.alien_hunt:
            self.count_alien_kill(alien.kind)
        if self.mode.rescue and alien.kind == "shooter":   # the red comes back after a while
            self.rescue_timers.append([random.uniform(*config.RESCUE_RED_RETURN), "shooter"])
        if self.mode.pickups and random.random() < config.ALIEN_PICKUP_CHANCE[getattr(alien, "color_key", alien.kind)]:
            # Keep the pickup reachable even if the alien was hit right at the edge.
            r = config.PICKUP_RADIUS
            pos = Vector2(min(max(alien.pos.x, r), W - r), min(max(alien.pos.y, r), H - r))
            self.pickups.append(Pickup(pos, random.choice(config.PICKUP_KINDS)))
        self.particles.pulverize(alien.pos, alien.vel)
        self.particles.ship_explosion(alien.pos, alien.vel, alien.radius * 2)
        self.sounds.play("pop_XL")

    def live_aliens(self):
        return [a for a in self.aliens if a.alive]

    def shooter_on_screen(self):
        """Only one alien that fires at the player (red or purple) is allowed at a time."""
        return any(a.alive and a.kind in ("shooter", "hunter") for a in self.aliens)

    # --- Alien Mode quotas ---------------------------------------------------------
    def count_alien_kill(self, kind):
        """Purple kills count as red. Kills beyond the quota count toward the other colour."""
        primary = "passive" if kind == "passive" else "shooter"
        other = "shooter" if primary == "passive" else "passive"
        if self.need[primary] > 0:
            self.need[primary] -= 1
        elif self.need[other] > 0:
            self.need[other] -= 1

    def spawn_needed_alien(self):
        """Bring in a green or red alien if the round still needs kills and there's room."""
        live = self.live_aliens()
        if len(live) >= config.ALIEN_MODE_MAX_ON_SCREEN:
            return
        greens_open = self.need["passive"] - sum(a.kind == "passive" for a in live)
        reds_open = self.need["shooter"] - sum(a.kind in ("shooter", "hunter") for a in live)
        options = []
        if greens_open > 0:
            options.append("passive")
        if reds_open > 0 and not self.shooter_on_screen():
            options.append("shooter")
        if options:
            kind = random.choice(options)
            alien = spawn_field_alien(kind, self.world.rocks, self.ship, live)
            if kind == "passive" and random.random() < config.YELLOW_CHANCE:
                alien.enable_thrusters()         # a yellow: counts as a green
            self.aliens.append(alien)

    def update_alien_arrivals(self, dt):
        """Alien Mode: count down pending arrivals and keep the two slots filled."""
        self.spawn_timers = [t - dt for t in self.spawn_timers]
        for _ in [t for t in self.spawn_timers if t <= 0]:
            self.spawn_needed_alien()
        self.spawn_timers = [t for t in self.spawn_timers if t > 0]
        live = self.live_aliens()
        greens_open = max(0, self.need["passive"] - sum(a.kind == "passive" for a in live))
        reds_open = max(0, self.need["shooter"] - sum(a.kind in ("shooter", "hunter") for a in live))
        if greens_open + reds_open > len(self.spawn_timers) and \
                len(live) + len(self.spawn_timers) < config.ALIEN_MODE_MAX_ON_SCREEN:
            self.spawn_timers.append(random.uniform(*config.ALIEN_MODE_RESPAWN_AFTER_KILL))

    # --- per-frame updates ----------------------------------------------------
    def update_lasers(self, dt):
        for laser in self.world.lasers:
            laser.update(dt)
            if not laser.alive:
                continue
            for rock in self.world.rocks:
                if rock.alive and laser.hits(rock):
                    laser.alive = False       # a laser stops at the first rock it hits
                    self.shoot_rock(rock, laser.pos)
                    break
            if not laser.alive:
                continue
            for alien in self.live_aliens():
                center = laser.pos + wrapped_delta(laser.pos, alien.pos)
                if segment_point_distance(laser.prev, laser.pos, center) < alien.radius:
                    laser.alive = False
                    self.destroy_alien(alien)
                    break
        self.world.lasers = [l for l in self.world.lasers if l.alive]

    def update_beam(self, dt, held):
        held = held and self.ship.alive and self.weapon.kind == BEAM
        self.beam = None
        on = self.weapon.update_beam(dt, held)
        self.beam_held = held and not self.weapon.beam_locked   # hum only while the beam is live
        if on:
            self.fire_beam()
        elif not held:
            for rock in self.world.rocks:
                rock.beam_immune_angle = None
        if self.weapon.burned_out:
            self.weapon.reset()                  # 10 seconds used up: back to the basic gun

    def fire_beam(self):
        """The beam stops at the first rock (or alien) it hits and cuts it."""
        start = self.ship.nose()
        direction = self.ship.forward
        length = (ray_to_edge(start, direction) - start).length()
        angle = self.ship.angle
        first, first_t = None, length
        for rock in self.world.rocks:
            if not rock.alive:
                continue
            t = ray_circle_entry(start, direction, length, rock.pos, rock.collide_radius)
            if t is None:
                rock.beam_immune_angle = None
                continue
            # Fresh pieces flying clear aren't hit again until the ship turns the beam onto them.
            if (rock.beam_immune_angle is not None
                    and angle_difference(angle, rock.beam_immune_angle) < config.BEAM_IMMUNE_ANGLE):
                continue
            if t < first_t:
                first, first_t = rock, t
        first_alien = None
        for alien in self.live_aliens():
            t = ray_circle_entry(start, direction, length, alien.pos, alien.radius)
            if t is not None and t < first_t:
                first_alien, first_t = alien, t
        self.beam = (start, start + direction * first_t)
        if first_alien is not None:
            self.destroy_alien(first_alien)
        elif first is not None:
            for piece in self.destroy_rock(first):
                piece.beam_immune_angle = angle
        else:
            return
        self.weapon.beam_hit()

    def shield_radius(self):
        return self.ship.length * config.SHIELD_RADIUS

    def update_shield(self, dt, held):
        self.shield_on = self.weapon.update_shield(dt, held and self.ship.alive)

    def shield_ram(self):
        """With the shield up, rocks and aliens the ship touches break instead of the ship."""
        sr = self.shield_radius()
        for rock in self.world.rocks:
            if (not rock.alive or rock.shield_immune > 0
                    or wrapped_delta(self.ship.pos, rock.pos).length() >= sr + rock.collide_radius):
                continue
            for piece in self.destroy_rock(rock):
                # Push pieces just outside the shield so one ram doesn't grind a rock to dust.
                away = wrapped_delta(self.ship.pos, piece.pos)
                if away.length_squared() < 1e-6:
                    away = Vector2(0, -1).rotate(random.uniform(0, 360))
                need = sr + piece.collide_radius + 2
                if away.length() < need:
                    piece.pos = self.ship.pos + away.normalize() * need
                    wrap_position(piece.pos)
                piece.shield_immune = config.SHIELD_PIECE_IMMUNE
        for alien in self.live_aliens():
            if wrapped_delta(self.ship.pos, alien.pos).length() < sr + alien.radius:
                self.destroy_alien(alien)
        for shot in self.alien_shots:
            if segment_point_distance(shot.prev, shot.pos, self.ship.pos) < sr:
                shot.alive = False               # the shield blocks alien shots

    def update_aliens(self, dt, may_spawn):
        if may_spawn:
            self.maybe_spawn_aliens(dt)

        for alien in self.aliens:
            alien.update(dt, self)
            if not alien.alive:
                continue
            for rock in self.world.rocks:
                if rock.alive and wrapped_delta(alien.pos, rock.pos).length() < alien.radius + rock.collide_radius:
                    alien.alive = False        # touched a rock: no points
                    self.particles.rock_hit(alien.pos, alien.radius, alien.vel)
                    if self.mode.rescue:       # Rescue Mode: the same kind returns in 2-5 s
                        self.rescue_timers.append(
                            [random.uniform(*config.ALIEN_MODE_RESPAWN_AFTER_ROCK), alien.kind])
                    elif alien.respawns:       # Alien Mode: another arrives in 2-5 s
                        self.spawn_timers.append(random.uniform(*config.ALIEN_MODE_RESPAWN_AFTER_ROCK))
                    break
            if alien.alive and alien.shot_due() and self.ship.alive:
                direction = self.ship.pos - alien.pos
                if direction.length_squared() > 0:
                    self.alien_shots.append(AlienShot(alien.pos, direction))
                    self.sounds.play("alien_shot")
        self.aliens = self.live_aliens()

        for shot in self.alien_shots:
            shot.update(dt)
            if not shot.alive:
                continue
            # Alien shots split every rock they pass through and keep going (no points).
            for rock in self.world.rocks:
                if rock.alive and rock not in shot.ignore and shot.hits(rock.pos, rock.collide_radius):
                    if self.mode.rock_hits > 1:  # Rescue Mode: one hit of damage, then keep going
                        shot.ignore.add(rock)
                        self.shoot_rock(rock, shot.pos)
                    else:
                        shot.ignore.update(self.destroy_rock(rock, by_player=False))
        self.alien_shots = [s for s in self.alien_shots if s.alive]

    def maybe_spawn_aliens(self, dt):
        if self.mode.passing_aliens and self.round >= config.ALIEN_FIRST_ROUND \
                and not any(not a.wraps for a in self.aliens):
            self.alien_timer -= dt
            if self.alien_timer <= 0:
                self.spawn_passing_alien()
        if self.mode.alien_hunt:
            self.update_alien_arrivals(dt)
        if self.mode.rescue:                     # aliens due back (hit by a rock, or the red)
            for entry in self.rescue_timers:
                entry[0] -= dt
            due = [e for e in self.rescue_timers if e[0] <= 0]
            self.rescue_timers = [e for e in self.rescue_timers if e[0] > 0]
            for _, kind in due:
                if kind == "shooter" and self.shooter_on_screen():
                    self.rescue_timers.append([1.0, kind])
                else:
                    self.spawn_rescue_alien(kind)
        if self.round >= self.mode.hunter_first_round and not any(a.kind == "hunter" for a in self.aliens):
            self.hunter_timer -= dt
            if self.hunter_timer <= 0:
                self.spawn_hunter()

    def spawn_passing_alien(self, kind=None, yellow=None):
        """Classic: one alien crosses the screen on a path that misses the rocks.
        Half of the greens come as yellows, which also swerve around rocks with thrusters."""
        if kind is None:
            shooter_ok = self.round >= config.SHOOTING_ALIEN_FIRST_ROUND and not self.shooter_on_screen()
            kind = "shooter" if shooter_ok and random.random() < 0.5 else "passive"
        alien = plan_alien(kind, self.world.rocks)
        if alien is None:
            self.alien_timer = 2.0               # no clear path right now; try again soon
        else:
            if yellow is None:
                yellow = random.random() < config.YELLOW_CHANCE
            if kind == "passive" and yellow:
                alien.enable_thrusters()
            self.aliens.append(alien)
            self.alien_timer = new_alien_delay()

    def spawn_hunter(self, force=False):
        """Purple alien. It takes the one 'shooter' slot, and in Alien Mode one of the two places."""
        room = not self.mode.alien_hunt or len(self.live_aliens()) < config.ALIEN_MODE_MAX_ON_SCREEN
        if not force and (self.shooter_on_screen() or not room):
            self.hunter_timer = 3.0              # wait for the slot to free up
            return
        self.aliens.append(spawn_hunter(self.world.rocks, self.ship, self.aliens))
        self.hunter_timer = new_hunter_delay()

    def check_ship_collision(self):
        if not self.ship.alive:
            return
        if self.shield_on:
            self.shield_ram()
            return
        if self.ship.invuln > 0:
            return
        hit = any(self.ship.collides_with(r) for r in self.world.rocks)
        if not hit:
            hit = any(self.ship.touches(a.pos, a.radius) for a in self.live_aliens())
        if not hit:
            for shot in self.alien_shots:
                if segment_point_distance(shot.prev, shot.pos, self.ship.pos) < self.ship.radius:
                    shot.alive = False
                    hit = True
                    break
        if hit:
            self.kill_ship()

    def step_world(self, dt, keys, ship_active):
        if ship_active:
            self.ship.update(dt, keys)
        self.world.update_rocks(dt)
        self.update_pickups(dt, can_collect=ship_active)
        self.update_astronauts(dt, can_collect=ship_active)
        self.update_aliens(dt, may_spawn=(self.state == PLAYING))
        self.update_lasers(dt)
        held = bool(ship_active and keys[pygame.K_SPACE])
        self.update_beam(dt, held)
        self.update_shield(dt, held)
        if ship_active:
            self.check_ship_collision()
        self.world.commit_new_rocks()
        self.aliens = self.live_aliens()

    def update(self, dt, keys):
        self.time += dt
        self.particles.update(dt)
        st = self.state
        if st in (SPLASH, GAME_OVER):
            self.world.update_rocks(dt)
            if st == GAME_OVER:
                self.timer -= dt
                if self.timer <= 0:
                    self.finish_game_over()
        elif st == COUNTDOWN:
            self.timer -= dt
            if self.timer <= 0:
                self.state = PLAYING
                if self.pending_invuln:
                    self.ship.invuln = config.INVULN_TIME
        elif st == PLAYING:
            self.step_world(dt, keys, ship_active=True)
            if self.mode.rescue and self.state == PLAYING:
                self.level_time -= dt
                if self.level_time <= 0 and self.astronauts:
                    self.level_time = 0
                    self.time_up = True
                    self.kill_ship()             # out of time costs a life
            if self.state == PLAYING and self.round_cleared():
                self.round_complete()
        elif st == DYING:
            self.step_world(dt, keys, ship_active=False)
            self.timer -= dt
            if self.timer <= 0:
                self.after_death()
        elif st == ROUND_CLEAR:
            self.step_world(dt, keys, ship_active=True)
            self.timer -= dt
            if self.timer <= 0 and self.state == ROUND_CLEAR:
                self.next_round()
        self.sync_loops()

    def sync_loops(self):
        active = self.state in (PLAYING, DYING, ROUND_CLEAR)
        if self.mode.alien_hunt:   # Alien Mode: aliens are everywhere, so beep only for purple ones
            beeping = any(a.kind == "hunter" for a in self.aliens)
        else:
            beeping = bool(self.aliens)
        self.sounds.set_loop("alien_beeps", active and beeping)
        self.sounds.set_loop("beam", active and self.beam_held)
        self.sounds.set_loop("shield", active and self.shield_on)

    # --- input ---------------------------------------------------------------
    def to_logical(self, pos):
        scale, ox, oy = self.view
        return ((pos[0] - ox) / scale, (pos[1] - oy) / scale)

    def handle_event(self, e):
        if e.type == pygame.QUIT:
            self.running = False
        elif e.type == pygame.KEYDOWN:
            self.handle_key(e)
        elif e.type == pygame.TEXTINPUT and self.state == NAME_ENTRY:
            for ch in e.text:
                if ch.isprintable() and len(self.name) < config.NAME_MAX_LENGTH:
                    self.name += ch
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.state == SPLASH:
            pos = self.to_logical(e.pos)
            for i, button in enumerate(self.start_buttons):
                if button.collidepoint(pos):
                    self.selected = i
                    self.start_game()

    def handle_debug_key(self, key):
        if key == pygame.K_LEFTBRACKET:
            self.ship.length = max(8, self.ship.length - 2)
        elif key == pygame.K_RIGHTBRACKET:
            self.ship.length = min(120, self.ship.length + 2)
        elif self.state == PLAYING and not self.mode.rescue:
            gifts = {pygame.K_1: SPLIT, pygame.K_2: MULTI, pygame.K_3: BEAM, pygame.K_4: "life",
                     pygame.K_7: SHIELD}
            if key in gifts:
                self.give(gifts[key])
            elif key in (pygame.K_5, pygame.K_6, pygame.K_9):
                kind = "shooter" if key == pygame.K_6 else "passive"
                yellow = key == pygame.K_9
                if self.mode.passing_aliens:
                    self.spawn_passing_alien(kind, yellow=yellow)
                elif self.mode.rescue:
                    self.spawn_rescue_alien(kind)
                else:
                    alien = spawn_field_alien(kind, self.world.rocks, self.ship, self.aliens)
                    if yellow:
                        alien.enable_thrusters()
                    self.aliens.append(alien)
            elif key == pygame.K_8:
                self.spawn_hunter(force=True)

    def handle_key(self, e):
        if e.key == pygame.K_F1:
            self.debug = not self.debug
            return
        if self.debug and self.state != NAME_ENTRY:
            self.handle_debug_key(e.key)

        st = self.state
        if st == SPLASH:
            if e.key in ENTER_KEYS:
                self.start_game()
            elif e.key in (pygame.K_LEFT, pygame.K_a):
                self.selected = (self.selected - 1) % len(MODES)
            elif e.key in (pygame.K_RIGHT, pygame.K_d):
                self.selected = (self.selected + 1) % len(MODES)
            elif e.key == pygame.K_ESCAPE:
                self.running = False
        elif st == NAME_ENTRY:
            if e.key == pygame.K_BACKSPACE:
                self.name = self.name[:-1]
            elif e.key in ENTER_KEYS or e.key == pygame.K_ESCAPE:
                self.save_name()
        elif st == GAME_OVER:
            if e.key in ENTER_KEYS and self.timer < config.GAME_OVER_TIME - 1:
                self.finish_game_over()
        else:
            if e.key == pygame.K_SPACE and st in (PLAYING, ROUND_CLEAR):
                self.try_fire()
            elif e.key == pygame.K_ESCAPE:
                self.go_to_splash()

    # --- drawing -------------------------------------------------------------
    def draw_beam(self, surf):
        start, end = self.beam
        width = 5 + int(self.time * 30) % 2
        pygame.draw.line(surf, config.BEAM_COLOR, start, end, width)
        pygame.draw.line(surf, (235, 250, 255), start, end, 2)

    def draw_shield(self, surf):
        r = self.shield_radius() + math.sin(self.time * 25) * 1.5
        for ox, oy in draw_offsets(self.ship.pos, r):
            c = (self.ship.pos.x + ox, self.ship.pos.y + oy)
            pygame.draw.circle(surf, config.SHIELD_COLOR, c, r, 2)
            pygame.draw.circle(surf, (110, 85, 170), c, r - 4, 1)

    def draw(self):
        s = self.screen
        s.blit(self.stars, (0, 0))
        for p in self.pickups:
            p.draw(s, self.time)                 # drawn first: rocks fly over pickups
        for a in self.astronauts:
            a.draw(s, self.time)                 # ...and over astronauts
        self.world.draw(s)
        for shot in self.alien_shots:
            shot.draw(s)
        for alien in self.aliens:
            alien.draw(s, self.time)
        if self.beam:
            self.draw_beam(s)
        if self.state in (COUNTDOWN, PLAYING, ROUND_CLEAR):
            self.ship.draw(s, self.time)
            if self.shield_on:
                self.draw_shield(s)
        self.particles.draw(s)

        mode_title = self.mode.title if self.mode is not CLASSIC else ""
        if self.mode.rescue and self.state in (COUNTDOWN, PLAYING, DYING, ROUND_CLEAR):
            ui.draw_rescue_status(s, self.fonts, self.level_time, len(self.astronauts),
                                  self.mode.time_for_round(self.round), self.time)
        if self.state == DYING and self.time_up:
            ui.draw_time_up(s, self.fonts)
        if self.state not in (SPLASH, NAME_ENTRY):
            ui.draw_hud(s, self.fonts, self.score, self.lives, self.weapon)
            if self.mode.alien_hunt and self.state != GAME_OVER:
                ui.draw_alien_quota(s, self.fonts, self.need, self.time)
        if self.state == SPLASH:
            mouse = self.to_logical(pygame.mouse.get_pos())
            ui.draw_splash(s, self.fonts, MODES, self.scores, self.start_buttons, self.selected, mouse)
        elif self.state == COUNTDOWN:
            ui.draw_countdown(s, self.fonts, self.timer, self.round, mode_title)
        elif self.state == ROUND_CLEAR:
            ui.draw_round_clear(s, self.fonts, self.round, self.round_bonus,
                                "TIME BONUS" if self.mode.rescue else "")
        elif self.state == GAME_OVER:
            ui.draw_game_over(s, self.fonts, self.score)
        elif self.state == NAME_ENTRY:
            ui.draw_name_entry(s, self.fonts, self.score, self.name, self.time, self.mode.title)
        if self.debug:
            ui.draw_debug(s, self.fonts, self.clock.get_fps(), self.ship.length, len(self.world.rocks))

    def present(self):
        self.window = pygame.display.get_surface()
        ww, wh = self.window.get_size()
        scale = min(ww / W, wh / H)
        sw, sh = max(1, int(W * scale)), max(1, int(H * scale))
        ox, oy = (ww - sw) // 2, (wh - sh) // 2
        self.view = (scale, ox, oy)
        if (sw, sh) == (W, H):
            self.window.blit(self.screen, (ox, oy))
        else:
            self.window.fill((0, 0, 0))
            self.window.blit(pygame.transform.smoothscale(self.screen, (sw, sh)), (ox, oy))
        pygame.display.flip()

    def run(self):
        while self.running:
            dt = min(self.clock.tick(config.FPS) / 1000.0, 0.05)
            for e in pygame.event.get():
                self.handle_event(e)
            self.update(dt, pygame.key.get_pressed())
            self.draw()
            self.present()
        self.sounds.stop_loops()
