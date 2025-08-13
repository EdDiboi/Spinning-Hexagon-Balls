"""
Nested Rotating Hexagons: Ball Physics Simulation (no NumPy)

Controls
- Space: pause/resume
- R: reset balls and randomize missing sides
- M: only randomize missing sides
- 1/2: decrease/increase gravity
- 3/4: decrease/increase air drag
- 5/6: decrease/increase friction coefficient
- 7/8: decrease/increase restitution (bounciness)
- 9/0: decrease/increase angular damping
- [ / ]: slow down / speed up all ring rotation speeds
- D: toggle debug overlays (normals/contact points)

Adjustable parameters are grouped under the CONFIG section.
Requires: pygame 2.x  (pip install pygame)
"""

import math
import random
from dataclasses import dataclass
from typing import List, Tuple, Optional

import pygame

Vec = Tuple[float, float]

# ==========================
# CONFIG: tune these values
# ==========================
CONFIG = {
    "SCREEN": (1000, 1000),        # width, height in pixels
    "FPS": 120,                    # target frames per second
    "BALL_COUNT": 5,
    "BALL_RADIUS": 12.0,
    "BALL_COLORS": [
        (235, 64, 52),   # red
        (52, 168, 235),  # blue
        (52, 235, 119),  # green
        (238, 207, 55),  # yellow
        (189, 55, 238),  # purple
    ],
    # Gravity in px/s^2 downward
    "GRAVITY": 900.0,
    # Linear air drag per second (0 = none). Applied as v *= (1 - AIR_DRAG*dt)
    "AIR_DRAG": 0.02,
    # Coulomb friction coefficient against walls and during ball-ball contact
    "FRICTION_COEFF": 0.35,
    # Coefficient of restitution for collisions (0 = inelastic, 1 = bouncy)
    "RESTITUTION": 0.85,
    # Angular damping per second (spin slows down)
    "ANGULAR_DAMPING": 0.06,
    # Hexagon radii (circumradii). Add or remove for more/fewer rings.
    # Outermost ring is the last element and has no missing side.
    "HEX_RADII": [120, 200, 280, 360, 440],
    # Rotation speeds in degrees/sec for each ring, same length as HEX_RADII
    "HEX_SPEEDS_DEG": [70, -45, 30, -20, 12],
    # Visuals
    "BG_COLOR": (12, 14, 22),
    "RING_COLOR": (220, 220, 220),
    "RING_WIDTH": 3,
    "CONTACT_DEBUG": False,
}

# ==========================
# Vector utilities
# ==========================

def v_add(a: Vec, b: Vec) -> Vec:
    return (a[0] + b[0], a[1] + b[1])


def v_sub(a: Vec, b: Vec) -> Vec:
    return (a[0] - b[0], a[1] - b[1])


def v_mul(a: Vec, s: float) -> Vec:
    return (a[0] * s, a[1] * s)


def v_dot(a: Vec, b: Vec) -> float:
    return a[0] * b[0] + a[1] * b[1]


def v_len(a: Vec) -> float:
    return math.hypot(a[0], a[1])


def v_norm(a: Vec) -> Vec:
    l = v_len(a)
    if l == 0.0:
        return (0.0, 0.0)
        
    return (a[0] / l, a[1] / l)


def v_perp(a: Vec) -> Vec:
    return (-a[1], a[0])


def clamp(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else hi if x > hi else x

# ==========================
# Geometry helpers
# ==========================

def rotate_point_around(c: Vec, p: Vec, angle: float) -> Vec:
    # rotate p around c by angle (radians)
    s, co = math.sin(angle), math.cos(angle)
    dx, dy = p[0] - c[0], p[1] - c[1]
    return (c[0] + dx * co - dy * s, c[1] + dx * s + dy * co)


def regular_hex_vertices(center: Vec, radius: float, rotation: float) -> List[Vec]:
    verts = []
    for i in range(6):
        ang = rotation + (i * (math.tau / 6.0))
        verts.append((center[0] + radius * math.cos(ang), center[1] + radius * math.sin(ang)))
    return verts  # counterclockwise

# ==========================
# Physics objects
# ==========================

@dataclass
class Ball:
    pos: Vec
    vel: Vec
    radius: float
    color: Tuple[int, int, int]
    omega: float = 0.0  # angular velocity (rad/s), positive = CCW
    mass: float = 1.0

    def step_dynamics(self, dt: float, gravity: float, air_drag: float, ang_damp: float):
        # gravity
        self.vel = (self.vel[0], self.vel[1] + gravity * dt)
        # linear drag
        if air_drag > 0.0:
            factor = max(0.0, 1.0 - air_drag * dt)
            self.vel = (self.vel[0] * factor, self.vel[1] * factor)
        # angular damping
        if ang_damp > 0.0:
            self.omega *= max(0.0, 1.0 - ang_damp * dt)
        # integrate position
        self.pos = (self.pos[0] + self.vel[0] * dt, self.pos[1] + self.vel[1] * dt)

    def draw(self, surf: pygame.Surface):
        pygame.draw.circle(surf, self.color, (int(self.pos[0]), int(self.pos[1])), int(self.radius))
        # spin marker
        dir_vec = (math.cos(self.omega * 0.2), math.sin(self.omega * 0.2))
        tip = (self.pos[0] + dir_vec[0] * self.radius * 0.8, self.pos[1] + dir_vec[1] * self.radius * 0.8)
        pygame.draw.line(surf, (30, 30, 30), (int(self.pos[0]), int(self.pos[1])), (int(tip[0]), int(tip[1])), 2)

@dataclass
class HexRing:
    center: Vec
    radius: float
    omega: float  # rad/s, positive CCW
    angle: float = 0.0
    missing_side: Optional[int] = None  # 0..5 for inner rings, None for outermost

    def update(self, dt: float):
        self.angle += self.omega * dt

    def segments(self) -> List[Tuple[Vec, Vec]]:
        verts = regular_hex_vertices(self.center, self.radius, self.angle)
        segs = []
        for i in range(6):
            if self.missing_side is not None and i == self.missing_side:
                continue
            a, b = verts[i], verts[(i + 1) % 6]
            segs.append((a, b))
        return segs

    def velocity_at_point(self, p: Vec) -> Vec:
        # v = omega x r. In 2D: (-w*y, w*x) for r relative to center
        rx, ry = p[0] - self.center[0], p[1] - self.center[1]
        return (-self.omega * ry, self.omega * rx)

    def draw(self, surf: pygame.Surface, color: Tuple[int, int, int], width: int):
        verts = regular_hex_vertices(self.center, self.radius, self.angle)
        for i in range(6):
            if self.missing_side is not None and i == self.missing_side:
                continue
            a, b = verts[i], verts[(i + 1) % 6]
            pygame.draw.line(surf, color, (int(a[0]), int(a[1])), (int(b[0]), int(b[1])), width)

# ==========================
# Collision resolution
# ==========================

class ContactDebug:
    def __init__(self):
        self.points: List[Tuple[Vec, Vec]] = []  # (point, normal)

    def add(self, p: Vec, n: Vec):
        self.points.append((p, n))

    def draw(self, surf: pygame.Surface):
        for p, n in self.points:
            pygame.draw.circle(surf, (255, 90, 90), (int(p[0]), int(p[1])), 3)
            q = (p[0] + n[0] * 20.0, p[1] + n[1] * 20.0)
            pygame.draw.line(surf, (90, 255, 90), (int(p[0]), int(p[1])), (int(q[0]), int(q[1])), 2)
        self.points.clear()


def resolve_ball_segment(ball: Ball, a: Vec, b: Vec, ring: HexRing, cfg, dbg: Optional[ContactDebug] = None):
    # closest point on segment a-b to circle center
    ab = v_sub(b, a)
    ab2 = v_dot(ab, ab)
    if ab2 == 0.0:
        return
    ap = v_sub(ball.pos, a)
    t = clamp(v_dot(ap, ab) / ab2, 0.0, 1.0)
    closest = (a[0] + ab[0] * t, a[1] + ab[1] * t)
    diff = v_sub(ball.pos, closest)
    dist = v_len(diff)
    overlap = ball.radius - dist
    if overlap <= 0.0:
        return

    # collision normal from wall toward ball
    n = v_norm(diff) if dist > 1e-6 else v_norm(v_perp(ab))
    tvec = v_perp(n)

    v_wall = ring.velocity_at_point(closest)
    v_rel = v_sub(ball.vel, v_wall)

    v_rel_n = v_dot(v_rel, n)
    v_rel_t = v_dot(v_rel, tvec) - ball.omega * ball.radius

    restitution = cfg["RESTITUTION"]
    mu = cfg["FRICTION_COEFF"]

    m = ball.mass
    I = 0.5 * m * ball.radius * ball.radius  # solid disk in 2D

    Jn = 0.0
    if v_rel_n < 0.0:
        Jn = -(1.0 + restitution) * v_rel_n * m

    # Tangential impulse with rotational coupling
    denom_t = (1.0 / m) + (ball.radius * ball.radius) / I  # equals 3 for I=0.5*m*r^2, m=1
    Jt = -v_rel_t / denom_t
    maxJt = mu * abs(Jn)
    if abs(Jt) > maxJt:
        Jt = clamp(Jt, -maxJt, maxJt)

    # Apply impulses
    impulse = (n[0] * Jn + tvec[0] * Jt, n[1] * Jn + tvec[1] * Jt)
    ball.vel = (ball.vel[0] + impulse[0] / m, ball.vel[1] + impulse[1] / m)
    ball.omega += (-Jt * ball.radius) / I

    # Positional correction to resolve penetration
    correction = max(0.0, overlap + 0.0005) * 0.9
    ball.pos = (ball.pos[0] + n[0] * correction, ball.pos[1] + n[1] * correction)

    if dbg is not None:
        dbg.add(closest, n)


def resolve_ball_ball(b1: Ball, b2: Ball, cfg, dbg: Optional[ContactDebug] = None):
    delta = v_sub(b2.pos, b1.pos)
    dist = v_len(delta)
    min_dist = b1.radius + b2.radius
    if dist == 0.0:
        # avoid zero division. Nudge apart slightly
        n = (1.0, 0.0)
        dist = min_dist
    else:
        n = (delta[0] / dist, delta[1] / dist)

    if dist >= min_dist:
        return

    tvec = v_perp(n)

    # Relative velocities at contact (including spin)
    v_rel = v_sub(b1.vel, b2.vel)
    v_rel_n = v_dot(v_rel, n)

    v1_t = v_dot(b1.vel, tvec) + b1.omega * b1.radius
    v2_t = v_dot(b2.vel, tvec) - b2.omega * b2.radius
    v_rel_t = v1_t - v2_t

    restitution = cfg["RESTITUTION"]
    mu = cfg["FRICTION_COEFF"]

    m1 = b1.mass
    m2 = b2.mass
    I1 = 0.5 * m1 * b1.radius * b1.radius
    I2 = 0.5 * m2 * b2.radius * b2.radius

    # Normal impulse (equal masses common in this demo)
    inv_mass_sum = (1.0 / m1) + (1.0 / m2)
    Jn = 0.0
    if v_rel_n < 0.0:
        Jn = -(1.0 + restitution) * v_rel_n / inv_mass_sum

    # Tangential impulse with spin coupling
    denom_t = inv_mass_sum + (b1.radius * b1.radius) / I1 + (b2.radius * b2.radius) / I2
    Jt = -v_rel_t / denom_t
    maxJt = mu * abs(Jn)
    if abs(Jt) > maxJt:
        Jt = clamp(Jt, -maxJt, maxJt)

    # Apply impulses (opposite directions)
    impulse = (n[0] * Jn + tvec[0] * Jt, n[1] * Jn + tvec[1] * Jt)
    b1.vel = (b1.vel[0] + impulse[0] / m1, b1.vel[1] + impulse[1] / m1)
    b2.vel = (b2.vel[0] - impulse[0] / m2, b2.vel[1] - impulse[1] / m2)

    b1.omega += (Jt * b1.radius) / I1
    b2.omega += (Jt * b2.radius) / I2

    # Positional correction: separate equally
    overlap = min_dist - dist
    corr = (overlap / 2.0) * 1.05
    b1.pos = (b1.pos[0] - n[0] * corr, b1.pos[1] - n[1] * corr)
    b2.pos = (b2.pos[0] + n[0] * corr, b2.pos[1] + n[1] * corr)

    if dbg is not None:
        contact_point = (b1.pos[0] + n[0] * b1.radius, b1.pos[1] + n[1] * b1.radius)
        dbg.add(contact_point, n)

# ==========================
# Initialization helpers
# ==========================

def make_rings(center: Vec) -> List[HexRing]:
    radii = CONFIG["HEX_RADII"]
    speeds_deg = CONFIG["HEX_SPEEDS_DEG"]
    if len(radii) != len(speeds_deg):
        raise ValueError("HEX_RADII and HEX_SPEEDS_DEG must match in length")

    rings: List[HexRing] = []
    for i, (r, spd_deg) in enumerate(zip(radii, speeds_deg)):
        missing = None if i == len(radii) - 1 else random.randint(0, 5)
        rings.append(HexRing(center=center, radius=r, omega=math.radians(spd_deg), angle=0.0, missing_side=missing))
    return rings


def point_in_circle(center: Vec, radius: float) -> Vec:
    ang = random.random() * math.tau
    rad = radius * math.sqrt(random.random())  # uniform disk
    return (center[0] + rad * math.cos(ang), center[1] + rad * math.sin(ang))


def init_balls(center: Vec, inner_radius: float) -> List[Ball]:
    balls: List[Ball] = []
    for i in range(CONFIG["BALL_COUNT"]):
        pos = point_in_circle(center, inner_radius * 0.45)
        vel = (random.uniform(-60, 60), random.uniform(-60, 60))
        color = CONFIG["BALL_COLORS"][i % len(CONFIG["BALL_COLORS"])]
        balls.append(Ball(pos=pos, vel=vel, radius=CONFIG["BALL_RADIUS"], color=color, omega=random.uniform(-5.0, 5.0)))
    return balls

# ==========================
# Main loop
# ==========================

def main():
    pygame.init()
    screen = pygame.display.set_mode(CONFIG["SCREEN"], pygame.SCALED | pygame.RESIZABLE)
    pygame.display.set_caption("Nested Rotating Hexagons: Ball Physics Simulation")
    clock = pygame.time.Clock()

    center = (CONFIG["SCREEN"][0] / 2.0, CONFIG["SCREEN"][1] / 2.0)

    random.seed()
    rings = make_rings(center)
    balls = init_balls(center, CONFIG["HEX_RADII"][0])
    dbg = ContactDebug()

    paused = False
    rot_speed_scale = 1.0

    running = True
    while running:
        dt = clock.tick(CONFIG["FPS"]) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    paused = not paused
                elif event.key == pygame.K_r:
                    # full reset
                    rings = make_rings(center)
                    balls = init_balls(center, CONFIG["HEX_RADII"][0])
                elif event.key == pygame.K_m:
                    # only randomize missing sides on inner rings
                    for i, ring in enumerate(rings[:-1]):
                        ring.missing_side = random.randint(0, 5)
                elif event.key == pygame.K_d:
                    CONFIG["CONTACT_DEBUG"] = not CONFIG["CONTACT_DEBUG"]
                elif event.key == pygame.K_1:
                    CONFIG["GRAVITY"] *= 0.9
                elif event.key == pygame.K_2:
                    CONFIG["GRAVITY"] *= 1.1
                elif event.key == pygame.K_3:
                    CONFIG["AIR_DRAG"] = max(0.0, CONFIG["AIR_DRAG"] * 0.9)
                elif event.key == pygame.K_4:
                    CONFIG["AIR_DRAG"] = CONFIG["AIR_DRAG"] * 1.1
                elif event.key == pygame.K_5:
                    CONFIG["FRICTION_COEFF"] = max(0.0, CONFIG["FRICTION_COEFF"] * 0.9)
                elif event.key == pygame.K_6:
                    CONFIG["FRICTION_COEFF"] = CONFIG["FRICTION_COEFF"] * 1.1
                elif event.key == pygame.K_7:
                    CONFIG["RESTITUTION"] = max(0.0, CONFIG["RESTITUTION"] - 0.05)
                elif event.key == pygame.K_8:
                    CONFIG["RESTITUTION"] = min(1.0, CONFIG["RESTITUTION"] + 0.05)
                elif event.key == pygame.K_9:
                    CONFIG["ANGULAR_DAMPING"] = max(0.0, CONFIG["ANGULAR_DAMPING"] * 0.9)
                elif event.key == pygame.K_0:
                    CONFIG["ANGULAR_DAMPING"] = CONFIG["ANGULAR_DAMPING"] * 1.1
                elif event.key == pygame.K_LEFTBRACKET:  # [
                    rot_speed_scale *= 0.9
                elif event.key == pygame.K_RIGHTBRACKET:  # ]
                    rot_speed_scale *= 1.1

        screen.fill(CONFIG["BG_COLOR"])

        if not paused:
            # update ring angles
            for ring in rings:
                ring.angle += ring.omega * rot_speed_scale * dt

            # integrate balls
            for b in balls:
                b.step_dynamics(dt, CONFIG["GRAVITY"], CONFIG["AIR_DRAG"], CONFIG["ANGULAR_DAMPING"])

            # resolve ball-ball collisions (optional but adds realism)
            for i in range(len(balls)):
                for j in range(i + 1, len(balls)):
                    resolve_ball_ball(balls[i], balls[j], CONFIG, dbg if CONFIG["CONTACT_DEBUG"] else None)

            # resolve ball-ring segment collisions; multiple passes to stabilize
            for _ in range(2):
                for ring in rings:
                    for a, b in ring.segments():
                        for ball in balls:
                            resolve_ball_segment(ball, a, b, ring, CONFIG, dbg if CONFIG["CONTACT_DEBUG"] else None)

            # keep balls within screen bounds just in case they slip out
            w, h = screen.get_size()
            for b in balls:
                if b.pos[0] < -1000 or b.pos[0] > w + 1000 or b.pos[1] < -1000 or b.pos[1] > h + 1000:
                    b.pos = (center[0], center[1])
                    b.vel = (0.0, 0.0)
                    b.omega = 0.0

        # draw rings and balls
        for ring in rings:
            ring.draw(screen, CONFIG["RING_COLOR"], CONFIG["RING_WIDTH"])

        for b in balls:
            b.draw(screen)

        if CONFIG["CONTACT_DEBUG"]:
            dbg.draw(screen)

        # HUD
        hud_font = pygame.font.SysFont("consolas", 16)
        txt = f"g={CONFIG['GRAVITY']:.1f}  drag={CONFIG['AIR_DRAG']:.3f}  mu={CONFIG['FRICTION_COEFF']:.2f}  e={CONFIG['RESTITUTION']:.2f}  angDamp={CONFIG['ANGULAR_DAMPING']:.3f}  rotScale={rot_speed_scale:.2f}"
        hud = hud_font.render(txt, True, (200, 200, 200))
        screen.blit(hud, (10, 10))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
