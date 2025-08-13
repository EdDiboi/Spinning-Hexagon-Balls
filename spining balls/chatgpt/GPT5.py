import math
import random
import sys
from dataclasses import dataclass

import pygame

# ===========================================
# Adjustable parameters
# ===========================================
SCREEN_SIZE = (1000, 800)
BACKGROUND_COLOR = (8, 10, 12)

# Physics parameters
GRAVITY = 900.0            # px/s^2, downward acceleration
AIR_FRICTION = 0.000       # per second fractional velocity loss due to air (0.0 to ~0.1)
WALL_FRICTION = 0.25       # tangential relative velocity reduction factor [0..1]
RESTITUTION = 0.8          # bounciness for normal component [0..1]
BALL_RADIUS = 10
BALL_MASS = 1.0            # unit mass per ball
TIME_SCALE = 1.0           # speed multiplier for the whole simulation
MAX_DT = 1/60              # clamp large frames for stability

# Hexagon configuration
HEX_CENTER = (SCREEN_SIZE[0] // 2, SCREEN_SIZE[1] // 2)
HEX_RADII = [90, 170, 260, 350]  # inner to outer
HEX_LINE_WIDTH = 3

# Rotation speeds in degrees per second for each hex (inner to outer)
HEX_ROTATION_SPEEDS = [70, -40, 25, -12]

# Visuals
BALL_COLORS = [
    (240, 70, 70),   # red
    (70, 170, 240),  # blue
    (80, 220, 120),  # green
    (240, 200, 80),  # yellow
    (190, 90, 240),  # purple
]
BALL_TRAIL = True
TRAIL_FADE = 30       # alpha of trail fill per frame (0..255)

# Random seed for reproducibility. Set to None to vary each run.
RANDOM_SEED = None

# ===========================================
# Math helpers (no numpy)
# ===========================================

def dot(a, b):
    return a[0]*b[0] + a[1]*b[1]

def sub(a, b):
    return (a[0]-b[0], a[1]-b[1])

def add(a, b):
    return (a[0]+b[0], a[1]+b[1])

def mul(a, s):
    return (a[0]*s, a[1]*s)

def length(v):
    return math.hypot(v[0], v[1])

def normalize(v):
    l = length(v)
    if l == 0:
        return (0.0, 0.0)
    return (v[0]/l, v[1]/l)

def clamp01(x):
    return 0.0 if x < 0.0 else 1.0 if x > 1.0 else x

def perp(v):
    # 2D perpendicular: rotates by +90 degrees
    return (-v[1], v[0])

# Closest point on segment AB to point P
# Returns (closest_point, t) where t in [0,1]

def closest_point_on_segment(A, B, P):
    AB = sub(B, A)
    ab2 = dot(AB, AB)
    if ab2 == 0:
        return (A, 0.0)
    t = dot(sub(P, A), AB) / ab2
    t = max(0.0, min(1.0, t))
    Q = add(A, mul(AB, t))
    return (Q, t)

# ===========================================
# Data classes
# ===========================================

@dataclass
class Ball:
    pos: tuple
    vel: tuple
    radius: float
    color: tuple
    omega: float = 0.0  # spin (rad/s), for angular momentum

    def integrate(self, dt):
        # Gravity
        self.vel = (self.vel[0], self.vel[1] + GRAVITY * dt)

        # Air friction (simple exponential drag approximation)
        if AIR_FRICTION > 0.0:
            self.vel = mul(self.vel, max(0.0, 1.0 - AIR_FRICTION * dt))

        # Update position
        self.pos = add(self.pos, mul(self.vel, dt))

        # Spin decays slightly due to air
        self.omega *= max(0.0, 1.0 - 0.05 * dt)

@dataclass
class Hexagon:
    center: tuple
    radius: float
    angle: float         # radians
    ang_speed: float     # radians per second
    missing_edge: int    # index of the missing wall, -1 means none missing

    def update(self, dt):
        self.angle += self.ang_speed * dt

    def vertices(self):
        cx, cy = self.center
        verts = []
        for i in range(6):
            a = self.angle + i * math.tau / 6
            x = cx + self.radius * math.cos(a)
            y = cy + self.radius * math.sin(a)
            verts.append((x, y))
        return verts

    def edges(self):
        v = self.vertices()
        return [ (v[i], v[(i+1) % 6]) for i in range(6) ]

    def wall_velocity_at(self, point):
        # For a pure rotation about center: v = omega x r
        r = sub(point, self.center)
        return mul(perp(r), self.ang_speed)

# ===========================================
# Collision resolution with a rotating segment
# ===========================================

def resolve_ball_segment(ball: Ball, A, B, hex_obj: Hexagon):
    # Find closest point Q on segment AB to ball center C
    C = ball.pos
    Q, t = closest_point_on_segment(A, B, C)
    n_vec = sub(C, Q)
    dist = length(n_vec)
    if dist == 0:
        # Degenerate, pick segment normal
        seg = sub(B, A)
        n = normalize(perp(seg))
    else:
        n = (n_vec[0]/dist, n_vec[1]/dist)

    # Check penetration
    penetration = ball.radius - dist
    if penetration <= 0:
        return  # no collision

    # Compute relative velocity at contact
    v_wall = hex_obj.wall_velocity_at(Q)
    v_rel = sub(ball.vel, v_wall)

    # Only resolve if moving toward the wall
    approaching = dot(v_rel, n) < 0.0
    if not approaching:
        # Still separate positional overlap to avoid sticking
        ball.pos = add(ball.pos, mul(n, penetration + 0.1))
        return

    m = BALL_MASS

    # Normal component impulse: reflect relative normal with restitution
    v_rel_n = dot(v_rel, n)
    v_rel_tan_vec = sub(v_rel, mul(n, v_rel_n))

    # After collision, relative normal component is -e * v_rel_n
    v_rel_n_after = -RESTITUTION * v_rel_n

    # Tangential friction: scale the tangential relative velocity
    # Effective simple model: reduce magnitude by factor (1 - WALL_FRICTION)
    v_rel_tan_after = mul(v_rel_tan_vec, max(0.0, 1.0 - WALL_FRICTION))

    v_rel_after = add(mul(n, v_rel_n_after), v_rel_tan_after)
    # Convert back to world velocity
    new_vel = add(v_rel_after, v_wall)

    # Apply change to ball velocity
    dv = sub(new_vel, ball.vel)
    ball.vel = new_vel

    # Correct positional penetration slightly beyond to avoid jitter
    ball.pos = add(ball.pos, mul(n, penetration + 0.5))

    # Spin update due to tangential impulse
    # Tangential impulse J_t = m * (v_rel_tan_after - v_rel_tan)
    v_rel_tan_before = v_rel_tan_vec
    delta_v_tan = sub(v_rel_tan_after, v_rel_tan_before)
    J_t = m * length(delta_v_tan) * (1 if dot(v_rel_tan_before, perp(n)) >= 0 else -1)

    # For a solid disk in 2D, I = 0.5 m R^2. Torque = J_t * R
    # Δω = τ / I = (J_t * R) / (0.5 m R^2) = 2 * J_t / (m * R)
    if ball.radius > 0:
        ball.omega += 2.0 * J_t / (m * ball.radius)

# ===========================================
# World setup
# ===========================================

def build_hexagons():
    hexes = []
    for i, r in enumerate(HEX_RADII):
        deg = HEX_ROTATION_SPEEDS[i % len(HEX_ROTATION_SPEEDS)]
        ang_speed = math.radians(deg)
        # All nested hexagons EXCEPT the outermost have exactly one missing wall
        if i < len(HEX_RADII) - 1:
            missing = random.randint(0, 5)
        else:
            missing = -1
        hexes.append(Hexagon(center=HEX_CENTER, radius=r, angle=random.random()*math.tau,
                             ang_speed=ang_speed, missing_edge=missing))
    return hexes


def build_balls(count=5):
    balls = []
    inner_r = HEX_RADII[0] - BALL_RADIUS - 5
    cx, cy = HEX_CENTER
    for i in range(count):
        # Start within the innermost hexagon, near the center
        angle = random.random() * math.tau
        d = random.random() * inner_r * 0.3
        x = cx + d * math.cos(angle)
        y = cy + d * math.sin(angle)
        # Small randomized initial velocity
        vx = random.uniform(-80, 80)
        vy = random.uniform(-80, 80)
        color = BALL_COLORS[i % len(BALL_COLORS)]
        balls.append(Ball(pos=(x, y), vel=(vx, vy), radius=BALL_RADIUS, color=color))
    return balls

# ===========================================
# Rendering helpers
# ===========================================

def draw_hexagon(surface, hex_obj: Hexagon, color=(180, 180, 200)):
    verts = hex_obj.vertices()
    for i, (A) in enumerate(verts):
        j = (i + 1) % 6
        if i == hex_obj.missing_edge:
            continue
        B = verts[j]
        pygame.draw.line(surface, color, A, B, HEX_LINE_WIDTH)


def draw_ball(surface, ball: Ball):
    pygame.draw.circle(surface, ball.color, (int(ball.pos[0]), int(ball.pos[1])), ball.radius)
    # Optional spin indicator line
    tip_len = max(4, int(ball.radius * 0.8))
    dir_angle = ball.omega * 0.15  # slow down visualized spin motion
    tip = (ball.pos[0] + tip_len * math.cos(dir_angle), ball.pos[1] + tip_len * math.sin(dir_angle))
    pygame.draw.line(surface, (240, 240, 240), ball.pos, tip, 2)

# ===========================================
# Collision checking against all hexagons
# ===========================================

def collide_balls_with_hexes(balls, hexes):
    for hex_obj in hexes:
        edges = hex_obj.edges()
        for ei, (A, B) in enumerate(edges):
            if ei == hex_obj.missing_edge:
                continue  # pass through the gap
            for ball in balls:
                resolve_ball_segment(ball, A, B, hex_obj)

# ===========================================
# Main loop
# ===========================================

def main():
    if RANDOM_SEED is not None:
        random.seed(RANDOM_SEED)
    pygame.init()
    screen = pygame.display.set_mode(SCREEN_SIZE)
    pygame.display.set_caption("Nested Rotating Hexagons - Bouncing Balls")
    clock = pygame.time.Clock()

    # Trail surface for motion blur
    trail = pygame.Surface(SCREEN_SIZE, pygame.SRCALPHA)

    hexes = build_hexagons()
    balls = build_balls(len(BALL_COLORS))

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r:
                    # Reset scene
                    hexes = build_hexagons()
                    balls = build_balls(len(BALL_COLORS))
                elif event.key == pygame.K_SPACE:
                    # Toggle trail
                    global BALL_TRAIL
                    BALL_TRAIL = not BALL_TRAIL

        # Timing
        raw_dt = clock.tick(120) / 1000.0
        dt = min(MAX_DT, raw_dt * TIME_SCALE)

        # Update physics
        for h in hexes:
            h.update(dt)
        for b in balls:
            b.integrate(dt)

        collide_balls_with_hexes(balls, hexes)

        # Render
        if BALL_TRAIL:
            # Fade the trail slightly instead of clearing completely
            fade = pygame.Surface(SCREEN_SIZE, pygame.SRCALPHA)
            fade.fill((0, 0, 0, TRAIL_FADE))
            trail.blit(fade, (0, 0))
        else:
            trail.fill((0, 0, 0, 255))

        # Draw hexagons to trail for nice persistence
        for i, h in enumerate(hexes):
            c = (120 + i*20, 120 + i*16, 160 + i*10)
            draw_hexagon(trail, h, color=c)

        # Draw balls directly on trail to preserve motion
        for b in balls:
            draw_ball(trail, b)

        # Blit to screen
        screen.fill(BACKGROUND_COLOR)
        screen.blit(trail, (0, 0))

        # Heads-up parameters
        font = pygame.font.SysFont("consolas", 16)
        lines = [
            f"Gravity: {GRAVITY:.1f} px/s^2  Restitution: {RESTITUTION:.2f}",
            f"Wall friction: {WALL_FRICTION:.2f}  Air friction: {AIR_FRICTION:.3f}",
            f"Hex speeds (deg/s): {', '.join(str(s) for s in HEX_ROTATION_SPEEDS)}",
            "Press R to reset, SPACE to toggle trails, ESC to quit",
        ]
        y = 8
        for line in lines:
            surf = font.render(line, True, (220, 220, 220))
            screen.blit(surf, (8, y))
            y += 18

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pygame.quit()
        sys.exit(0)
