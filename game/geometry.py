"""Helpers for the wrapping play field."""
from pygame.math import Vector2

import config

W, H = config.WIDTH, config.HEIGHT


def wrap_position(p):
    """Wrap a Vector2 in place so it stays inside the play area."""
    p.x %= W
    p.y %= H


def wrapped_delta(a, b):
    """Shortest vector from point a to point b on the wrapping field."""
    dx = b.x - a.x
    dy = b.y - a.y
    dx -= W * round(dx / W)
    dy -= H * round(dy / H)
    return Vector2(dx, dy)


def draw_offsets(pos, radius):
    """Offsets at which to draw an object so it shows on both sides of an edge."""
    xs = [0]
    ys = [0]
    if pos.x - radius < 0:
        xs.append(W)
    if pos.x + radius > W:
        xs.append(-W)
    if pos.y - radius < 0:
        ys.append(H)
    if pos.y + radius > H:
        ys.append(-H)
    return [(ox, oy) for ox in xs for oy in ys]


def segment_point_distance(a, b, p):
    """Distance from point p to the line segment a-b."""
    ab = b - a
    length_sq = ab.length_squared()
    if length_sq == 0:
        return (p - a).length()
    t = max(0.0, min(1.0, (p - a).dot(ab) / length_sq))
    return (a + ab * t - p).length()


def segment_hits_circle(a, b, center, radius):
    """Wrap-aware: does segment a-b touch a circle at center (or any of its wrapped images)?"""
    for ox, oy in draw_offsets(center, radius):
        if segment_point_distance(a, b, Vector2(center.x + ox, center.y + oy)) < radius:
            return True
    return False


def ray_to_edge(start, direction):
    """End point where a ray from start leaves the play area."""
    ts = []
    if direction.x > 1e-9:
        ts.append((W - start.x) / direction.x)
    elif direction.x < -1e-9:
        ts.append(-start.x / direction.x)
    if direction.y > 1e-9:
        ts.append((H - start.y) / direction.y)
    elif direction.y < -1e-9:
        ts.append(-start.y / direction.y)
    t = max(0.0, min(ts)) if ts else 0.0
    return start + direction * t


def ray_circle_entry(start, direction, length, center, radius):
    """Distance along a ray (unit direction) where it first enters a circle, checking
    the circle's wrapped images. Returns None if the ray misses within `length`."""
    best = None
    for ox, oy in draw_offsets(center, radius):
        c = Vector2(center.x + ox, center.y + oy)
        t = (c - start).dot(direction)
        perp_sq = (c - start).length_squared() - t * t
        if perp_sq >= radius * radius:
            continue
        entry = max(0.0, t - (radius * radius - perp_sq) ** 0.5)
        if t + radius < 0 or entry > length:
            continue
        if best is None or entry < best:
            best = entry
    return best


def angle_difference(a, b):
    """Smallest difference between two angles in degrees."""
    return abs((a - b + 180) % 360 - 180)


def threatens(rel_pos, rel_vel, distance, horizon):
    """True if something at rel_pos moving at rel_vel comes within `distance`
    of the origin during the next `horizon` seconds."""
    vv = rel_vel.length_squared()
    t = 0.0
    if vv > 1e-9:
        t = max(0.0, min(horizon, -rel_pos.dot(rel_vel) / vv))
    return (rel_pos + rel_vel * t).length() < distance
