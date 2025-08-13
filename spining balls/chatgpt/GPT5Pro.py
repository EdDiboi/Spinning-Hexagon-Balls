"""
Nested Rotating Hexagons + Bouncing Balls (no NumPy)

Features
- Multiple nested regular hexagons, each rotating at its own angular speed.
- Each inner hexagon has exactly one randomly missing wall (outermost has none).
- Five balls with different colors start inside the innermost hexagon.
- Physics: gravity, air friction (linear damping), angular damping, realistic collision
  with moving walls: normal restitution and Coulomb friction that can spin up the balls.
- Adjustable parameters at the top.

Controls
- ESC or close window to quit.
- R to reseed missing-wall indices (keeps sizes/speeds).
- SPACE to pause/resume.
"""

import math
import random
import sys
from dataclasses import dataclass
import pygame
from pygame.math import Vector2

# =============================
# Adjustable parameters
# =============================

SCREEN_W, SCREEN_H = 1000, 800
BACKGROUND_COLOR = (10, 10, 20)
HEX_COLOR = (200, 200, 220)
HEX_THICKNESS = 3
USE_AA_LINES = True  # antialiased hex edges

BALL_COUNT = 5
BALL_RADIUS = 12.0
BALL_MASS = 1.0
BALL_COLORS = [
    (235, 64, 52),
    (58, 175, 169),
    (246, 198, 82),
    (137, 84, 254),
    (76, 209, 55),
]

# Physics
GRAVITY = 900.0          # px / s^2 downward
AIR_FRICTION = 0.08      # linear drag ~ per second
ANGULAR_DAMPING = 0.15   # per second
RESTITUTION = 0.75       # 0..1 bounciness for wall impacts
FRICTION_COEFF = 0.35    # Coulomb friction vs walls

MAX_SPEED = 1800.0       # clamp for stability
SUBSTEPS = 3             # physics substeps per frame (helps prevent tunneling)
FPS = 60

# Geometry: nested hexagons (outermost first)
# Option A: explicit radii list (pixels, circumradius to vertices)
# HEX_RADII = [340, 260, 190, 130]  # example
# Option B: generate from an outer radius and a shrink factor:
OUTER_RADIUS = 330
HEX_COUNT = 4
RADIUS_SHRINK = 0.72
HEX_RADII = [OUTER_RADIUS * (RADIUS_SHRINK ** i) for i in range(HEX_COUNT)]

# Rotation speeds (degrees per second) — one per hex, outermost first
# If length mismatches HEX_COUNT, we auto-generate.
ROT_SPEEDS_DEG = [30, -50, 80, -110]

# Random seed for reproducibility (or set to None for nondeterministic start)
RANDOM_SEED = None  # e.g., 1234


# =============================
# Utility
# =============================

def clamp(x, lo, hi):
    return lo if x < lo else hi if x > hi else x


def rotate90_cw(v: Vector2) -> Vector2:
    # Rotate by -90 degrees (clockwise)
    return Vector2(v.y, -v.x)


def closest_point_on_segment(p: Vector2, a: Vector2, b: Vector2):
    """Return (q, t) where q is closest point on segment AB to P, and t in [0,1] is the param."""
    ab = b - a
    ab_len2 = ab.x * ab.x + ab.y * ab.y
    if ab_len2 == 0.0:
        return a, 0.0
    t = (p - a).dot(ab) / ab_len2
    t = clamp(t, 0.0, 1.0)
    q = a + ab * t
    return q, t


def segment_inward_normal(a: Vector2, b: Vector2, center: Vector2) -> Vector2:
    """
    For a regular polygon, the vector from edge midpoint to center is perpendicular
    to the edge and points inward. This avoids worrying about winding direction.
    """
    mid = (a + b) * 0.5
    n = (center - mid)
    n_len = n.length()
    if n_len == 0.0:
        return Vector2(0, -1)
    return n / n_len


def perp(v: Vector2) -> Vector2:
    # Left-hand perpendicular (+90 deg)
    return Vector2(-v.y, v.x)


# =============================
# Data structures
# =============================

@dataclass
class Ball:
    pos: Vector2
    vel: Vector2
    r: float
    m: float
    color: tuple
    omega: float  # angular velocity (rad/s)

    @property
    def I(self) -> float:
        # 2D solid disk inertia about center: I = (1/2)*m*r^2
        return 0.5 * self.m * (self.r ** 2)

    def integrate(self, dt: float):
        # gravity
        self.vel.y += GRAVITY * dt

        # air drag
        if AIR_FRICTION > 0.0:
            drag = max(0.0, 1.0 - AIR_FRICTION * dt)
            self.vel *= drag

        # angular damping
        if ANGULAR_DAMPING > 0.0:
            self.omega *= max(0.0, 1.0 - ANGULAR_DAMPING * dt)

        # clamp speed to avoid tunneling
        if self.vel.length_squared() > MAX_SPEED * MAX_SPEED:
            self.vel.scale_to_length(MAX_SPEED)

        # integrate position
        self.pos += self.vel * dt


@dataclass
class HexRing:
    center: Vector2
    radius: float      # circumradius (center to vertex)
    angle: float       # current rotation in radians
    omega: float       # angular velocity (rad/s)
    missing_side: int  # edge index 0..5 for inner rings; None for outermost (no missing)

    def vertices(self):
        verts = []
        for i in range(6):
            a = self.angle + i * (math.pi / 3.0)  # 60 deg steps
            v = Vector2(math.cos(a), math.sin(a)) * self.radius
            verts.append(self.center + v)
        return verts

    def edges(self):
        verts = self.vertices()
        for i in range(6):
            a = verts[i]
            b = verts[(i + 1) % 6]
            yield i, a, b

    def draw(self, surf):
        verts = self.vertices()
        # draw each edge; skip the missing one (if any)
        for i in range(6):
            if self.missing_side is not None and i == self.missing_side:
                continue
            a = verts[i]
            b = verts[(i + 1) % 6]
            if USE_AA_LINES:
                pygame.draw.aaline(surf, HEX_COLOR, a, b)
            else:
                pygame.draw.line(surf, HEX_COLOR, a, b, HEX_THICKNESS)


# =============================
# Collision resolution with moving edges
# =============================

def resolve_collision_with_edge(ball: Ball,
                                hexring: HexRing,
                                a: Vector2, b: Vector2,
                                center: Vector2):
    """
    Resolve collision of 'ball' with a single rotating edge AB of a hex ring.
    The edge is part of a rigid body rotating about 'center' with angular velocity hexring.omega.
    """
    q, t = closest_point_on_segment(ball.pos, a, b)
    to_center = ball.pos - q
    dist = to_center.length()

    if dist >= ball.r:
        return False  # no overlap

    # inward normal (toward polygon interior)
    n_in = segment_inward_normal(a, b, center)

    # choose contact normal pointing toward the ball
    # sign = +1 if ball is on interior side of edge; else -1
    sign_side = 1.0 if (ball.pos - q).dot(n_in) >= 0.0 else -1.0
    n = n_in * sign_side
    n_len = n.length()
    if n_len == 0.0:
        return False
    n = n / n_len

    # contact tangent consistent with n: rotate by -90 deg (clockwise)
    t_hat = rotate90_cw(n)

    # wall contact point velocity from rigid rotation: v = ω x r
    r_vec = q - center
    v_wall = Vector2(-r_vec.y, r_vec.x) * hexring.omega  # perp(r_vec) * omega

    v_rel = ball.vel - v_wall
    v_rel_n = v_rel.dot(n)
    if v_rel_n >= 0.0:
        # moving away along normal; do not resolve
        # but still separate geometrically to avoid sinking
        push = (ball.r - dist)
        if push > 0:
            ball.pos += n * push
        return False

    # Normal impulse (wall treated as infinite mass)
    Jn = -(1.0 + RESTITUTION) * v_rel_n * ball.m

    # Tangential slip speed of ball surface at contact:
    # vt_surface = (v_rel · t) + omega_ball * r
    vt_surface = v_rel.dot(t_hat) + ball.omega * ball.r

    # Effective mass for tangent (includes rotation of the ball)
    inv_m_eff = (1.0 / ball.m) + (ball.r * ball.r) / ball.I
    m_eff = 1.0 / inv_m_eff

    # Ideal tangential impulse to cancel slip; limited by Coulomb friction
    Jt_ideal = -vt_surface * m_eff
    Jt_max = FRICTION_COEFF * abs(Jn)
    Jt = clamp(Jt_ideal, -Jt_max, Jt_max)

    # Apply impulses
    ball.vel += (Jn / ball.m) * n + (Jt / ball.m) * t_hat
    ball.omega += (Jt * ball.r) / ball.I  # torque = Jt * r

    # Positional correction to separate
    penetration = ball.r - dist
    if penetration > 0.0:
        ball.pos += n * (penetration + 1e-3)

    return True


def resolve_collision_with_vertex(ball: Ball,
                                  hexring: HexRing,
                                  vtx: Vector2,
                                  center: Vector2):
    """
    Fallback collision with a rotating vertex (point contact).
    """
    to_center = ball.pos - vtx
    dist = to_center.length()
    if dist >= ball.r or dist == 0.0:
        return False

    n = to_center / dist  # normal from vertex to ball
    t_hat = rotate90_cw(n)

    r_vec = vtx - center
    v_wall = Vector2(-r_vec.y, r_vec.x) * hexring.omega

    v_rel = ball.vel - v_wall
    v_rel_n = v_rel.dot(n)
    if v_rel_n >= 0.0:
        # moving away; just separate
        ball.pos += n * (ball.r - dist)
        return False

    # Normal impulse
    Jn = -(1.0 + RESTITUTION) * v_rel_n * ball.m

    # Tangential slip (choose t perpendicular to n)
    vt_surface = v_rel.dot(t_hat) + ball.omega * ball.r
    inv_m_eff = (1.0 / ball.m) + (ball.r * ball.r) / ball.I
    m_eff = 1.0 / inv_m_eff
    Jt_ideal = -vt_surface * m_eff
    Jt_max = FRICTION_COEFF * abs(Jn)
    Jt = clamp(Jt_ideal, -Jt_max, Jt_max)

    ball.vel += (Jn / ball.m) * n + (Jt / ball.m) * t_hat
    ball.omega += (Jt * ball.r) / ball.I

    ball.pos += n * (ball.r - dist + 1e-3)
    return True


# =============================
# Simulation setup
# =============================

def build_hex_system(center: Vector2):
    # Rotation speeds
    speeds_deg = ROT_SPEEDS_DEG[:]
    if len(speeds_deg) != len(HEX_RADII):
        speeds_deg = []
        base = 28.0
        for i in range(len(HEX_RADII)):
            s = base * (i + 1)
            speeds_deg.append(s if i % 2 == 0 else -1.5 * s)

    rings = []
    for i, R in enumerate(HEX_RADII):
        omega = math.radians(speeds_deg[i])
        angle0 = random.uniform(0.0, 2.0 * math.pi)
        missing = None if i == 0 else random.randint(0, 5)  # outermost has none
        rings.append(HexRing(center=center, radius=R, angle=angle0, omega=omega, missing_side=missing))
    return rings


def random_point_in_innermost(center: Vector2, inner_radius: float, margin: float):
    """
    Sample a point uniformly in a circle of radius equal to the apothem of the innermost hex,
    minus margin. This ensures the ball starts inside the innermost hex without penetrating walls.
    """
    # Apothem (center to side) for hex: a = R * cos(π/6) = R * √3 / 2
    apothem = inner_radius * (math.sqrt(3) / 2.0)
    r_max = max(0.0, apothem - margin)
    if r_max <= 0:
        return Vector2(center)
    # Sample radius with sqrt(rand) for uniform area
    rr = r_max * math.sqrt(random.random())
    ang = random.uniform(0.0, 2.0 * math.pi)
    return center + Vector2(math.cos(ang), math.sin(ang)) * rr


def make_balls(center: Vector2, innermost_radius: float):
    balls = []
    for i in range(BALL_COUNT):
        placed = False
        for _ in range(200):
            pos = random_point_in_innermost(center, innermost_radius, margin=BALL_RADIUS + 6.0)
            # avoid initial overlaps with other balls
            ok = True
            for b in balls:
                if (pos - b.pos).length_squared() < (b.r + BALL_RADIUS + 2.0) ** 2:
                    ok = False
                    break
            if ok:
                placed = True
                break

        if not placed:
            pos = center + Vector2(random.uniform(-10, 10), random.uniform(-10, 10))

        vel = Vector2(random.uniform(-80, 80), random.uniform(-40, 40))
        omega = random.uniform(-3.0, 3.0)
        balls.append(Ball(pos=pos, vel=vel, r=BALL_RADIUS, m=BALL_MASS, color=BALL_COLORS[i % len(BALL_COLORS)], omega=omega))
    return balls


# =============================
# Main loop
# =============================

def main():
    if RANDOM_SEED is not None:
        random.seed(RANDOM_SEED)

    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption("Bouncing Balls in Nested Rotating Hexagons")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 18)

    center = Vector2(SCREEN_W / 2.0, SCREEN_H / 2.0)
    rings = build_hex_system(center)
    balls = make_balls(center, rings[-1].radius)  # innermost ring is last in HEX_RADII list

    paused = False

    running = True
    while running:
        dt_frame = clock.tick(FPS) / 1000.0
        dt_frame = min(dt_frame, 1.0 / 30.0)  # clamp to avoid huge steps if window drags

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_SPACE:
                    paused = not paused
                elif event.key == pygame.K_r:
                    # reseed missing sides; keep angles/speeds
                    for i, ring in enumerate(rings):
                        ring.missing_side = None if i == 0 else random.randint(0, 5)

        if not paused:
            # physics substeps
            dt = dt_frame / SUBSTEPS if SUBSTEPS > 0 else dt_frame

            for _ in range(SUBSTEPS):
                # advance hex rotations
                for ring in rings:
                    ring.angle += ring.omega * dt

                # integrate balls
                for ball in balls:
                    ball.integrate(dt)

                # collisions: balls with hex rings
                for ball in balls:
                    # resolve against each ring, outermost first improves containment
                    for ring_idx, ring in enumerate(rings):
                        verts = list(ring.vertices())
                        did_collide = False

                        # First check edge collisions
                        for i, a, b in ring.edges():
                            if ring.missing_side is not None and i == ring.missing_side:
                                continue  # skip missing wall
                            if resolve_collision_with_edge(ball, ring, a, b, ring.center):
                                did_collide = True
                                # Avoid double-resolving against adjacent edge within same substep
                                # to reduce jitter near corners
                                break

                        if not did_collide:
                            # Fallback: vertex collisions to catch corner hits
                            # Only check vertices adjacent to missing wall if that wall exists
                            v_indices = range(6)
                            for vi in v_indices:
                                # For rings with a missing side, its endpoints might still be hit as vertices,
                                # but since the wall is missing, allow passing through by NOT resolving against
                                # those two vertices. This keeps the gap clean.
                                if ring.missing_side is not None:
                                    skip0 = ring.missing_side
                                    skip1 = (ring.missing_side + 1) % 6
                                    if vi == skip0 or vi == skip1:
                                        continue
                                vtx = verts[vi]
                                if resolve_collision_with_vertex(ball, ring, vtx, ring.center):
                                    break

        # draw
        screen.fill(BACKGROUND_COLOR)
        for ring in rings:
            ring.draw(screen)

        for ball in balls:
            pygame.draw.circle(screen, ball.color, (int(ball.pos.x), int(ball.pos.y)), int(ball.r))
            # small line to show spin direction
            tip = ball.pos + rotate90_cw(Vector2(1, 0)) * (ball.omega * 2.0)
            pygame.draw.circle(screen, (230, 230, 230), (int(ball.pos.x), int(ball.pos.y)), 2)

        # HUD
        info = f"Rings: {len(rings)} | G={GRAVITY:.0f} | mu={FRICTION_COEFF:.2f} | e={RESTITUTION:.2f} | " \
               f"air={AIR_FRICTION:.2f} | ang_damp={ANGULAR_DAMPING:.2f} | sub={SUBSTEPS} | FPS ~ {clock.get_fps():.0f}"
        text_surf = font.render(info, True, (180, 180, 200))
        screen.blit(text_surf, (10, 10))

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
