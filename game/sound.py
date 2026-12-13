"""Soft sound effects, synthesized in code so no sound files are needed."""
import array
import math
import random

import pygame

import config


def _env(t, attack, decay):
    a = min(1.0, t / attack) if attack > 0 else 1.0
    return a * math.exp(-t * decay)


class Sounds:
    def __init__(self):
        self.enabled = False
        self.sounds = {}
        self.looping = set()
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(22050, -16, 1, 512)
            self.rate, _fmt, self.channels = pygame.mixer.get_init()
            self._build()
            self.enabled = True
        except Exception as exc:  # no audio device, etc. The game still runs.
            print("Sound disabled:", exc)

    def play(self, name):
        if self.enabled and name in self.sounds:
            self.sounds[name].play()

    def set_loop(self, name, on):
        """Start or stop a looping sound (alien beeps, beam hum)."""
        if not self.enabled or name not in self.sounds:
            return
        if on and name not in self.looping:
            self.sounds[name].play(loops=-1)
            self.looping.add(name)
        elif not on and name in self.looping:
            self.sounds[name].stop()
            self.looping.discard(name)

    def stop_loops(self):
        for name in list(self.looping):
            self.set_loop(name, False)

    # --- synthesis ----------------------------------------------------------
    def _to_sound(self, samples, volume):
        peak = max(1e-6, max(abs(s) for s in samples))
        scale = 32767 * volume * config.SOUND_VOLUME / peak
        data = array.array("h")
        for s in samples:
            v = int(max(-32767, min(32767, s * scale)))
            for _ in range(self.channels):
                data.append(v)
        return pygame.mixer.Sound(buffer=data.tobytes())

    def _ping(self):
        dur, out, phase = 0.09, [], 0.0
        for i in range(int(self.rate * dur)):
            t = i / self.rate
            freq = 1600 - 600 * (t / dur)
            phase += 2 * math.pi * freq / self.rate
            out.append(math.sin(phase) * _env(t, 0.003, 35))
        return out

    def _pop(self, dur, alpha, thump, decay):
        out, y, phase = [], 0.0, 0.0
        for i in range(int(self.rate * dur)):
            t = i / self.rate
            y += alpha * (random.uniform(-1, 1) - y)        # low-passed noise
            freq = thump * (1 - 0.5 * t / dur)
            phase += 2 * math.pi * freq / self.rate
            out.append((y * 2.0 + 0.7 * math.sin(phase)) * _env(t, 0.002, decay))
        return out

    def _explosion(self):
        dur, out, y, phase = 1.0, [], 0.0, 0.0
        for i in range(int(self.rate * dur)):
            t = i / self.rate
            alpha = 0.12 * (1 - 0.7 * t / dur)
            y += alpha * (random.uniform(-1, 1) - y)
            phase += 2 * math.pi * 60 / self.rate
            out.append((y * 2.5 + 0.5 * math.sin(phase) * math.exp(-t * 6)) * _env(t, 0.005, 4.5))
        return out

    def _game_over(self):
        out, phase = [], 0.0
        for freq, dur in ((523, 0.28), (392, 0.28), (330, 0.28), (262, 0.7)):
            for i in range(int(self.rate * dur)):
                t = i / self.rate
                phase += 2 * math.pi * freq / self.rate
                env = min(1.0, t / 0.02) * min(1.0, (dur - t) / 0.08)
                out.append((math.sin(phase) + 0.25 * math.sin(2 * phase)) * env)
        return out

    def _sweep(self, dur, f0, f1, decay):
        out, phase = [], 0.0
        for i in range(int(self.rate * dur)):
            t = i / self.rate
            phase += 2 * math.pi * (f0 + (f1 - f0) * t / dur) / self.rate
            out.append(math.sin(phase) * _env(t, 0.003, decay))
        return out

    def _alien_beeps(self):
        """Beep beep beep, then a pause. Loops while an alien is on screen."""
        out = []
        for _ in range(3):
            for i in range(int(self.rate * 0.07)):
                t = i / self.rate
                env = min(1.0, t / 0.005) * min(1.0, (0.07 - t) / 0.01)
                s = math.sin(2 * math.pi * 880 * t)
                out.append((s + 0.2 * math.sin(2 * math.pi * 2640 * t)) * env)
            out.extend([0.0] * int(self.rate * 0.06))
        out.extend([0.0] * int(self.rate * 0.5))
        return out

    def _chime(self):
        out = []
        for freq in (660, 990):
            for i in range(int(self.rate * 0.09)):
                t = i / self.rate
                out.append(math.sin(2 * math.pi * freq * t) * _env(t, 0.004, 18))
        return out

    def _hum(self, freq, wobble_hz):
        """Half a second of low hum. Use frequencies with whole-number cycles in 0.5 s
        (even numbers of Hz) so it loops without a click."""
        out = []
        for i in range(int(self.rate * 0.5)):
            t = i / self.rate
            wobble = 0.75 + 0.25 * math.sin(2 * math.pi * wobble_hz * t)
            s = math.sin(2 * math.pi * freq * t) + 0.5 * math.sin(2 * math.pi * 2 * freq * t)
            out.append(s * wobble)
        return out

    def _build(self):
        self.sounds["alien_beeps"] = self._to_sound(self._alien_beeps(), 0.18)
        self.sounds["alien_shot"] = self._to_sound(self._sweep(0.14, 900, 400, 22), 0.22)
        self.sounds["pickup"] = self._to_sound(self._chime(), 0.3)
        self.sounds["beam"] = self._to_sound(self._hum(110, 8), 0.15)
        self.sounds["shield"] = self._to_sound(self._hum(164, 6), 0.13)
        self.sounds["ping"] = self._to_sound(self._ping(), 0.25)
        self.sounds["pop_S"] = self._to_sound(self._pop(0.12, 0.35, 220, 30), 0.35)
        self.sounds["pop_L"] = self._to_sound(self._pop(0.18, 0.20, 140, 20), 0.4)
        self.sounds["pop_XL"] = self._to_sound(self._pop(0.26, 0.12, 90, 14), 0.45)
        self.sounds["explosion"] = self._to_sound(self._explosion(), 0.5)
        self.sounds["gameover"] = self._to_sound(self._game_over(), 0.4)
