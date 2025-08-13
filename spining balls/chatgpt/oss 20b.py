#!/usr/bin/env python3
"""
Rotating Hexagon Ball Simulation

This program draws five coloured balls that bounce inside a set of nested, rotating hexagons.
Each inner hexagon has exactly one randomly selected missing wall – this lets the balls
pass between layers.  The outermost hexagon is fully closed.

Physics:
    * Gravity pulls the balls downward.
    * A small friction factor damps the velocity each frame.
    * When a ball collides with a rotating wall, the normal component of its
      velocity is reflected and a fraction of the wall’s tangential velocity is added,
      giving an angular‑momentum effect.

Adjustable parameters are defined at the top of the file – change them to experiment
with different dynamics.
"""

import pygame
import math
import random

# ------------------------------------------------------------------
# Adjustable parameters
# ------------------------------------------------------------------

WIDTH, HEIGHT = 800, 600                    # Window size
CENTER = (WIDTH // 2, HEIGHT // 2)          # Center point for all hexagons

OUTER_RADIUS = 250                          # Radius of the outermost hexagon (pixels)

HEXAGON_COUNT = 4                           # Total number of hexagons (outer + inner)
INNER_RATIOS = [1.0, 0.75, 0.55, 0.35]      # Relative radii: index 0 is outermost
ROTATION_SPEEDS_DEG = [20, -40, 60, -80]    # Rotation speed of each hexagon (deg/s)

GRAVITY = 200                               # Pixels per second² (downward)
FRICTION = 0.02                             # Damping factor per second

BALL_COUNT = 5
BALL_RADIUS = 8
BALL_COLORS = [
    (255,   0,   0),   # Red
    (0,   255,   0),   # Green
    (0,     0, 255),   # Blue
    (255, 255,   0),   # Yellow
    (255,   0, 255)    # Magenta
]

WALL_ANGULAR_EFFECT_FACTOR = 0.05           # Fraction of wall tangential velocity added to ball

# ------------------------------------------------------------------
# Helper classes and functions
# ------------------------------------------------------------------

class Vector2D:
    """Simple immutable 2‑D vector for physics calculations."""
    __slots__ = ('x', 'y')

    def __init__(self, x=0.0, y=0.0):
        self.x = float(x)
        self.y = float(y)

    # Arithmetic
    def __add__(self, other):
        return Vector2D(self.x + other.x, self.y + other.y)

    def __sub__(self, other):
        return Vector2D(self.x - other.x, self.y - other.y)

    def __mul__(self, scalar):
        return Vector2D(self.x * scalar, self.y * scalar)

    __rmul__ = __mul__

    # Utility
    def dot(self, other):
        return self.x * other.x + self.y * other.y

    def length(self):
        return math.hypot(self.x, self.y)

    def normalize(self):
        l = self.length()
        if l == 0:
            return Vector2D(0.0, 0.0)
        return Vector2D(self.x / l, self.y / l)

    def __repr__(self):
        return f"Vector2D({self.x:.3f}, {self.y:.3f})"


def closest_point_on_segment(p1, p2, pt):
    """
    Return the point on line segment [p1,p2] that is nearest to pt.
    All arguments are Vector2D objects.
    """
    v = p2 - p1
    w = pt - p1
    c1 = w.dot(v)
    if c1 <= 0:
        return p1
    c2 = v.dot(v)
    if c2 <= c1:
        return p2
    b = c1 / c2
    return p1 + v * b


def point_in_convex_polygon(pt, verts):
    """
    Test whether a point (x,y) lies inside or on the boundary of a convex polygon.
    `verts` is a list of (x,y) tuples in order (CW or CCW).  The test works for either orientation.
    """
    x, y = pt
    n = len(verts)
    sign = None
    for i in range(n):
        x1, y1 = verts[i]
        x2, y2 = verts[(i + 1) % n]
        cross = (x2 - x1) * (y - y1) - (y2 - y1) * (x - x1)
        if abs(cross) < 1e-9:
            continue
        current_sign = 1 if cross > 0 else -1
        if sign is None:
            sign = current_sign
        elif current_sign != sign:
            return False
    return True


# ------------------------------------------------------------------
# Geometry classes
# ------------------------------------------------------------------

class Hexagon:
    """A regular hexagon that can rotate and optionally miss one wall."""
    def __init__(self, center, radius, angular_velocity_rad_per_s,
                 missing_wall_index=None):
        """
        :param center: (x,y) tuple – centre of the hexagon.
        :param radius: distance from centre to each vertex.
        :param angular_velocity_rad_per_s: rotation speed in radians per second.
        :param missing_wall_index: integer 0‑5 indicating which side is missing; None means all sides present.
        """
        self.center = center
        self.radius = radius
        self.angle = 0.0                      # Current orientation (radians)
        self.angular_velocity = angular_velocity_rad_per_s
        self.missing_wall_index = missing_wall_index

    def update(self, dt):
        """Advance rotation by dt seconds."""
        self.angle += self.angular_velocity * dt

    def get_vertices(self):
        """Return a list of 6 (x,y) tuples in counter‑clockwise order."""
        cx, cy = self.center
        verts = []
        for i in range(6):
            ang = self.angle + i * math.pi / 3.0
            x = cx + self.radius * math.cos(ang)
            y = cy + self.radius * math.sin(ang)
            verts.append((x, y))
        return verts

    def get_walls(self):
        """Return a list of wall segments ((x1,y1),(x2,y2)) that exist."""
        verts = self.get_vertices()
        walls = []
        for i in range(6):
            if self.missing_wall_index is not None and i == self.missing_wall_index:
                continue  # skip the missing side
            p1 = verts[i]
            p2 = verts[(i + 1) % 6]
            walls.append((p1, p2))
        return walls

    def draw(self, surface, color=(255, 255, 255), width=3):
        """Draw the hexagon on a Pygame surface."""
        for p1, p2 in self.get_walls():
            pygame.draw.line(surface, color,
                             (int(p1[0]), int(p1[1])),
                             (int(p2[0]), int(p2[1])), width)


class Ball:
    """A moving ball with position, velocity, radius and colour."""
    def __init__(self, pos, vel, radius=BALL_RADIUS, color=(255, 255, 255)):
        self.pos = pos          # Vector2D
        self.vel = vel          # Vector2D
        self.radius = radius
        self.color = color

    def draw(self, surface):
        pygame.draw.circle(surface, self.color,
                           (int(self.pos.x), int(self.pos.y)),
                           self.radius)


# ------------------------------------------------------------------
# Utility for placing balls inside the innermost hexagon
# ------------------------------------------------------------------

def random_point_in_hex(hexagon):
    """Return a Vector2D randomly located inside `hexagon`."""
    while True:
        ang = random.uniform(0, 2 * math.pi)
        r = random.uniform(0, hexagon.radius * 0.9)   # stay safely inside
        x = hexagon.center[0] + r * math.cos(ang)
        y = hexagon.center[1] + r * math.sin(ang)
        if point_in_convex_polygon((x, y), hexagon.get_vertices()):
            return Vector2D(x, y)


# ------------------------------------------------------------------
# Main simulation loop
# ------------------------------------------------------------------

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Rotating Hexagon Ball Simulation")
    clock = pygame.time.Clock()

    # Create the hexagons (outermost first)
    hexagons = []
    for i in range(HEXAGON_COUNT):
        radius = OUTER_RADIUS * INNER_RATIOS[i]
        ang_vel_rad = math.radians(ROTATION_SPEEDS_DEG[i])
        missing_wall = None if i == 0 else random.randint(0, 5)
        hexagons.append(Hexagon(CENTER, radius, ang_vel_rad, missing_wall))

    # Create the balls inside the innermost hexagon
    balls = []
    for i in range(BALL_COUNT):
        pos = random_point_in_hex(hexagons[-1])
        vel = Vector2D(random.uniform(-50, 50), random.uniform(-50, 50))
        color = BALL_COLORS[i % len(BALL_COLORS)]
        balls.append(Ball(pos, vel, BALL_RADIUS, color))

    running = True
    while running:
        dt_ms = clock.tick(60)          # Target 60 FPS
        dt = dt_ms / 1000.0             # Seconds per frame

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        # Update hexagon rotations
        for h in hexagons:
            h.update(dt)

        # Physics updates for each ball
        for b in balls:
            # Gravity
            b.vel.y += GRAVITY * dt

            # Friction (damping)
            damping_factor = max(0.0, 1.0 - FRICTION * dt)
            b.vel *= damping_factor

            # Move the ball
            b.pos += b.vel * dt

            # Collision detection & response (iterative to avoid tunnelling)
            for _ in range(5):
                collided_any = False
                for h in hexagons:
                    for p1, p2 in h.get_walls():
                        v_p1 = Vector2D(*p1)
                        v_p2 = Vector2D(*p2)
                        Q = closest_point_on_segment(v_p1, v_p2, b.pos)
                        d_vec = b.pos - Q
                        dist = d_vec.length()
                        if dist < b.radius:
                            # Normal from wall to ball centre
                            n = d_vec.normalize()

                            # Reflect velocity across the wall
                            dot = b.vel.dot(n)
                            b.vel -= 2.0 * dot * n

                            # Add a bit of angular momentum from the rotating wall
                            r_vec = Vector2D(Q.x - h.center[0], Q.y - h.center[1])
                            v_wall = h.angular_velocity * Vector2D(-r_vec.y, r_vec.x)
                            b.vel += WALL_ANGULAR_EFFECT_FACTOR * v_wall

                            # Push ball out of the wall
                            penetration = b.radius - dist + 1e-6
                            b.pos += n * penetration

                            collided_any = True
                if not collided_any:
                    break

        # Rendering
        screen.fill((0, 0, 0))
        for h in hexagons:
            h.draw(screen)
        for b in balls:
            b.draw(screen)

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
