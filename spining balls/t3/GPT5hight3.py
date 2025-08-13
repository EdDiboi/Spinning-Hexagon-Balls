# Bouncing balls in nested, rotating hexagons (no numpy)
# Requirements:
#   - pip install pygame
#
# Adjustable parameters are grouped in the "Config" section below.
# Notes:
#   - Hexagons are concentric, each with its own rotation speed.
#   - Every hexagon except the outermost has exactly one missing wall.
#   - Balls collide with moving walls (rotating hexes) using impulses that
#     account for gravity, restitution, surface friction, and ball spin.
#   - Friction transfers angular momentum (spin) at contact.
#   - No numpy used.

import math
import random
import sys
from dataclasses import dataclass
from typing import List, Optional, Tuple

import pygame


# ------------------------------ Config ------------------------------------- #

WIDTH = 1200
HEIGHT = 900
CENTER = pygame.math.Vector2(WIDTH // 2, HEIGHT // 2)
BG_COLOR = (8, 10, 15)
EDGE_COLOR = (200, 220, 240)
EDGE_THICKNESS = 2

# How many concentric hexagons (>= 2 recommended)
HEX_COUNT = 5

# Circumradius (distance from center to vertex) for the innermost hexagon
INNER_RADIUS = 120.0

# Distance between successive hexagon circumradii
HEX_SPACING = 70.0

# Rotation speeds for each hexagon (radians per second).
# Provide a list of length HEX_COUNT. If shorter, the last value is reused.
ROTATION_SPEEDS = [0.8, -1.2, 0.5, -0.7, 0.35]

# Physics parameters
GRAVITY_Y = 900.0  # pixels/s^2 downward
AIR_DRAG = 0.08  # linear damping per second
SPIN_DAMP = 0.05  # angular damping per second

# Collision parameters
RESTITUTION = 0.55  # bounciness [0, 1]
FRICTION_COEFF = 0.9  # Coulomb friction coefficient μ

# Balls
BALL_COUNT = 5
BALL_RADIUS = 14.0
BALL_MASS = 1.0

BALL_COLORS = [
    (255, 99, 71),  # tomato
    (50, 205, 50),  # lime green
    (30, 144, 255),  # dodger blue
    (238, 130, 238),  # violet
    (255, 215, 0),  # gold
]

# Time stepping
TARGET_FPS = 120
PHYSICS_HZ = 240
DT = 1.0 / PHYSICS_HZ
COLLISION_ITERS = 6

# Random seed for reproducibility (set to None for varying runs)
RANDOM_SEED = None

# --------------------------------------------------------------------------- #


Vec2 = pygame.math.Vector2


def clamp(x: float, a: float, b: float) -> float:
    return a if x < a else b if x > b else x


def perp_ccw(v: Vec2) -> Vec2:
    # CCW perpendicular
    return Vec2(-v.y, v.x)


def closest_point_on_segment(
    p: Vec2, a: Vec2, b: Vec2
) -> Tuple[Vec2, float]:
    ab = b - a
    ab_len2 = ab.x * ab.x + ab.y * ab.y
    if ab_len2 <= 1e-12:
        return a, 0.0
    t = (p - a).dot(ab) / ab_len2
    t_clamped = clamp(t, 0.0, 1.0)
    q = a + ab * t_clamped
    return q, t_clamped


@dataclass
class Hexagon:
    center: Vec2
    radius: float  # circumradius
    angle: float  # current rotation angle (radians)
    omega: float  # angular velocity (radians/s)
    missing_index: Optional[int]  # which side is missing; None means closed

    def vertices(self) -> List[Vec2]:
        # Use base offset so hex starts flat-topped. It rotates anyway.
        offset = math.pi / 6.0
        verts: List[Vec2] = []
        for i in range(6):
            a = self.angle + offset + (i * math.pi / 3.0)
            verts.append(
                Vec2(
                    self.center.x + self.radius * math.cos(a),
                    self.center.y + self.radius * math.sin(a),
                )
            )
        return verts

    def edges(self) -> List[Tuple[Vec2, Vec2, int]]:
        vs = self.vertices()
        es: List[Tuple[Vec2, Vec2, int]] = []
        for i in range(6):
            if self.missing_index is not None and i == self.missing_index:
                continue
            a = vs[i]
            b = vs[(i + 1) % 6]
            es.append((a, b, i))
        return es

    def point_velocity(self, p: Vec2) -> Vec2:
        # Rigid rotation about center: v = ω × r
        r = p - self.center
        return self.omega * perp_ccw(r)


@dataclass
class Ball:
    pos: Vec2
    vel: Vec2
    radius: float
    mass: float
    color: Tuple[int, int, int]
    omega: float = 0.0  # spin (radians/s)
    angle: float = 0.0  # for drawing a spin indicator

    def __post_init__(self) -> None:
        self.inertia = 0.5 * self.mass * (self.radius * self.radius)

    def integrate(self, dt: float, gravity_y: float) -> None:
        self.vel.y += gravity_y * dt
        self.pos += self.vel * dt
        self.angle += self.omega * dt

        # Air drag and spin damping (exponential-like)
        ld = max(0.0, 1.0 - AIR_DRAG * dt)
        sd = max(0.0, 1.0 - SPIN_DAMP * dt)
        self.vel *= ld
        self.omega *= sd


class Simulation:
    def __init__(self) -> None:
        if RANDOM_SEED is not None:
            random.seed(RANDOM_SEED)

        self.hexes: List[Hexagon] = []
        self.balls: List[Ball] = []

        self._init_hexes()
        self._init_balls()

        self.paused = False

    def _init_hexes(self) -> None:
        # Build HEX_COUNT hexagons, inner to outer
        for i in range(HEX_COUNT):
            r = INNER_RADIUS + i * HEX_SPACING
            if i < len(ROTATION_SPEEDS):
                omega = ROTATION_SPEEDS[i]
            else:
                omega = ROTATION_SPEEDS[-1]
            missing = (
                random.randrange(6) if i < HEX_COUNT - 1 else None
            )  # outermost closed
            self.hexes.append(
                Hexagon(
                    center=CENTER,
                    radius=r,
                    angle=0.0,
                    omega=omega,
                    missing_index=missing,
                )
            )

    def _random_point_in_innermost(self) -> Vec2:
        # Place inside a conservative circle inside the innermost hex:
        # use 60% of apothem to avoid accidental wall spawn.
        inner = self.hexes[0]
        apothem = inner.radius * math.cos(math.pi / 6.0)
        rad = 0.6 * apothem
        t = random.random() * 2.0 * math.pi
        rr = rad * math.sqrt(random.random())
        return inner.center + Vec2(math.cos(t), math.sin(t)) * rr

    def _init_balls(self) -> None:
        for i in range(BALL_COUNT):
            p = self._random_point_in_innermost()
            v = Vec2(
                random.uniform(-60.0, 60.0), random.uniform(-20.0, 20.0)
            )
            w = random.uniform(-3.0, 3.0)
            color = BALL_COLORS[i % len(BALL_COLORS)]
            self.balls.append(
                Ball(
                    pos=p,
                    vel=v,
                    radius=BALL_RADIUS,
                    mass=BALL_MASS,
                    color=color,
                    omega=w,
                )
            )

    def update(self, dt: float) -> None:
        # Rotate hexagons
        for hx in self.hexes:
            hx.angle += hx.omega * dt

        # Integrate balls
        for b in self.balls:
            b.integrate(dt, GRAVITY_Y)

        # Resolve collisions multiple passes for stability
        for _ in range(COLLISION_ITERS):
            any_hit = False
            for b in self.balls:
                hit = self._collide_ball_with_hexes(b)
                any_hit = any_hit or hit
            if not any_hit:
                break

    def _collide_ball_with_hexes(self, ball: Ball) -> bool:
        collided_any = False
        for hx in self.hexes:
            edges = hx.edges()
            for (a, b, _) in edges:
                q, _ = closest_point_on_segment(ball.pos, a, b)
                d = ball.pos - q
                dist2 = d.x * d.x + d.y * d.y
                r = ball.radius
                if dist2 >= r * r:
                    continue

                dist = math.sqrt(max(dist2, 1e-20))
                if dist > 1e-9:
                    n = d / dist  # normal from wall to center
                else:
                    # Rare degenerate: use a segment-based normal pointing
                    # toward the ball
                    seg = b - a
                    if seg.length_squared() < 1e-12:
                        continue
                    n = perp_ccw(seg).normalize()
                    if (ball.pos - a).dot(n) < 0.0:
                        n = -n

                # Relative velocity at contact
                v_wall = hx.point_velocity(q)
                v_rel = ball.vel - v_wall

                vn = v_rel.dot(n)
                if vn < 0.0:
                    # Normal impulse against moving infinite-mass wall
                    jn = -(1.0 + RESTITUTION) * vn * ball.mass
                    ball.vel += (jn / ball.mass) * n

                    # Friction: include ball spin at contact
                    t = perp_ccw(n)  # CCW tangent
                    vt = v_rel.dot(t) - ball.omega * ball.radius

                    denom = (1.0 / ball.mass) + (
                        (ball.radius * ball.radius) / ball.inertia
                    )
                    jt_unclamped = -vt / denom
                    jt_max = FRICTION_COEFF * jn
                    jt = clamp(jt_unclamped, -jt_max, jt_max)

                    ball.vel += (jt / ball.mass) * t
                    ball.omega += -(jt * ball.radius) / ball.inertia

                    collided_any = True

                # Positional correction to resolve overlap
                penetration = r - dist
                if penetration > 0.0:
                    # Bias with a factor to reduce jitter
                    correction = n * (penetration * 0.8)
                    ball.pos += correction
                    collided_any = True

        return collided_any

    def draw(self, surf: pygame.Surface) -> None:
        # Draw hexagon edges
        for i, hx in enumerate(self.hexes):
            edges = hx.edges()
            color = EDGE_COLOR
            for (a, b, idx) in edges:
                pygame.draw.line(
                    surf, color, (a.x, a.y), (b.x, b.y), EDGE_THICKNESS
                )

        # Draw balls with spin indicator
        for b in self.balls:
            pygame.draw.circle(
                surf, b.color, (int(b.pos.x), int(b.pos.y)), int(b.radius)
            )
            # Spin indicator line
            tip_dir = Vec2(math.cos(b.angle), math.sin(b.angle))
            tip = b.pos + tip_dir * (b.radius * 0.8)
            pygame.draw.line(
                surf, (20, 20, 20), (b.pos.x, b.pos.y), (tip.x, tip.y), 2
            )

    def reset(self) -> None:
        self.balls.clear()
        self._init_balls()


def main() -> None:
    pygame.init()
    pygame.display.set_caption(
        "Bouncing Balls in Nested Rotating Hexagons (no numpy)"
    )
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()

    sim = Simulation()
    accumulator = 0.0

    running = True
    while running:
        dt_real = clock.tick(TARGET_FPS) / 1000.0
        accumulator += dt_real

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    sim.paused = not sim.paused
                elif event.key == pygame.K_r:
                    sim.reset()
                elif event.key == pygame.K_ESCAPE:
                    running = False

        # Fixed-step physics
        if not sim.paused:
            while accumulator >= DT:
                sim.update(DT)
                accumulator -= DT

        # Render
        screen.fill(BG_COLOR)
        sim.draw(screen)

        # UI overlay
        font = pygame.font.SysFont("consolas", 16)
        txt = (
            "SPACE: pause/resume   R: reset   "
            f"g={GRAVITY_Y:.0f}  μ={FRICTION_COEFF:.2f}  "
            f"e={RESTITUTION:.2f}"
        )
        surf = font.render(txt, True, (220, 220, 220))
        screen.blit(surf, (12, 12))

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()