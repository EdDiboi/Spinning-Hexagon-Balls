import pygame
import math
import random
import sys
from collections import namedtuple

# ----------------------- Adjustable parameters -----------------------
WINDOW_SIZE = (1000, 800)
BG_COLOR = (10, 10, 12)

HEX_COUNT = 4  # number of nested hexagons (innermost to outermost)
BASE_HEX_RADIUS = 70  # radius (circumradius) of the innermost hexagon
HEX_SCALE = 1.8  # factor between successive hexagon radii
HEX_MASS_DENSITY = 0.8  # mass density for hexagons (affects moment of inertia)
# initial angular speeds (radians/sec) for hexagons; if shorter than HEX_COUNT,
# remaining omegas will be filled with random values.
INITIAL_OMEGAS = [2.0, -1.5, 1.0, -0.6]

BALL_COUNT = 5
BALL_RADIUS = 10
BALL_MASS = 1.0

GRAVITY = 800.0  # px/s^2 downward
AIR_FRICTION = 0.02  # simple linear damping per second (0..1)
CONTACT_FRICTION = 0.25  # how strongly tangential component is reduced on contact (0..1)
RESTITUTION = 0.85  # elasticity of collisions (0..1)

# Visual settings
FPS = 60
HEX_LINE_WIDTH = 4
BALL_OUTLINE = 2

# Colors for balls (5)
BALL_COLORS = [
    (255, 80, 80),
    (80, 200, 120),
    (120, 170, 255),
    (255, 210, 80),
    (210, 120, 255),
]

# ---------------------------------------------------------------------

Vec2 = namedtuple('Vec2', ['x', 'y'])


def vec_add(a, b):
    return (a[0] + b[0], a[1] + b[1])


def vec_sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def vec_mul(a, s):
    return (a[0] * s, a[1] * s)


def vec_dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def vec_len(a):
    return math.hypot(a[0], a[1])


def vec_norm(a):
    l = vec_len(a)
    if l == 0:
        return (0.0, 0.0)
    return (a[0] / l, a[1] / l)


def vec_perp(a):
    return (-a[1], a[0])


def clamp(v, a, b):
    return max(a, min(b, v))


# ----------------------- Hexagon class -----------------------
class Hexagon:
    def __init__(self, center, radius, omega=0.0, missing_wall=None, mass_density=1.0):
        self.center = center
        self.radius = radius  # circumradius
        self.angle = 0.0  # rotation angle (radians)
        self.omega = omega  # angular velocity (radians/sec)
        self.missing_wall = missing_wall  # index 0..5 or None
        self.mass = mass_density * radius  # simple mass model (proportional to size)
        # Moment of inertia approximate for a ring/rigid body: ~ k * m * R^2
        self.inertia = 0.5 * self.mass * (radius * radius + 1.0)  # add small epsilon
        # small epsilon to avoid exact zero
        # For drawing colors:
        self.color = (60, 60, 60)

    def update(self, dt):
        self.angle += self.omega * dt

    def vertices(self):
        # returns list of 6 (x,y) vertices in world coords
        verts = []
        for k in range(6):
            theta = self.angle + k * math.pi * 2.0 / 6.0
            x = self.center[0] + self.radius * math.cos(theta)
            y = self.center[1] + self.radius * math.sin(theta)
            verts.append((x, y))
        return verts

    def walls(self):
        # returns list of (p1, p2, wall_index) for present walls
        verts = self.vertices()
        walls = []
        for k in range(6):
            if self.missing_wall is not None and k == self.missing_wall:
                continue
            p1 = verts[k]
            p2 = verts[(k + 1) % 6]
            walls.append((p1, p2, k))
        return walls

    def point_velocity(self, world_point):
        # velocity at a world point on hexagon due to rotation: v = omega x r
        r = (world_point[0] - self.center[0], world_point[1] - self.center[1])
        # For 2D, cross product with scalar omega: v = omega * (-r.y, r.x)
        return (-self.omega * r[1], self.omega * r[0])


# ----------------------- Ball class -----------------------
class Ball:
    def __init__(self, pos, vel, radius, mass, color):
        self.pos = pos
        self.vel = vel
        self.radius = radius
        self.mass = mass
        self.color = color

    def apply_gravity(self, g, dt):
        self.vel = (self.vel[0], self.vel[1] + g * dt)

    def apply_air_friction(self, factor, dt):
        # simple exponential-like damping per second
        damping = max(0.0, 1.0 - factor * dt)
        self.vel = (self.vel[0] * damping, self.vel[1] * damping)

    def integrate(self, dt):
        self.pos = (self.pos[0] + self.vel[0] * dt, self.pos[1] + self.vel[1] * dt)


# ----------------------- Collision utilities -----------------------
def closest_point_on_segment(a, b, p):
    # a, b, p are tuples
    ab = (b[0] - a[0], b[1] - a[1])
    ap = (p[0] - a[0], p[1] - a[1])
    ab_len2 = ab[0] * ab[0] + ab[1] * ab[1]
    if ab_len2 == 0:
        return a
    t = (ap[0] * ab[0] + ap[1] * ab[1]) / ab_len2
    t = clamp(t, 0.0, 1.0)
    return (a[0] + ab[0] * t, a[1] + ab[1] * t)


# ----------------------- Simulation setup -----------------------
def create_hexagons(center, count, base_radius, scale, initial_omegas, mass_density):
    hexes = []
    r = base_radius
    for i in range(count):
        if i < len(initial_omegas):
            omega = initial_omegas[i]
        else:
            # gentle random speeds
            omega = random.uniform(-2.0, 2.0)
        # every hex except outermost has exactly one missing wall
        if i != count - 1:
            missing = random.randrange(6)
        else:
            missing = None
        hexes.append(Hexagon(center, r, omega=omega, missing_wall=missing, mass_density=mass_density))
        r *= scale
    return hexes


def random_ball_position_in_hex(center, hex_radius, ball_radius):
    # To guarantee being inside hexagon, sample inside inscribed circle radius (inradius)
    # inradius for regular hexagon is R * cos(pi/6) = R * sqrt(3)/2
    inradius = hex_radius * (math.sqrt(3) / 2.0) - ball_radius - 1.0
    if inradius < 1.0:
        inradius = max(1.0, hex_radius * 0.4)
    r = random.random() ** 0.5 * inradius
    theta = random.uniform(0, 2 * math.pi)
    return (center[0] + r * math.cos(theta), center[1] + r * math.sin(theta))


# ----------------------- Main program -----------------------
def main():
    pygame.init()
    screen = pygame.display.set_mode(WINDOW_SIZE)
    pygame.display.set_caption("Nested Rotating Hexagons - Balls & Angular Momentum")
    clock = pygame.time.Clock()

    center = (WINDOW_SIZE[0] / 2, WINDOW_SIZE[1] / 2)

    # Create hexagons
    hexes = create_hexagons(center, HEX_COUNT, BASE_HEX_RADIUS, HEX_SCALE, INITIAL_OMEGAS, HEX_MASS_DENSITY)

    # Create balls initially inside innermost hexagon
    balls = []
    innermost = hexes[0]
    for i in range(BALL_COUNT):
        pos = random_ball_position_in_hex(center, innermost.radius, BALL_RADIUS)
        # give some small random initial velocity
        vel = (random.uniform(-40, 40), random.uniform(-10, 20))
        color = BALL_COLORS[i % len(BALL_COLORS)]
        balls.append(Ball(pos, vel, BALL_RADIUS, BALL_MASS, color))

    paused = False
    running = True

    font = pygame.font.SysFont(None, 20)

    while running:
        dt = clock.tick(FPS) / 1000.0
        if dt <= 0:
            continue

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    paused = not paused
                elif event.key == pygame.K_r:
                    # reset hexagon missing walls randomly (except outermost)
                    for i, h in enumerate(hexes):
                        if i != len(hexes) - 1:
                            h.missing_wall = random.randrange(6)
                elif event.key == pygame.K_ESCAPE:
                    running = False

        if paused:
            # allow drawing but no physics update
            pass
        else:
            # update hexagons rotation
            for h in hexes:
                h.update(dt)

            # physics for balls
            for b in balls:
                # integration: apply gravity and friction
                b.apply_gravity(GRAVITY, dt)
                b.apply_air_friction(AIR_FRICTION, dt)
                b.integrate(dt)

                # collisions with hexagon walls
                for h in hexes:
                    for (p1, p2, idx) in h.walls():
                        # find closest point from ball center to segment
                        closest = closest_point_on_segment(p1, p2, b.pos)
                        diff = vec_sub(b.pos, closest)
                        dist = vec_len(diff)
                        penetration = b.radius - dist
                        if penetration > 0:
                            # normal from wall to ball
                            if dist == 0:
                                # arbitrary normal if exactly on wall point
                                normal = (0.0, -1.0)
                            else:
                                normal = (diff[0] / dist, diff[1] / dist)

                            # positional correction (nudge ball out)
                            # move ball out along normal by penetration + small epsilon
                            eps = 0.01
                            b.pos = (b.pos[0] + normal[0] * (penetration + eps),
                                     b.pos[1] + normal[1] * (penetration + eps))

                            # compute relative velocity at contact
                            wall_vel = h.point_velocity(closest)
                            rel_v = vec_sub(b.vel, wall_vel)

                            vel_normal = vec_dot(rel_v, normal)
                            # Only respond if ball is moving into the wall (towards the wall)
                            if vel_normal < 0:
                                # normal impulse component (perfect instantaneous)
                                delta_vn = -(1.0 + RESTITUTION) * vel_normal
                                jn = b.mass * delta_vn
                                jn_vec = (normal[0] * jn, normal[1] * jn)

                                # tangential (sliding) friction impulse
                                tangent = vec_perp(normal)
                                rel_tangent = vec_dot(rel_v, tangent)
                                # attempt to reduce tangential relative velocity by CONTACT_FRICTION fraction
                                delta_vt = -rel_tangent * CONTACT_FRICTION
                                jt = b.mass * delta_vt
                                jt_vec = (tangent[0] * jt, tangent[1] * jt)

                                # total impulse on ball
                                Jx = jn_vec[0] + jt_vec[0]
                                Jy = jn_vec[1] + jt_vec[1]
                                # apply impulse to ball velocity
                                b.vel = (b.vel[0] + Jx / b.mass, b.vel[1] + Jy / b.mass)

                                # compute torque on hexagon: torque = r x (-J)
                                r = vec_sub(closest, h.center)  # lever arm from center to contact
                                # cross product (scalar z) r x F
                                # Force on hexagon is -J (equal and opposite)
                                torque = r[0] * (-Jy) - r[1] * (-Jx)
                                # angular impulse changes angular velocity: delta_omega = torque / inertia
                                if h.inertia != 0:
                                    h.omega += torque / h.inertia

                # collisions between balls (optional): simple pairwise repulsion and bounce
            # ball-ball collisions (simple resolve)
            for i in range(len(balls)):
                for j in range(i + 1, len(balls)):
                    a = balls[i]
                    b = balls[j]
                    d = vec_sub(b.pos, a.pos)
                    dist = vec_len(d)
                    min_dist = a.radius + b.radius
                    if dist < 1e-6:
                        # jitter separation
                        dist = min_dist
                        d = (random.uniform(-1, 1), random.uniform(-1, 1))
                    if dist < min_dist:
                        # move apart proportionally
                        overlap = min_dist - dist
                        n = (d[0] / dist, d[1] / dist)
                        total_mass = a.mass + b.mass
                        a.pos = (a.pos[0] - n[0] * overlap * (b.mass / total_mass),
                                 a.pos[1] - n[1] * overlap * (b.mass / total_mass))
                        b.pos = (b.pos[0] + n[0] * overlap * (a.mass / total_mass),
                                 b.pos[1] + n[1] * overlap * (a.mass / total_mass))

                        # relative velocity along normal
                        rv = (b.vel[0] - a.vel[0], b.vel[1] - a.vel[1])
                        vel_along_normal = vec_dot(rv, n)
                        if vel_along_normal > 0:
                            continue  # moving apart

                        # coefficient (use restitution)
                        e = RESTITUTION
                        j = -(1 + e) * vel_along_normal
                        j /= (1 / a.mass + 1 / b.mass)
                        impulse = (j * n[0], j * n[1])
                        a.vel = (a.vel[0] - impulse[0] / a.mass, a.vel[1] - impulse[1] / a.mass)
                        b.vel = (b.vel[0] + impulse[0] / b.mass, b.vel[1] + impulse[1] / b.mass)

        # ----------------------- Drawing -----------------------
        screen.fill(BG_COLOR)

        # draw hexagon walls (from outermost to innermost for nicer overlay)
        for h in reversed(hexes):
            verts = h.vertices()
            # draw full polygon faintly
            pygame.draw.polygon(screen, (30, 30, 30), verts, 0)
            # draw walls individually so we can omit missing wall visually
            for (p1, p2, idx) in h.walls():
                # thicker brighter wall color
                pygame.draw.line(screen, (180, 180, 180), p1, p2, HEX_LINE_WIDTH)

            # optionally mark missing wall index
            if h.missing_wall is not None:
                # draw a small gap indicator (draw arc or an overlay circle to show missing)
                # we skip drawing that wall already, so nothing needed

                # draw center marker small
                pass

        # draw balls
        for b in balls:
            pygame.draw.circle(screen, b.color, (int(b.pos[0]), int(b.pos[1])), b.radius)
            pygame.draw.circle(screen, (0, 0, 0), (int(b.pos[0]), int(b.pos[1])), b.radius, BALL_OUTLINE)

        # draw some debug info
        info_lines = [
            f"Press SPACE to pause. R to randomize holes. ESC to quit.",
            f"Gravity: {GRAVITY:.1f} px/s^2   Air friction: {AIR_FRICTION:.3f}   Contact friction: {CONTACT_FRICTION:.3f}",
            f"Restitution: {RESTITUTION:.2f}   Hexes: {HEX_COUNT}   Balls: {len(balls)}",
        ]
        y = 8
        for line in info_lines:
            surf = font.render(line, True, (220, 220, 220))
            screen.blit(surf, (8, y))
            y += 18

        # optionally show hex omegas
        y += 6
        for idx, h in enumerate(hexes):
            s = f"Hex {idx} omega: {h.omega:.3f} rad/s   missing: {h.missing_wall}"
            surf = font.render(s, True, (180, 180, 180))
            screen.blit(surf, (8, y))
            y += 16

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
