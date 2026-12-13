# Space Asteroids

A 2D vector space-rock shooter written in Python with Pygame. See [ASTEROIDS_GAME_DESIGN.md](ASTEROIDS_GAME_DESIGN.md) for the full design.

## Run

```
pip install -r requirements.txt
python main.py
```

## Controls

| Action | Keys |
|---|---|
| Thrust | W or Up Arrow |
| Turn | A / D or Left / Right Arrow |
| Fire | Space (hold for the laser beam or shield) |
| Choose game (splash screen) | Left / Right: Classic or Alien Mode |
| Start (splash screen) | Enter or click a START button |
| Back to splash / quit | Esc |
| Debug overlay | F1 (then `[` and `]` resize the ship) |
| Debug: test upgrades | With F1 on: 1 split, 2 multi, 3 beam, 7 shield, 4 extra life, 5 green alien, 6 red alien, 8 purple alien |

## Tuning

All speeds, sizes, timings and scores are in [config.py](config.py). High scores are saved next to the game: `highscores.json` (Classic) and `highscores_alien.json` (Alien Mode).
