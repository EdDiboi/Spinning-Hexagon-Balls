# Bouncing balls in nested, rotating hexagons
# Requirements satisfied:
# - Multiple nested hexagons, each rotating at distinct speeds
# - Exactly one randomly missing wall on every inner hexagon; outermost has all walls
# - Five differently colored balls start inside the innermost hexagon
# - Realistic physics: gravity, air friction, collision restitution, friction, and ball spin (angular momentum)
# - Accurate collisions against moving (rotating) walls using relative velocity at the contact point
# - Adjustable parameters below
# - No numpy

import math
import random
import sys

import pygame

# -------------------------------
# Adjustable parameters (tune here)
# -------------------------------
CONFIG = {
    # Window
    "WIDTH": 1000,
    "HEIGHT": 800,
    "FPS": 120,

    # Physics
    "GRAVITY": 900.0,           # px/s^2 downward
    "AIR_DRAG": 0.02,           # linear damping per second (velocity)
    "ANGULAR_DAMPING": 0.05,    # linear damping per second (spin)
    "RESTITUTION": 0.35,        # bounciness against walls
    "FRICTION_COEFF": 0.6,      # Coulomb friction coefficient against walls

    # Balls
    "BALL_RADIUS": 12,
    "BALL_MASS": 1.0,
    "NUM_BALLS": 5,

    # Hexagons
    # List of circumradii (distance from center to each vertex).
    # The last hexagon in the list is the outermost and will have no missing wall.
    "HEX_RADII": [120, 200, 280, 360],
    # Distinct rotation speeds for each hexagon (radians per second).
    # If list length differs from HEX_RADII, it will repeat or trim as needed.
    "HEX_OMEGAS": [0.6, -0.9, 1.2, -1.5],
    "HEX_LINE_WIDTH": 6,

    # Misc
    "RNG_SEED": None,           # set to integer for reproducibility, or None for random
    "SUBSTEPS": 3,              # physics substeps per frame to reduce tunneling
}

# -------------------------------
# Utility: 2D vector helpers
# -------------------------------
def v_add(a, b): return (a[0] + b[0], a[1] + b[1])
def v_sub(a, b): return (a[0] - b[0], a[1] - b[1])
def v_mul(a, s): return (a[0] * s, a[1] * s)
def v_dot(a, b): return a[0] * b[0] + a[1] * b[1]
def v_len(a): return math.hypot(a[0], a[1])
def v_len2(a): return a[0] * a[0] + a[1] * a[1]
def v_norm(a):
    l = v_len(a)
    if l == 0:
        return (0.0, 0.0)
    return (a[0] / l, a[1] / l)
def v_perp(a):  # rotate 90 degrees CCW
    return (-a[1], a[0])

def clamp(x, lo, hi):
    return lo if x < lo else hi if x > hi else x

def cross2d(a, b):  # scalar z = ax*by - ay*bx
    return a[0] * b[1] - a[1] * b[0]

# -------------------------------
# Geometry helpers
# -------------------------------
def rotate_vec(v, angle):
    ca = math.cos(angle)
    sa = math.sin(angle)
    return (v[0] * ca - v[1] * sa, v[0] * sa + v[1] * ca)

def closest_point_on_segment(a, b, p):
    ab = v_sub(b, a)
    ab_len2 = v_len2(ab)
    if ab_len2 == 0.0:
        return a
    t = v_dot(v_sub(p, a), ab) / ab_len2
    t = clamp(t, 0.0, 1.0)
    return v_add(a, v_mul(ab, t))

# -------------------------------
# Simulation classes
# -------------------------------
class Ball:
    def __init__(self, pos, radius, mass, color):
        self.pos = pos
        self.vel = (0.0, 0.0)
        self.radius = radius
        self.mass = mass
        # moment of inertia for a solid disk (2D)
        self.inertia = 0.5 * mass * (radius * radius)
        self.omega = 0.0  # angular velocity (spin, rad/s)
        self.color = color

    def draw(self, surf):
        pygame.draw.circle(surf, self.color, (int(self.pos[0]), int(self.pos[1])), self.radius)
        # draw spin indicator (small line)
        # Tangent direction from spin
        t = (1.0, 0.0)
        # A small marker to visualize spin direction
        marker_len = self.radius * 0.8
        angle = self.omega * 0.1  # just to vary orientation visually
        t = rotate_vec(t, angle)
        p1 = (self.pos[0], self.pos[1])
        p2 = (self.pos[0] + t[0] * marker_len, self.pos[1] + t[1] * marker_len)
        pygame.draw.line(surf, (0, 0, 0), p1, p2, 2)


class HexRing:
    def __init__(self, center, radius, omega, line_width, missing_edge_index=None):
        self.center = center
        self.radius = radius  # circumradius: center to vertex
        self.omega = omega    # rad/s
        self.angle = 0.0      # current rotation
        self.line_width = line_width
        # Choose which edge is missing (0..5). None => no missing edge
        self.missing_edge_index = missing_edge_index

    def update(self, dt):
        self.angle += self.omega * dt

    def vertices(self):
        # Regular hexagon vertices (six), starting at angle offset self.angle
        verts = []
        for i in range(6):
            ang = self.angle + i * (math.pi / 3.0)
            verts.append((
                self.center[0] + self.radius * math.cos(ang),
                self.center[1] + self.radius * math.sin(ang)
            ))
        return verts

    def segments(self):
        verts = self.vertices()
        segs = []
        for i in range(6):
            j = (i + 1) % 6
            if self.missing_edge_index is not None and i == self.missing_edge_index:
                # Skip the missing edge
                continue
            segs.append((verts[i], verts[j], i))
        return segs

    def draw(self, surf, color=(220, 220, 220)):
        verts = self.vertices()
        for i in range(6):
            j = (i + 1) % 6
            if self.missing_edge_index is not None and i == self.missing_edge_index:
                continue
            pygame.draw.line(surf, color, verts[i], verts[j], self.line_width)

        # Optionally draw a faint marker for the missing edge positions
        # (draw small circles at vertices around missing gap to make the gap visually clear)
        if self.missing_edge_index is not None:
            i = self.missing_edge_index
            a = verts[i]
            b = verts[(i + 1) % 6]
            mid = ((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5)
            pygame.draw.circle(surf, (140, 140, 140), (int(mid[0]), int(mid[1])), 4)


# -------------------------------
# Collision resolution
# -------------------------------
def resolve_ball_segment(ball, seg_a, seg_b, ring_center, ring_omega, cfg, dt):
    # Find closest point on the segment to the ball center
    q = closest_point_on_segment(seg_a, seg_b, ball.pos)
    to_ball = v_sub(ball.pos, q)
    dist = v_len(to_ball)

    if dist >= ball.radius:
        return False  # no contact

    # Contact normal from wall toward ball
    if dist > 1e-8:
        n = v_mul(to_ball, 1.0 / dist)
    else:
        # Degenerate: ball center exactly on segment line; fall back to a stable normal
        seg_dir = v_sub(seg_b, seg_a)
        seg_norm = v_perp(seg_dir)
        n = v_norm(seg_norm)
        if n == (0.0, 0.0):
            n = (0.0, -1.0)

    # Position correction (simple penetration correction)
    penetration = ball.radius - dist
    if penetration > 0.0:
        # Move ball out along the normal slightly to reduce deep overlaps
        correction = v_mul(n, penetration * 0.8)
        ball.pos = v_add(ball.pos, correction)

    # Contact point on the ball surface
    r_b = v_mul(n, -ball.radius)  # vector from ball center to contact point
    # Velocity of ball at contact (includes spin)
    v_ball_contact = v_add(ball.vel, v_mul(v_perp(r_b), ball.omega))

    # Velocity of wall at contact point due to rotation: v = omega x r
    r_w = v_sub(q, ring_center)
    v_wall_contact = v_mul(v_perp(r_w), ring_omega)

    # Relative velocity (ball relative to wall)
    v_rel = v_sub(v_ball_contact, v_wall_contact)

    # Decompose into normal and tangent
    t = v_perp(n)  # a unit tangent perpendicular to n
    # ensure t is unit-length
    tlen = v_len(t)
    if tlen == 0.0:
        return True
    t = v_mul(t, 1.0 / tlen)

    v_rel_n = v_dot(v_rel, n)
    v_rel_t = v_dot(v_rel, t)

    # If separating fast and no penetration, can skip impulse
    if v_rel_n > 0.0 and penetration <= 1e-4:
        return True

    m = ball.mass
    I = ball.inertia

    # Normal impulse (infinite-mass wall)
    e = cfg["RESTITUTION"]
    # In case of resting contact after correction, don't add extra energy
    vn = min(v_rel_n, 0.0)
    Jn = -(1.0 + e) * vn / (1.0 / m)

    # Friction impulse with effective mass including rotation
    mu = cfg["FRICTION_COEFF"]
    # Effective mass along t: 1/m + (r^2)/I, with r = radius
    k_t = (1.0 / m) + ((ball.radius * ball.radius) / I)
    Jt_unc = -v_rel_t / k_t
    Jt_max = mu * abs(Jn)
    Jt = clamp(Jt_unc, -Jt_max, Jt_max)

    # Apply impulses to ball linear and angular velocities
    impulse = v_add(v_mul(n, Jn), v_mul(t, Jt))
    ball.vel = v_add(ball.vel, v_mul(impulse, 1.0 / m))
    # Angular: tau = r_b x J (scalar in 2D), Δω = tau / I
    tau = cross2d(r_b, impulse)
    ball.omega += tau / I

    return True

# Optional: ball-ball collisions (simple, elastic with friction/spin)
def resolve_ball_ball(a, b, cfg):
    delta = v_sub(b.pos, a.pos)
    dist2 = v_len2(delta)
    r = a.radius + b.radius
    if dist2 >= r * r or dist2 == 0.0:
        return False

    dist = math.sqrt(dist2)
    n = (delta[0] / dist, delta[1] / dist)
    t = v_perp(n)
    tlen = v_len(t)
    if tlen != 0.0:
        t = v_mul(t, 1.0 / tlen)

    # Separate overlapping
    penetration = r - dist
    if penetration > 0.0:
        ratio_a = b.mass / (a.mass + b.mass)
        ratio_b = a.mass / (a.mass + b.mass)
        correction = v_mul(n, penetration * 0.5)
        a.pos = v_sub(a.pos, correction)
        b.pos = v_add(b.pos, correction)

    # Relative velocity at contact points (consider spin)
    ra = v_mul(n, a.radius)  # from A center to contact toward B
    rb = v_mul(n, -b.radius) # from B center to contact toward A

    v_ac = v_add(a.vel, v_mul(v_perp(ra), a.omega))
    v_bc = v_add(b.vel, v_mul(v_perp(rb), b.omega))
    v_rel = v_sub(v_ac, v_bc)

    v_rel_n = v_dot(v_rel, n)
    v_rel_t = v_dot(v_rel, t)

    if v_rel_n > 0:
        return True

    e = cfg["RESTITUTION"]
    mA = a.mass
    mB = b.mass
    IA = a.inertia
    IB = b.inertia

    # Normal effective mass (including rotation around contact):
    # For circles contacting at radius R along n, the rotational term for normal is zero (no torque).
    k_n = (1.0 / mA) + (1.0 / mB)
    Jn = -(1.0 + e) * v_rel_n / k_n

    # Tangential effective mass (includes rotation):
    # k_t = 1/mA + 1/mB + (ra^2)/IA + (rb^2)/IB, where ra, rb are radii
    ra_len = a.radius
    rb_len = b.radius
    k_t = (1.0 / mA) + (1.0 / mB) + (ra_len * ra_len) / IA + (rb_len * rb_len) / IB
    Jt_unc = -v_rel_t / k_t
    mu = cfg["FRICTION_COEFF"]
    Jt_max = mu * abs(Jn)
    Jt = clamp(Jt_unc, -Jt_max, Jt_max)

    impulse = v_add(v_mul(n, Jn), v_mul(t, Jt))
    a.vel = v_add(a.vel, v_mul(impulse, 1.0 / mA))
    b.vel = v_sub(b.vel, v_mul(impulse, 1.0 / mB))
    # Torques
    a.omega += cross2d(ra, impulse) / IA
    b.omega += cross2d(rb, v_mul(impulse, -1.0)) / IB

    return True

# -------------------------------
# Main simulation
# -------------------------------
def main():
    cfg = CONFIG

    if cfg["RNG_SEED"] is not None:
        random.seed(cfg["RNG_SEED"])

    pygame.init()
    screen = pygame.display.set_mode((cfg["WIDTH"], cfg["HEIGHT"]))
    pygame.display.set_caption("Bouncing Balls in Rotating Hexagons")
    clock = pygame.time.Clock()

    center = (cfg["WIDTH"] // 2, cfg["HEIGHT"] // 2)

    # Prepare hexagons
    radii = cfg["HEX_RADII"][:]
    omegas = cfg["HEX_OMEGAS"][:]
    # Fit rotation speeds list length to radii length
    if len(omegas) < len(radii):
        # repeat
        times = (len(radii) + len(omegas) - 1) // len(omegas)
        omegas = (omegas * times)[:len(radii)]
    elif len(omegas) > len(radii):
        omegas = omegas[:len(radii)]

    hexes = []
    for i, R in enumerate(radii):
        missing = None if i == len(radii) - 1 else random.randint(0, 5)
        hexes.append(HexRing(center, R, omegas[i], cfg["HEX_LINE_WIDTH"], missing))

    # Balls
    colors = [
        (235, 64, 52),   # red
        (50, 168, 82),   # green
        (52, 132, 235),  # blue
        (235, 205, 52),  # yellow
        (208, 52, 235),  # purple
    ]
    balls = []
    innermost_R = radii[0]
    for i in range(cfg["NUM_BALLS"]):
        # Start near center inside innermost hex
        angle = random.random() * 2.0 * math.pi
        rad = innermost_R * 0.3
        spawn = (center[0] + rad * math.cos(angle), center[1] + rad * math.sin(angle))
        b = Ball(spawn, cfg["BALL_RADIUS"], cfg["BALL_MASS"], colors[i % len(colors)])
        # small random initial velocity
        b.vel = (random.uniform(-50, 50), random.uniform(-50, 50))
        balls.append(b)

    paused = False

    # Simple instructions text
    font = pygame.font.SysFont(None, 18)

    run = True
    while run:
        # Time
        frame_ms = clock.tick(cfg["FPS"])
        real_dt = frame_ms / 1000.0
        # Cap dt to avoid big jumps
        real_dt = min(real_dt, 1.0 / 30.0)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                run = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    run = False
                elif event.key == pygame.K_SPACE:
                    paused = not paused
                elif event.key == pygame.K_r:
                    # Randomize missing edges again (except outermost)
                    for hx in hexes[:-1]:
                        hx.missing_edge_index = random.randint(0, 5)

        # Update
        substeps = max(1, int(cfg["SUBSTEPS"]))
        dt = 0.0 if paused else (real_dt / substeps)

        for _ in range(substeps):
            if not paused:
                # Update hex rotations
                for hx in hexes:
                    hx.update(dt)

                # Integrate ball motion with forces
                for b in balls:
                    # Gravity
                    b.vel = (b.vel[0], b.vel[1] + cfg["GRAVITY"] * dt)

                    # Linear damping
                    drag = max(0.0, 1.0 - cfg["AIR_DRAG"] * dt)
                    b.vel = v_mul(b.vel, drag)

                    # Angular damping
                    b.omega *= max(0.0, 1.0 - cfg["ANGULAR_DAMPING"] * dt)

                    # Integrate position
                    b.pos = v_add(b.pos, v_mul(b.vel, dt))

                # Collide balls with hex walls
                for b in balls:
                    for hx in hexes:
                        for (a, c, idx) in hx.segments():
                            resolve_ball_segment(b, a, c, hx.center, hx.omega, cfg, dt)

                # Optional: ball-ball collisions for extra realism
                n_balls = len(balls)
                for i in range(n_balls):
                    for j in range(i + 1, n_balls):
                        resolve_ball_ball(balls[i], balls[j], cfg)

        # Draw
        screen.fill((15, 18, 22))

        # Draw hexagons
        # Outer hex brighter to emphasize boundary
        for i, hx in enumerate(hexes):
            color = (200, 200, 200) if i < len(hexes) - 1 else (255, 255, 255)
            hx.draw(screen, color)

        # Draw balls
        for b in balls:
            b.draw(screen)

        # HUD
        info_lines = [
            "SPACE: pause/resume   R: randomize gaps   ESC: quit",
            f"Gravity: {cfg['GRAVITY']}  Air drag: {cfg['AIR_DRAG']}  Spin damp: {cfg['ANGULAR_DAMPING']}",
            f"Restitution: {cfg['RESTITUTION']}  Friction: {cfg['FRICTION_COEFF']}",
            "Hex angular speeds (rad/s): " + ", ".join(f"{hx.omega:.2f}" for hx in hexes),
        ]
        y = 8
        for line in info_lines:
            surf = font.render(line, True, (220, 220, 220))
            screen.blit(surf, (10, y))
            y += 18

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
