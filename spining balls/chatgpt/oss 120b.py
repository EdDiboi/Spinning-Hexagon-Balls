#!/usr/bin/env python3
"""
Hexagon‑Ball Bounce Simulation

Five coloured balls bounce inside five nested regular hexagons.
Every hexagon rotates at its own angular speed; all but the outermost
hexagon have exactly one randomly missing side, forming a passage that
lets the balls move between layers.

Features
--------
* Gravity (downwards) and linear air‑friction.
* Elastic collisions with a configurable coefficient of restitution.
* Tangential friction on each wall collision.
* Rotating walls impart linear velocity to the ball at the contact point,
  giving an approximate angular‑momentum exchange.
* Adjustable parameters (gravity, friction, rotation speeds, hexagon sizes)
  are defined near the top of the file for easy experimentation.

Dependencies
------------
    pip install pygame

Run
---
    python hexagon_balls.py
"""

import pygame
import random
import math

# ----------------------------------------------------------------------
# -------------------------- USER PARAMETERS ---------------------------
# ----------------------------------------------------------------------
SCREEN_SIZE = (800, 800)               # Window width × height [px]
BACKGROUND_COLOR = (15, 15, 30)        # Dark background for contrast
FPS = 60                               # Target frames per second
SUBSTEPS = 5                           # Physics sub‑steps per frame

# ----- physics ---------------------------------------------------------
GRAVITY = 400.0                        # Pixels / s² (downwards)
AIR_FRICTION = 0.02                    # Global linear damping (per second)
RESTITUTION = 0.9                      # Bounce coefficient (1 → perfectly elastic)
WALL_FRICTION = 0.2                    # Tangential friction on wall collisions

# ----- balls -----------------------------------------------------------
NUM_BALLS = 5
BALL_RADIUS = 12
BALL_COLORS = [(255, 80, 80), (80, 255, 80), (80, 80, 255),
               (255, 165, 0), (200, 80, 200)]

# ----- hexagons --------------------------------------------------------
HEXAGON_COUNT = 5
HEXAGON_SIZES = [80, 130, 180, 230, 280]            # Radii from centre to vertices
ROTATION_SPEEDS = [0.3, -0.45, 0.6, -0.55, 0.2]      # rad / s (positive → CCW)
HEXAGON_COLORS = [(255, 200, 200), (200, 255, 200),
                  (200, 200, 255), (255, 255, 150),
                  (255, 180, 255)]

# ----------------------------------------------------------------------
# -------------------------- HELPER CLASSES ---------------------------
# ----------------------------------------------------------------------


class Hexagon:
    """Regular hexagon rotating about its centre; one side may be missing."""

    def __init__(self,
                 center: pygame.math.Vector2,
                 radius: float,
                 angular_speed: float = 0.0,
                 missing_side: int | None = None,
                 color=(255, 255, 255)):
        self.center = pygame.math.Vector2(center)
        self.radius = radius
        self.angular_speed = angular_speed          # rad / s (positive = CCW)
        self.missing_side = missing_side            # side index to omit (0‑5) or None
        self.color = color
        self.angle = random.uniform(0, math.tau)    # current rotation angle

    def update(self, dt: float):
        """Advance the hexagon's rotation."""
        self.angle += self.angular_speed * dt
        # Keep the angle bounded for numerical stability.
        if self.angle > math.tau:
            self.angle -= math.tau
        elif self.angle < 0.0:
            self.angle += math.tau

    def vertices(self) -> list[pygame.math.Vector2]:
        """Return the six vertex positions (CCW order)."""
        verts = []
        for i in range(6):
            theta = self.angle + i * math.tau / 6.0
            x = self.center.x + self.radius * math.cos(theta)
            y = self.center.y + self.radius * math.sin(theta)
            verts.append(pygame.math.Vector2(x, y))
        return verts

    def walls(self):
        """Yield line‑segment endpoints (A, B) for each present wall."""
        verts = self.vertices()
        for i in range(6):
            if self.missing_side is not None and i == self.missing_side:
                continue                     # Skip the opening
            A = verts[i]
            B = verts[(i + 1) % 6]
            yield (A, B)


class Ball:
    """Simple circle with position, velocity and radius."""

    def __init__(self,
                 pos: pygame.math.Vector2,
                 vel: pygame.math.Vector2,
                 radius: float,
                 color=(255, 0, 0)):
        self.pos = pygame.math.Vector2(pos)
        self.vel = pygame.math.Vector2(vel)
        self.radius = radius
        self.color = color

    def draw(self, surface):
        """Render the ball as a filled circle."""
        pygame.draw.circle(surface,
                           self.color,
                           (int(self.pos.x), int(self.pos.y)),
                           int(self.radius))


# ----------------------------------------------------------------------
# ----------------------- COLLISION HANDLING ---------------------------
# ----------------------------------------------------------------------


def handle_collision(ball: Ball,
                     A: pygame.math.Vector2,
                     B: pygame.math.Vector2,
                     centre: pygame.math.Vector2,
                     angular_speed: float) -> bool:
    """
    Resolve a collision between `ball` and the line segment AB.
    The wall rotates around `centre` with angular speed `angular_speed`
    (rad / s, positive = CCW).

    Returns True if a collision was processed; otherwise False.
    """

    edge = B - A
    edge_len2 = edge.length_squared()
    if edge_len2 == 0:
        return False

    # Outward normal of the wall (vertices are stored CCW)
    n_out = pygame.math.Vector2(edge.y, -edge.x)   # rotate clockwise by 90°
    n_out_norm = n_out.normalize()

    # Signed distance from ball centre to infinite line AB
    s = (ball.pos - A).dot(n_out_norm)

    # Parameter of orthogonal projection onto the edge (0 ≤ t ≤ 1 → inside segment)
    t = ((ball.pos - A).dot(edge)) / edge_len2

    # Reject if outside the segment or not penetrating.
    if t < 0.0 or t > 1.0:
        return False                     # ignore corner hits for simplicity
    if abs(s) > ball.radius + 1e-6:
        return False                     # no overlap with this wall

    # Determine which side of the wall the ball occupies.
    sign_s = 1.0 if s >= 0.0 else -1.0
    n_coll = sign_s * n_out_norm           # normal pointing from wall → ball

    # Contact point on the wall segment (used for wall velocity)
    contact_point = A + edge * t

    # Linear velocity of that point due to rotation: v = ω × r
    r_vec = contact_point - centre
    v_wall = pygame.math.Vector2(-angular_speed * r_vec.y,
                                 angular_speed * r_vec.x)

    # Relative velocity (ball vs. moving wall)
    v_rel = ball.vel - v_wall

    # Normal component of the relative velocity.
    v_n = v_rel.dot(n_coll)
    if v_n >= 0.0:
        return False                     # ball is moving away → no impulse needed

    # ---------- Impulse (normal) ----------
    v_n_new = -RESTITUTION * v_n
    delta_vn = v_n_new - v_n
    v_rel += delta_vn * n_coll

    # ---------- Tangential friction ----------
    t_dir = pygame.math.Vector2(-n_coll.y, n_coll.x)   # rotate normal 90° CCW
    v_t = v_rel.dot(t_dir)
    v_t_new = (1.0 - WALL_FRICTION) * v_t
    delta_vt = v_t_new - v_t
    v_rel += delta_vt * t_dir

    # Convert back to world velocity.
    ball.vel = v_rel + v_wall

    # ---------- Positional correction ----------
    # Move the centre out of penetration along the outward normal.
    desired_s = sign_s * ball.radius          # target signed distance (±radius)
    correction = desired_s - s
    ball.pos += correction * n_out_norm

    return True


# ----------------------------------------------------------------------
# ---------------------------- MAIN LOOP -------------------------------
# ----------------------------------------------------------------------


def main():
    pygame.init()
    screen = pygame.display.set_mode(SCREEN_SIZE)
    pygame.display.set_caption("Nested Rotating Hexagons – Bouncing Balls")
    clock = pygame.time.Clock()

    centre = pygame.math.Vector2(SCREEN_SIZE[0] / 2, SCREEN_SIZE[1] / 2)

    # ---- create hexagons (nested) ------------------------------------
    # Randomly choose one missing side for every inner hexagon.
    missing_sides = [random.randint(0, 5) for _ in range(HEXAGON_COUNT - 1)]
    missing_sides.append(None)                     # outermost has no opening

    hexagons: list[Hexagon] = []
    for i in range(HEXAGON_COUNT):
        h = Hexagon(center=centre,
                    radius=HEXAGON_SIZES[i],
                    angular_speed=ROTATION_SPEEDS[i],
                    missing_side=missing_sides[i],
                    color=HEXAGON_COLORS[i])
        hexagons.append(h)

    # ---- create balls inside the innermost hexagon --------------------
    inner_radius = HEXAGON_SIZES[0] - BALL_RADIUS - 5.0
    balls: list[Ball] = []
    for i in range(NUM_BALLS):
        r = random.uniform(0, inner_radius)
        theta = random.uniform(0, math.tau)
        pos = centre + pygame.math.Vector2(r * math.cos(theta),
                                            r * math.sin(theta))
        ball = Ball(pos=pos,
                    vel=pygame.math.Vector2(0, 0),
                    radius=BALL_RADIUS,
                    color=BALL_COLORS[i % len(BALL_COLORS)])
        balls.append(ball)

    # ---- main simulation loop ----------------------------------------
    running = True
    while running:
        dt_ms = clock.tick(FPS)
        dt = dt_ms / 1000.0                     # seconds elapsed this frame

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        # ----- physics sub‑steps (more accurate collisions) ----------
        for _ in range(SUBSTEPS):
            dt_step = dt / SUBSTEPS

            # Rotate hexagons.
            for hexagon in hexagons:
                hexagon.update(dt_step)

            # Apply gravity and air friction to each ball.
            for ball in balls:
                ball.vel.y += GRAVITY * dt_step               # gravity
                ball.vel *= max(0.0, 1.0 - AIR_FRICTION * dt_step)   # damping

            # Collision detection & response.
            for ball in balls:
                for hexagon in hexagons:
                    for A, B in hexagon.walls():
                        handle_collision(ball,
                                         A, B,
                                         centre,
                                         hexagon.angular_speed)

            # Integrate positions.
            for ball in balls:
                ball.pos += ball.vel * dt_step

        # ----- drawing -------------------------------------------------
        screen.fill(BACKGROUND_COLOR)

        wall_width = 4
        for hexagon in hexagons:
            for A, B in hexagon.walls():
                pygame.draw.line(screen,
                                 hexagon.color,
                                 (int(A.x), int(A.y)),
                                 (int(B.x), int(B.y)),
                                 wall_width)

        for ball in balls:
            ball.draw(screen)

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
