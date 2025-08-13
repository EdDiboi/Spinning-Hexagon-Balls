# hex_bounce.py
# Visual simulation of 5 colored balls bouncing within nested,
# rotating hexagons with one missing wall per inner hexagon.
#
# Requires: pygame
# Do not use numpy.

import sys
import math
import random
import pygame

Vec2 = pygame.math.Vector2


# ----------------------------
# CONFIGURABLE PARAMETERS
# ----------------------------
SCREEN_SIZE = (1000, 800)
FPS = 60

# Physics parameters (adjustable)
GRAVITY = 700.0        # pixels / s^2 (positive downward)
WALL_FRICTION = 0.35   # Coulomb friction coefficient mu (0..1)
AIR_DAMPING = 0.015    # air drag applied per second (velocity decay)
SPIN_DAMPING = 0.5     # angular damping per second for spins
REST_COEFF_WALL = 0.55 # restitution against walls (0..1)
REST_COEFF_BALL = 0.85 # restitution for ball-ball collisions

# Hexagon layout
NUM_HEX = 4                # number of nested hexagons (innermost index 0)
BASE_HEX_RADIUS = 70       # radius (vertex distance) of innermost hexagon
HEX_SCALE = 2.0            # radius multiplier per ring (outer rings bigger)
HEX_LINE_WIDTH = 6         # visual thickness of hexagon walls

# rotation speeds in radians/sec for each hexagon (length NUM_HEX).
# Provide default list; if shorter, it will be extended/scaled.
ROTATION_SPEEDS = [1.0, -0.8, 1.4, -0.6]

# Ball parameters
BALL_COUNT = 5
BALL_RADIUS = 14
BALL_MASS = 1.2           # mass per ball (kg arbitrary units)
BALL_COLORS = [
    (220, 50, 47),  # red
    (22, 160, 133), # teal
    (52, 152, 219), # blue
    (142, 68, 173), # purple
    (243, 156, 18)  # orange
]

# Interaction tuning
MAX_VELOCITY = 2000.0
MIN_DT = 1.0 / 240.0      # for stability in extreme slowdowns


# ----------------------------
# Utility / Math helpers
# ----------------------------
def perp(v):
    return Vec2(-v.y, v.x)


def clamp(x, a, b):
    return max(a, min(b, x))


def cross2(a, b):
    # 2D scalar cross product (z-component)
    return a.x * b.y - a.y * b.x


def closest_point_on_segment(p, a, b):
    ab = b - a
    denom = ab.length_squared()
    if denom == 0:
        return a
    t = (p - a).dot(ab) / denom
    t = clamp(t, 0.0, 1.0)
    return a + ab * t


# ----------------------------
# Hexagon class
# ----------------------------
class Hexagon:
    def __init__(self, center, radius, ang_speed=0.0, missing_edge=None):
        self.center = Vec2(center)
        self.radius = radius
        self.ang = 0.0
        self.ang_speed = ang_speed
        # missing_edge index 0..5 or None (for outermost)
        self.missing_edge = missing_edge

    def update(self, dt):
        self.ang += self.ang_speed * dt

    def vertices(self):
        vs = []
        for k in range(6):
            a = self.ang + k * math.pi / 3.0
            vs.append(self.center + Vec2(math.cos(a), math.sin(a)) * self.radius)
        return vs

    def edges(self):
        vs = self.vertices()
        edges = []
        for i in range(6):
            a = vs[i]
            b = vs[(i + 1) % 6]
            edges.append((a, b, i))
        return edges

    def draw(self, surf, color=(200, 200, 200)):
        vs = [v for v in self.vertices()]
        # draw each edge individually so we can skip missing edge
        for i in range(6):
            if self.missing_edge is not None and i == self.missing_edge:
                continue
            p1 = vs[i]
            p2 = vs[(i + 1) % 6]
            pygame.draw.line(surf, color, p1, p2, HEX_LINE_WIDTH)


# ----------------------------
# Ball class
# ----------------------------
class Ball:
    def __init__(self, pos, vel, radius, mass, color):
        self.pos = Vec2(pos)
        self.vel = Vec2(vel)
        self.radius = radius
        self.mass = mass
        self.color = color
        # angular spin about center (rad/s), positive = CCW
        self.omega = 0.0
        # moment of inertia for 2D solid disk: I = 1/2 m r^2
        self.I = 0.5 * self.mass * (self.radius ** 2)
        # rotation marker angle for rendering
        self.spin_angle = 0.0

    def apply_gravity(self, g, dt):
        self.vel.y += g * dt

    def apply_air_damping(self, dt):
        # simple exponential-ish damping
        factor = 1.0 - AIR_DAMPING * dt
        if factor < 0.0:
            factor = 0.0
        self.vel *= factor
        self.omega *= max(0.0, 1.0 - SPIN_DAMPING * dt)

    def integrate(self, dt):
        self.pos += self.vel * dt
        # clamp maximal speeds for stability
        if self.vel.length_squared() > MAX_VELOCITY ** 2:
            self.vel = self.vel.normalize() * MAX_VELOCITY
        self.spin_angle += self.omega * dt

    def draw(self, surf):
        pygame.draw.circle(surf, self.color, self.pos, int(self.radius))
        # draw a small rotation marker so spin is visible
        marker_len = self.radius * 0.9
        ang = self.spin_angle
        a = Vec2(math.cos(ang), math.sin(ang)) * marker_len
        p2 = self.pos + a
        pygame.draw.line(surf, (20, 20, 20), self.pos, p2, 2)


# ----------------------------
# Collision resolution
# ----------------------------
def resolve_ball_vs_wall(ball, hexagon, edge_a, edge_b, e_wall, mu):
    """
    Resolve collision between a single ball and one hexagon edge
    (edge from edge_a to edge_b). Accounts for the wall's rotation
    by computing wall-point velocity v_w = omega x r. Uses Coulomb
    friction limited by mu * J_n and updates ball vel and omega.
    """
    # closest point on segment
    Q = closest_point_on_segment(ball.pos, edge_a, edge_b)
    cp = ball.pos - Q
    dist = cp.length()
    # penetration threshold
    if dist >= ball.radius + 0.0005:
        return
    # compute contact normal n from wall toward ball
    if dist > 1e-6:
        n = cp / dist
    else:
        # degenerate case: ball center exactly on edge. Use radial outward.
        mid = (edge_a + edge_b) * 0.5
        n_dir = (Q - hexagon.center)
        if n_dir.length_squared() < 1e-6:
            n = Vec2(0.0, -1.0)
        else:
            n = n_dir.normalize()
    # push ball out to avoid penetration
    push = ball.radius - dist + 0.001
    ball.pos += n * push
    # contact point relative to hex center for wall velocity
    r_cw = Q - hexagon.center
    # wall-point velocity v_w = omega x r = omega * perp(r)
    v_wall = perp(r_cw) * hexagon.ang_speed
    # relative velocity at contact: v_ball - v_wall
    v_rel = ball.vel - v_wall
    v_rel_n = v_rel.dot(n)
    # compute normal impulse if approaching
    if v_rel_n < 0.0:
        J_n = ball.mass * (-(1.0 + e_wall) * v_rel_n)
        # tangential relative velocity
        v_rel_t = v_rel - v_rel_n * n
        vt_mag = v_rel_t.length()
        if vt_mag > 1e-8:
            t_dir = v_rel_t / vt_mag
        else:
            # arbitrary tangent (perp of normal)
            t_dir = perp(n)
            vt_mag = 0.0
        # maximum friction impulse (Coulomb)
        J_t_max = mu * J_n
        # impulse required to remove tangential rel vel
        J_t_req = ball.mass * vt_mag
        if J_t_req <= J_t_max and vt_mag > 1e-8:
            J_t = J_t_req
        else:
            J_t = min(J_t_max, J_t_req)
        # build impulse vectors
        Jn_vec = J_n * n
        Jt_vec = -J_t * t_dir  # opposes tangential rel velocity
        # apply impulses to ball (wall is kinematic/infinite mass)
        ball.vel += (Jn_vec + Jt_vec) / ball.mass
        # torque from tangential impulse: tau = r_contact x Jt_vec
        r_cb = Q - ball.pos  # from ball center to contact point
        torque = cross2(r_cb, Jt_vec)
        # update angular velocity
        if abs(ball.I) > 1e-9:
            ball.omega += torque / ball.I
    else:
        # not approaching fast; still ensure no penetration by
        # removing any component pushing into the wall.
        v_ball_n = ball.vel.dot(n)
        if v_ball_n < 0.0:
            ball.vel -= n * v_ball_n * 0.9


def resolve_ball_vs_ball(a, b, e_ball):
    d = b.pos - a.pos
    dist = d.length()
    min_dist = a.radius + b.radius
    if dist <= 1e-8:
        # jitter them apart a bit
        ang = random.random() * 2.0 * math.pi
        d = Vec2(math.cos(ang), math.sin(ang))
        dist = 0.01
    if dist < min_dist:
        n = d / dist
        # separate proportionally to mass
        overlap = min_dist - dist + 0.0005
        inv_m1 = 1.0 / a.mass
        inv_m2 = 1.0 / b.mass
        total_inv = inv_m1 + inv_m2
        a.pos -= n * (overlap * (inv_m1 / total_inv))
        b.pos += n * (overlap * (inv_m2 / total_inv))
        # relative velocity
        v_rel = a.vel - b.vel
        v_rel_n = v_rel.dot(n)
        if v_rel_n > 0:
            return
        # compute impulse scalar
        J = -(1.0 + e_ball) * v_rel_n / (inv_m1 + inv_m2)
        impulse = J * n
        a.vel += impulse * inv_m1
        b.vel -= impulse * inv_m2
        # simple tangential friction/exchange of spin (small)
        # compute tangential relative speed
        v_rel_t = v_rel - v_rel_n * n
        vt = v_rel_t.length()
        if vt > 1e-6:
            t_dir = v_rel_t / vt
            mu_contact = 0.12
            Jt_max = mu_contact * J
            Jt_req = (a.mass * b.mass) / (a.mass + b.mass) * vt
            Jt = min(Jt_max, Jt_req)
            Jt_vec = -Jt * t_dir
            a.vel += Jt_vec / a.mass
            b.vel -= Jt_vec / b.mass
            # torque to spins
            ra = -n * a.radius
            rb = n * b.radius
            torque_a = cross2(ra, Jt_vec)
            torque_b = cross2(rb, -Jt_vec)
            if abs(a.I) > 1e-9:
                a.omega += torque_a / a.I
            if abs(b.I) > 1e-9:
                b.omega += torque_b / b.I


# ----------------------------
# Simulation setup
# ----------------------------
def make_hexagons(center, num_hex, base_radius, scale, rotation_speeds):
    hexes = []
    # generate radii for rings: innermost first
    radii = [base_radius * (scale ** i) for i in range(num_hex)]
    # ensure rotation_speeds list fits
    speeds = list(rotation_speeds)
    if len(speeds) < num_hex:
        # repeat or flip signs to fill
        for i in range(num_hex - len(speeds)):
            speeds.append(((-1) ** i) * 0.7 * (i + 1) * 0.3)
    # pick missing wall indices for all except outermost
    missing = [random.randrange(6) for _ in range(num_hex - 1)]
    missing.append(None)
    for i in range(num_hex):
        h = Hexagon(center, radii[i], ang_speed=speeds[i],
                    missing_edge=missing[i])
        hexes.append(h)
    return hexes


def spawn_balls_inside_hex(center, R_inner, ball_count, ball_radius,
                           ball_mass, colors):
    # largest inscribed circle radius (apothem) of a regular hexagon:
    # apothem = R * cos(pi / 6)
    apothem = R_inner * math.cos(math.pi / 6.0)
    spawn_r = max(0.0, apothem - ball_radius - 4.0)
    balls = []
    for i in range(ball_count):
        # uniform sampling inside circle
        while True:
            ang = random.random() * 2.0 * math.pi
            r = math.sqrt(random.random()) * spawn_r
            pos = Vec2(math.cos(ang), math.sin(ang)) * r + center
            # ensure not overlapping existing balls
            ok = True
            for b in balls:
                if (b.pos - pos).length() < (2 * ball_radius + 2.0):
                    ok = False
                    break
            if ok:
                break
        # initial small random velocity
        vel = Vec2(random.uniform(-60, 60), random.uniform(-40, 60))
        color = colors[i % len(colors)]
        balls.append(Ball(pos, vel, ball_radius, ball_mass, color))
    return balls


# ----------------------------
# Main loop
# ----------------------------
def main():
    pygame.init()
    screen = pygame.display.set_mode(SCREEN_SIZE)
    pygame.display.set_caption("Nested Rotating Hexagons — Bouncing Balls")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("Arial", 16)

    center = Vec2(SCREEN_SIZE[0] / 2.0, SCREEN_SIZE[1] / 2.0)
    # build hexagons
    hexes = make_hexagons(center, NUM_HEX, BASE_HEX_RADIUS, HEX_SCALE,
                          ROTATION_SPEEDS)
    # spawn balls inside innermost hex
    balls = spawn_balls_inside_hex(center, hexes[0].radius, BALL_COUNT,
                                   BALL_RADIUS, BALL_MASS, BALL_COLORS)

    # runtime-control variables
    gravity = GRAVITY
    mu = WALL_FRICTION
    running = True
    paused = False
    show_debug = True

    while running:
        dt = clock.tick(FPS) / 1000.0
        if dt <= 0.0:
            continue
        # clamp dt for stability
        if dt > 0.05:
            dt = 0.05
        # event handling
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_ESCAPE:
                    running = False
                elif ev.key == pygame.K_SPACE:
                    # randomize rotation speeds
                    for h in hexes:
                        if h.ang_speed == 0.0:
                            h.ang_speed = random.uniform(-1.6, 1.6)
                        else:
                            h.ang_speed = random.uniform(-1.6, 1.6)
                elif ev.key == pygame.K_p:
                    paused = not paused
                elif ev.key == pygame.K_r:
                    # reset balls
                    balls = spawn_balls_inside_hex(center, hexes[0].radius,
                                                   BALL_COUNT, BALL_RADIUS,
                                                   BALL_MASS, BALL_COLORS)
                elif ev.key == pygame.K_d:
                    show_debug = not show_debug
                elif ev.key == pygame.K_UP:
                    gravity += 40.0
                elif ev.key == pygame.K_DOWN:
                    gravity = max(0.0, gravity - 40.0)
                elif ev.key == pygame.K_RIGHT:
                    mu = clamp(mu + 0.03, 0.0, 1.0)
                elif ev.key == pygame.K_LEFT:
                    mu = clamp(mu - 0.03, 0.0, 1.0)

        if paused:
            # still draw but don't simulate motion
            screen.fill((18, 18, 20))
            for h in hexes:
                h.draw(screen)
            for b in balls:
                b.draw(screen)
            text = font.render("Paused — press P to resume", True, (240, 240, 240))
            screen.blit(text, (10, 10))
            pygame.display.flip()
            continue

        # update hexagon rotations
        for h in hexes:
            h.update(dt)

        # physics update for each ball
        for b in balls:
            b.apply_gravity(gravity, dt)
            b.apply_air_damping(dt)
            b.integrate(dt)

        # collisions: ball vs hex edges
        for b in balls:
            for h in hexes:
                for (p1, p2, idx) in h.edges():
                    if h.missing_edge is not None and idx == h.missing_edge:
                        continue
                    resolve_ball_vs_wall(b, h, p1, p2, REST_COEFF_WALL, mu)

        # collisions: ball vs ball
        for i in range(len(balls)):
            for j in range(i + 1, len(balls)):
                resolve_ball_vs_ball(balls[i], balls[j], REST_COEFF_BALL)

        # draw
        screen.fill((12, 12, 20))
        # draw hexagons back-to-front (outermost last)
        for h in hexes:
            h.draw(screen, color=(220, 220, 220))
        # draw balls
        for b in balls:
            b.draw(screen)

        # overlay parameters & instructions
        if show_debug:
            lines = [
                f"Gravity: {gravity:.1f} px/s^2 (UP/DOWN)",
                f"Wall friction (mu): {mu:.2f} (LEFT/RIGHT)",
                "Space: randomize rotation speeds",
                "R: reset balls, P: pause, D: toggle debug",
                "Esc: quit"
            ]
            y = 8
            for L in lines:
                surf = font.render(L, True, (230, 230, 230))
                screen.blit(surf, (8, y))
                y += 18

            # show each hex's speed and missing edge
            y += 8
            for idx, h in enumerate(hexes):
                s = f"Hex {idx}: radius {h.radius:.0f}, " \
                    f"omega {h.ang_speed:+.2f} rad/s, " \
                    f"missing {h.missing_edge}"
                surf = font.render(s, True, (200, 200, 200))
                screen.blit(surf, (8, y))
                y += 18

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()