#!/usr/bin/env python3
# rotating_hex_balls.py
#
#  Five coloured balls bounce around inside several nested,
#  independently-rotating hexagons.  Each inner hexagon is missing
#  exactly one wall so the balls can leak outwards.  Gravity,
#  air-friction and wall angular momentum are all modelled.
#  All key parameters live in the CONFIG dictionary at the top.

import math
import random
import sys
from dataclasses import dataclass

import pygame

# ────────────────────────────────────────────────────────────
#                       CONFIGURATION
# ────────────────────────────────────────────────────────────
CONFIG = {
    # World ░░ physics
    'gravity'      : 350.0,     # px / s²  (positive = down)
    'air_friction' : 0.03,      # proportion of velocity lost per second
    'bounce_loss'  : 0.10,      # 0 = perfectly elastic, 1 = stops
    # Hexagon radii (innermost → outermost) in pixels
    'hex_radii'    : [ 90, 150, 210, 270 ],
    # Degrees / second for each hexagon
    'hex_speeds'   : [ 120, -80, 50, -25 ],
    # Visuals
    'background'   : (10, 10, 25),
    'wall_colour'  : (230, 230, 255),
    'ball_radius'  : 10,
    'ball_colours' : [
        (249,  65, 68),
        (243, 114, 44),
        (249, 199, 79),
        (  0, 183, 168),
        (144, 224, 239)
    ],
    'screen_size'  : (900, 900),
    'fps'          : 60,
}

# ────────────────────────────────────────────────────────────
#                          2-D VECTOR
# ────────────────────────────────────────────────────────────
@dataclass
class V2:
    x: float
    y: float

    # Basic arithmetic
    def __add__(self, o):   return V2(self.x + o.x, self.y + o.y)
    def __sub__(self, o):   return V2(self.x - o.x, self.y - o.y)
    def __mul__(self, k):   return V2(self.x * k, self.y * k)
    __rmul__ = __mul__
    def __truediv__(self, k): return V2(self.x / k, self.y / k)

    # Magnitude & normalisation
    def dot(self, o): return self.x * o.x + self.y * o.y
    def mag2(self):   return self.x * self.x + self.y * self.y
    def mag(self):    return math.hypot(self.x, self.y)
    def norm(self):
        m = self.mag()
        return self if m == 0 else self / m

    # 90° left-hand perpendicular (for outward normals)
    def perp(self):   return V2(-self.y, self.x)

    # Reflect the vector about normal n (n must be unit)
    def reflect(self, n):
        return self - n * (2 * self.dot(n))

# ────────────────────────────────────────────────────────────
#                          HEXAGON
# ────────────────────────────────────────────────────────────
class Hexagon:
    def __init__(self, centre, radius, deg_per_sec, has_missing_wall):
        self.c       = centre
        self.r       = radius
        self.w       = math.radians(deg_per_sec)      # rad / sec
        self.angle   = 0.0                            # current angle
        # Randomly choose which of the 6 walls is missing (if allowed):
        self.missing = random.randrange(6) if has_missing_wall else None

    # Update rotation
    def update(self, dt):
        self.angle = (self.angle + self.w*dt) % (math.tau)

    # Return list of present wall segments [(p1,p2), ...]
    def walls(self):
        pts = []
        for i in range(6):
            a = self.angle + i * math.tau / 6
            pts.append(
                V2(self.c.x + self.r * math.cos(a),
                   self.c.y + self.r * math.sin(a))
            )
        segs = []
        for i in range(6):
            if i == self.missing:
                continue                        # skip missing wall
            p1, p2 = pts[i], pts[(i+1) % 6]
            segs.append((p1, p2))
        return segs

    # Velocity of a point on the wall due to rotation
    def point_velocity(self, p):
        # ω × r  (2-D version: (-ω*y, ω*x))
        r = p - self.c
        return V2(-self.w * r.y, self.w * r.x)

    # Drawing helper
    def draw(self, surf, colour):
        for p1, p2 in self.walls():
            pygame.draw.line(surf, colour, (p1.x, p1.y), (p2.x, p2.y), 2)

# ────────────────────────────────────────────────────────────
#                             BALL
# ────────────────────────────────────────────────────────────
class Ball:
    def __init__(self, pos, vel, colour, radius):
        self.pos    = pos
        self.vel    = vel
        self.colour = colour
        self.r      = radius

    def update(self, dt, g, air_f):
        # Verlet-ish Euler integration
        self.vel.y += g * dt
        # Air friction (linear)
        self.vel *= max(0.0, 1.0 - air_f * dt)
        self.pos += self.vel * dt

    def draw(self, surf):
        pygame.draw.circle(surf, self.colour, (int(self.pos.x), int(self.pos.y)), self.r)

# ────────────────────────────────────────────────────────────
#                      COLLISION UTILITIES
# ────────────────────────────────────────────────────────────
def closest_point_on_segment(p, a, b):
    """Return point q on segment ab closest to p and the parameter t (0-1)."""
    ab       = b - a
    ab_len2  = ab.mag2()
    if ab_len2 == 0:
        return a, 0.0
    t = max(0.0, min(1.0, (p - a).dot(ab) / ab_len2))
    return a + ab * t, t

def handle_ball_wall_collision(ball, hexagon, seg, bounce_loss):
    a, b     = seg
    q, _     = closest_point_on_segment(ball.pos, a, b)
    n_vec    = (ball.pos - q)
    dist2    = n_vec.mag2()
    r2       = ball.r * ball.r
    if dist2 >= r2 or dist2 == 0:
        return                             # no contact
    n        = n_vec.norm()                # collision normal
    # Relative velocity (accounting for wall motion)
    wall_v   = hexagon.point_velocity(q)
    rel_v    = ball.vel - wall_v
    if rel_v.dot(n) >= 0:
        return                             # separating
    # Push ball out of wall
    penetration = ball.r - math.sqrt(dist2)
    ball.pos   += n * penetration
    # Reflect with energy loss
    new_rel_v  = rel_v.reflect(n) * (1.0 - bounce_loss)
    ball.vel   = new_rel_v + wall_v

# ────────────────────────────────────────────────────────────
#                       MAIN SIMULATION
# ────────────────────────────────────────────────────────────
def main():
    pygame.init()
    screen = pygame.display.set_mode(CONFIG['screen_size'])
    pygame.display.set_caption("Nested Rotating Hexagons – Bouncing Balls")
    clock  = pygame.time.Clock()
    centre = V2(CONFIG['screen_size'][0] / 2,
                CONFIG['screen_size'][1] / 2)

    # ── Build hexagons ──────────────────────────────────────
    radii  = CONFIG['hex_radii']
    speeds = CONFIG['hex_speeds']
    assert len(radii) == len(speeds), "hex_radii and hex_speeds length mismatch"
    hexes  = []
    for i, (r, s) in enumerate(zip(radii, speeds)):
        # Only inner hexagons get a missing wall
        hexes.append(
            Hexagon(centre, r, s, has_missing_wall=(i < len(radii)-1))
        )

    # ── Build balls inside the innermost polygon ───────────
    balls  = []
    radius = CONFIG['ball_radius']
    inner_r= radii[0]
    for i in range(5):
        # Random polar coordinate inside inner hex’s circum-circle
        ang = random.random() * math.tau
        rad = random.random() * (inner_r - 2*radius)
        pos = V2(centre.x + rad*math.cos(ang),
                 centre.y + rad*math.sin(ang))
        vel = V2(random.uniform(-80, 80), random.uniform(-60, 60))
        balls.append(Ball(pos, vel, CONFIG['ball_colours'][i], radius))

    # ── Main loop ───────────────────────────────────────────
    running = True
    while running:
        dt = clock.tick(CONFIG['fps']) / 1000.0  # seconds since last frame

        # Handle events
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                running = False

        # Update hexagons
        for hx in hexes:
            hx.update(dt)

        # Update balls
        for ball in balls:
            ball.update(dt, CONFIG['gravity'], CONFIG['air_friction'])
            # Collide against every wall of every hexagon
            for hx in hexes:
                for seg in hx.walls():
                    handle_ball_wall_collision(
                        ball, hx, seg, CONFIG['bounce_loss'])

        # Draw
        screen.fill(CONFIG['background'])
        for hx in hexes[::-1]:              # draw outer first
            hx.draw(screen, CONFIG['wall_colour'])
        for ball in balls:
            ball.draw(screen)
        pygame.display.flip()

    pygame.quit()
    sys.exit()

# ────────────────────────────────────────────────────────────
if __name__ == '__main__':
    main()
