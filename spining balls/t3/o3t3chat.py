# ---------------------------------------------------------------
# bouncing_hexagons.py
#
# Nested, rotating hexagons that share a single missing side
# (except the outermost one) plus five bouncing balls that obey
# gravity, friction and realistic wall collisions.
# ---------------------------------------------------------------

from __future__ import annotations

import math
import random
import sys
from dataclasses import dataclass
from typing import List, Optional, Tuple

import pygame

# ---------------------------------------------------------------
# 1. USER-TWEAKABLE PARAMETERS
# ---------------------------------------------------------------

# Display
SCREEN_W, SCREEN_H = 900, 900
BG_COLOUR = (8, 8, 24)          # dark navy
LINE_COLOUR = (240, 240, 255)   # walls

# Physics
GRAVITY = pygame.Vector2(0, 300)   # px / s²
AIR_FRICTION = 0.05                # per second (0 ⇒ no drag)
WALL_FRICTION = 0.25               # tangential energy loss (0–1)
RESTITUTION = 0.95                 # bounciness (0–1)

# Hexagons
HEX_RADII = [120, 200, 290, 380]   # distance centre → vertex (px)
HEX_OMEGA = [+0.8, -1.3, +0.4, -0.15]   # rad / s (len must ≥ len(HEX_RADII))
LINE_WIDTH = 3

# Balls
BALL_COUNT = 5
BALL_RADIUS = 12
BALL_COLOURS = [
    (237,  41,  57),   # red
    (  7, 164, 245),   # blue
    (255, 196,   0),   # yellow
    ( 34, 197,  94),   # green
    (181,  89, 254),   # purple
]

# Run-time
TARGET_FPS = 60
# ---------------------------------------------------------------
# 2. LOW-LEVEL HELPERS
# ---------------------------------------------------------------


def rotate(v: pygame.Vector2, angle: float) -> pygame.Vector2:
    """Return copy of vector v rotated by angle (radians)."""
    c, s = math.cos(angle), math.sin(angle)
    return pygame.Vector2(c * v.x - s * v.y, s * v.x + c * v.y)


def perp(v: pygame.Vector2) -> pygame.Vector2:
    """2-D perpendicular (cross product with +z)."""
    return pygame.Vector2(-v.y, v.x)


# ---------------------------------------------------------------
# 3. GEOMETRY — HEXAGON WITH OPTIONAL MISSING WALL
# ---------------------------------------------------------------


@dataclass
class Hexagon:
    radius: float
    omega: float                      # rad / s
    missing_side: Optional[int]       # None ⇒ no missing wall

    angle: float = 0.0                # current orientation (rad)

    def update(self, dt: float) -> None:
        self.angle += self.omega * dt

    # ---------------- Geometry ---------------- #

    @property
    def apothem(self) -> float:
        # distance centre → side
        return self.radius * math.cos(math.pi / 6.0)

    def side_normal(self, k: int) -> pygame.Vector2:
        """
        Outward unit normal of side k (0–5) at current angle.
        Side normals are rotated by π/6 (30°) relative to vertex
        directions.
        """
        theta = self.angle + (k + 0.5) * math.pi / 3.0
        return pygame.Vector2(math.cos(theta), math.sin(theta))

    def vertices(self, centre: pygame.Vector2) -> List[Tuple[int, int]]:
        """Return integer screen-coords of the six rotated vertices."""
        verts: List[Tuple[int, int]] = []
        for k in range(6):
            theta = self.angle + k * math.pi / 3.0
            p = centre + pygame.Vector2(
                self.radius * math.cos(theta),
                self.radius * math.sin(theta),
            )
            verts.append((int(p.x), int(p.y)))
        return verts

    # ---------------- Collision ---------------- #

    def collide(
        self, ball: "Ball", centre: pygame.Vector2
    ) -> None:
        """
        Resolve collision of ball with this hexagon.
        Missing side ⇒ no collision for that side.
        """
        # Vector from hexagon centre to ball centre
        rel = ball.pos - centre

        for k in range(6):
            if self.missing_side is not None and k == self.missing_side:
                # Skip the open gate
                continue

            n = self.side_normal(k)            # outward normal
            dist = rel.dot(n) - self.apothem   # +ve ⇒ outside
            overlap = dist + ball.radius       # amount ball pushed out

            if overlap > 0:
                # --- Positional correction (push inside) ---
                ball.pos -= overlap * n
                rel -= overlap * n  # keep rel in-sync

                # --- Wall's linear velocity at contact point ---
                v_wall = self.omega * perp(rel)

                # --- Relative velocity ---
                v_rel = ball.vel - v_wall
                vn = v_rel.dot(n)

                if vn > 0:
                    # Ball moving further out ⇒ reflect inward
                    v_rel -= (1 + RESTITUTION) * vn * n

                    # Tangential friction
                    vt = v_rel - v_rel.dot(n) * n
                    v_rel = v_rel - WALL_FRICTION * vt

                    # Back to world space
                    ball.vel = v_rel + v_wall


# ---------------------------------------------------------------
# 4. BALL
# ---------------------------------------------------------------


@dataclass
class Ball:
    pos: pygame.Vector2
    vel: pygame.Vector2
    colour: Tuple[int, int, int]

    radius: int = BALL_RADIUS

    def update(self, dt: float) -> None:
        self.vel += GRAVITY * dt
        # Simple air drag
        self.vel *= 1.0 / (1.0 + AIR_FRICTION * dt)
        self.pos += self.vel * dt


# ---------------------------------------------------------------
# 5. WORLD / MAIN LOOP
# ---------------------------------------------------------------


class World:
    def __init__(self) -> None:
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        pygame.display.set_caption("Nested Rotating Hexagons")
        self.clock = pygame.time.Clock()

        self.centre = pygame.Vector2(SCREEN_W / 2.0, SCREEN_H / 2.0)

        # Build hexagons
        self.hexagons: List[Hexagon] = []
        for idx, (r, w) in enumerate(zip(HEX_RADII, HEX_OMEGA)):
            if idx == len(HEX_RADII) - 1:
                # Outermost (no opening)
                side = None
            else:
                side = random.randrange(6)
            self.hexagons.append(Hexagon(radius=r, omega=w, missing_side=side))

        # Build balls (start inside inner-most hexagon)
        inner = HEX_RADII[0] * 0.5
        self.balls: List[Ball] = []
        for i in range(BALL_COUNT):
            ang = 2.0 * math.pi * i / BALL_COUNT
            pos = self.centre + pygame.Vector2(
                inner * math.cos(ang), inner * math.sin(ang)
            )
            vel = pygame.Vector2(random.uniform(-50, 50), random.uniform(-50, 50))
            self.balls.append(Ball(pos=pos, vel=vel, colour=BALL_COLOURS[i]))

    # ---------------- Drawing ---------------- #

    def draw_hexagon(self, hx: Hexagon) -> None:
        verts = hx.vertices(self.centre)

        # Draw all six sides, skipping the "hole"
        for k in range(6):
            if hx.missing_side is not None and k == hx.missing_side:
                continue
            p1 = verts[k]
            p2 = verts[(k + 1) % 6]
            pygame.draw.line(
                self.screen, LINE_COLOUR, p1, p2, width=LINE_WIDTH
            )

    def draw(self) -> None:
        self.screen.fill(BG_COLOUR)

        # Hexagons (from outermost → innermost for nice layering)
        for hx in reversed(self.hexagons):
            self.draw_hexagon(hx)

        # Balls
        for ball in self.balls:
            pygame.draw.circle(
                self.screen,
                ball.colour,
                (int(ball.pos.x), int(ball.pos.y)),
                ball.radius,
            )

        pygame.display.flip()

    # ---------------- Simulation step ---------------- #

    def step(self, dt: float) -> None:
        # Update hexagon orientations
        for hx in self.hexagons:
            hx.update(dt)

        # Update balls & resolve collisions (inner → outer)
        for ball in self.balls:
            ball.update(dt)
            for hx in self.hexagons:
                hx.collide(ball, self.centre)

    # ---------------- Main loop ---------------- #

    def run(self) -> None:
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT or (
                    event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
                ):
                    pygame.quit()
                    sys.exit()

            dt = self.clock.tick(TARGET_FPS) / 1000.0   # seconds
            self.step(dt)
            self.draw()


# ---------------------------------------------------------------
# 6. BOOTSTRAP
# ---------------------------------------------------------------

if __name__ == "__main__":
    World().run()