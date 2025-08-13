import math
import random
import sys
import pygame

# ==============================
# Adjustable parameters
# ==============================
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 800
FPS = 120

# Physics parameters
GRAVITY = 600.0          # px/s^2
AIR_FRICTION = 0.02      # proportional velocity damping per second (0..1)
WALL_RESTITUTION = 0.88  # normal bounce coefficient
TANGENTIAL_DAMPING = 0.15  # tangential velocity reduction fraction on collision (0..1)
WALL_ANGULAR_COUPLING = 0.35  # fraction of wall tangential speed imparted to ball on collision

# Ball parameters
NUM_BALLS = 5
BALL_RADIUS = 10
BALL_COLORS = [(240, 80, 80), (80, 180, 255), (120, 230, 120), (245, 200, 80), (200, 120, 240)]
BALL_DENSITY = 1.0  # for rough angular coupling scaling (not used for mass since balls equal mass)

# Hexagon configuration
NUM_HEX = 4  # number of nested hexagons including outermost
HEX_MIN_RADIUS = 120
HEX_STEP = 80  # radial difference between consecutive hexagons
HEX_LINE_WIDTH = 5

# Rotation speeds in degrees per second for each hexagon (outer to inner).
# If None, randomize in range.
ROT_SPEEDS_DEG = None
ROT_SPEED_MIN = -45.0
ROT_SPEED_MAX = 90.0

# Start in innermost hex
INITIAL_SPEED_RANGE = 120.0  # initial random velocity magnitude

# Colors
BG_COLOR = (15, 15, 22)
HEX_COLOR = (210, 210, 230)
MISSING_WALL_COLOR = (120, 120, 150)

# ==============================
# Geometry utilities
# ==============================

def clamp(x, a, b):
    return a if x < a else b if x > b else x

def dot(a, b):
    return a[0]*b[0] + a[1]*b[1]

def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])

def add(a, b):
    return (a[0] + b[0], a[1] + b[1])

def mul(a, s):
    return (a[0]*s, a[1]*s)

def length(v):
    return math.hypot(v[0], v[1])

def normalize(v):
    l = length(v)
    if l == 0:
        return (0.0, 0.0)
    return (v[0]/l, v[1]/l)

def perp(v):
    return (-v[1], v[0])

def lerp(a, b, t):
    return a + (b - a)*t

def rotate_point(p, ang):
    ca = math.cos(ang)
    sa = math.sin(ang)
    return (p[0]*ca - p[1]*sa, p[0]*sa + p[1]*ca)

def closest_point_on_segment(a, b, p):
    ab = sub(b, a)
    ab_len2 = dot(ab, ab)
    if ab_len2 == 0:
        return a
    t = dot(sub(p, a), ab) / ab_len2
    t = clamp(t, 0.0, 1.0)
    return add(a, mul(ab, t)), t

# ==============================
# Hexagon data structure
# ==============================

class RotatingHexagon:
    def __init__(self, center, radius, angle, ang_vel, lw, is_outer, color=HEX_COLOR):
        self.cx, self.cy = center
        self.radius = radius
        self.angle = angle  # radians
        self.ang_vel = ang_vel  # radians per second
        self.line_width = lw
        self.color = color
        self.is_outer = is_outer

        # Precompute local vertices (unrotated unit layout)
        self.local_verts = []
        for i in range(6):
            th = math.radians(60*i - 30)  # flat-top hexagon (two horizontal edges)
            self.local_verts.append((radius*math.cos(th), radius*math.sin(th)))

        # pick missing wall index for inner hexagons
        self.missing_edge = None
        if not is_outer:
            self.missing_edge = random.randrange(6)

        # world vertices cache
        self.world_verts = []
        self.edges = []  # tuples (p0, p1, edge_index)

        self.update_world()

    def update(self, dt):
        self.angle += self.ang_vel * dt
        self.update_world()

    def update_world(self):
        self.world_verts = []
        ca = math.cos(self.angle)
        sa = math.sin(self.angle)
        for vx, vy in self.local_verts:
            x = self.cx + ca*vx - sa*vy
            y = self.cy + sa*vx + ca*vy
            self.world_verts.append((x, y))
        # edges in order (i -> i+1)
        self.edges = []
        for i in range(6):
            if (self.missing_edge is not None) and (i == self.missing_edge):
                continue
            a = self.world_verts[i]
            b = self.world_verts[(i+1) % 6]
            self.edges.append((a, b, i))

    def draw(self, surf):
        # draw all edges except missing; use a slightly different tint for the gap
        for i in range(6):
            a = self.world_verts[i]
            b = self.world_verts[(i+1) % 6]
            color = self.color
            if (self.missing_edge is not None) and (i == self.missing_edge):
                # draw faint indicator of gap endpoints
                pygame.draw.circle(surf, MISSING_WALL_COLOR, (int(a[0]), int(a[1])), 3)
                pygame.draw.circle(surf, MISSING_WALL_COLOR, (int(b[0]), int(b[1])), 3)
                continue
            pygame.draw.line(surf, color, a, b, self.line_width)

    def edge_normal_and_tangent(self, a, b):
        # For a boundary wall, the inward normal should point toward center
        e = sub(b, a)
        t = normalize(e)
        n1 = perp(t)              # left normal of edge direction
        n2 = mul(n1, -1)          # right normal
        # choose normal that points roughly toward center
        mid = ((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5)
        to_center = normalize((self.cx - mid[0], self.cy - mid[1]))
        if dot(n1, to_center) > dot(n2, to_center):
            n = n1
        else:
            n = n2
        return n, t

    def point_allowed_through_gap(self, p, radius):
        # Check if point is crossing near the missing edge area; return True always,
        # but this method can be used to tweak gap leniency (we rely on missing edge absence).
        return True

# ==============================
# Ball data structure
# ==============================

class Ball:
    def __init__(self, pos, vel, radius, color):
        self.x, self.y = pos
        self.vx, self.vy = vel
        self.radius = radius
        self.color = color

    def integrate(self, dt):
        # gravity
        self.vy += GRAVITY * dt

        # air friction (simple exponential-like damping)
        if AIR_FRICTION > 0:
            fr = max(0.0, 1.0 - AIR_FRICTION * dt)
            self.vx *= fr
            self.vy *= fr

        # integrate position
        self.x += self.vx * dt
        self.y += self.vy * dt

    def draw(self, surf):
        pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), self.radius)

# ==============================
# Collision handling
# ==============================

def collide_ball_with_edge(ball, hexagon, a, b, edge_index, dt):
    # Continuous collision-ish: consider current position; if overlapping with wall segment, resolve
    # Compute closest point on segment to ball center
    p = (ball.x, ball.y)
    cp, t = closest_point_on_segment(a, b, p)
    n, tdir = hexagon.edge_normal_and_tangent(a, b)

    # Signed distance from wall line along inward normal (positive inside)
    rel = sub(p, cp)
    dist = dot(rel, n)

    # If ball radius penetrates the wall (dist < radius), resolve
    overlap = ball.radius - dist
    if overlap > 0:
        # Ensure we are dealing with the "inside" side; if outside (dist negative), still push inward.
        # Project velocity into normal/tangent
        vn = dot((ball.vx, ball.vy), n)
        vt = dot((ball.vx, ball.vy), tdir)

        # Wall tangential velocity due to rotation at the contact point
        # For a rigidly rotating polygon, point velocity omega x r; magnitude = omega * r_perp
        # We approximate using angular velocity and vector from center to contact point.
        r_vec = (cp[0] - hexagon.cx, cp[1] - hexagon.cy)
        # 2D omega cross r = (-omega * r_y, omega * r_x)
        w = hexagon.ang_vel
        wall_v = (-w * r_vec[1], w * r_vec[0])
        wall_vt = dot(wall_v, tdir)  # tangential component

        # Reflect normal component with restitution relative to wall motion normal (wall normal speed ~ 0 for rigid wall)
        # We consider wall to have zero normal velocity (rotation mostly tangential), so reflect vn.
        # If moving outward (vn > 0), skip normal response (already separating)
        if vn < 0:
            vn_after = -vn * WALL_RESTITUTION
        else:
            vn_after = vn  # separating

        # Tangential: apply friction/damping and couple with wall tangential speed
        vt_rel = vt - wall_vt
        vt_after = vt_rel * (1.0 - TANGENTIAL_DAMPING) + wall_vt * WALL_ANGULAR_COUPLING

        # Recombine
        new_v = add(mul(n, vn_after), mul(tdir, vt_after))
        ball.vx, ball.vy = new_v

        # Positional correction: push ball out along normal to avoid sticking, include a small slop
        slop = 0.5
        correction = (overlap + slop)
        ball.x += n[0] * correction
        ball.y += n[1] * correction

        return True
    return False

# ==============================
# Simulation setup
# ==============================

def create_hexagons():
    center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
    hexes = []
    radii = [HEX_MIN_RADIUS + i*HEX_STEP for i in range(NUM_HEX)][::-1]  # outer to inner decreasing? We want outer largest
    # Ensure outermost is largest; build from outer to inner
    radii = list(reversed(radii))  # innermost to outermost
    # Actually produce outermost to innermost:
    radii = [HEX_MIN_RADIUS + (NUM_HEX-1 - i)*HEX_STEP for i in range(NUM_HEX)]  # i=0 outermost

    if ROT_SPEEDS_DEG is None:
        rot_speeds = [math.radians(random.uniform(ROT_SPEED_MIN, ROT_SPEED_MAX)) for _ in range(NUM_HEX)]
    else:
        rot_speeds = [math.radians(s) for s in ROT_SPEEDS_DEG]
        if len(rot_speeds) != NUM_HEX:
            raise ValueError("ROT_SPEEDS_DEG length must equal NUM_HEX")

    for i in range(NUM_HEX):
        r = radii[i]
        ang0 = random.uniform(0, math.tau)
        is_outer = (i == 0)
        hexes.append(RotatingHexagon(center, r, ang0, rot_speeds[i], HEX_LINE_WIDTH, is_outer))
    return hexes

def reset_balls(hexes):
    # Start balls within innermost hexagon: pick a small radius area inside it
    inner = hexes[-1]
    # approximate as circle of radius inner.radius * cos(30 deg) to ensure inside
    safe_r = inner.radius * 0.7
    balls = []
    for i in range(NUM_BALLS):
        ang = random.uniform(0, math.tau)
        r = random.uniform(0, safe_r - BALL_RADIUS*2)
        x = inner.cx + r * math.cos(ang)
        y = inner.cy + r * math.sin(ang)
        spd = random.uniform(0, INITIAL_SPEED_RANGE)
        dir_ang = random.uniform(0, math.tau)
        vx = spd * math.cos(dir_ang)
        vy = spd * math.sin(dir_ang)
        color = BALL_COLORS[i % len(BALL_COLORS)]
        balls.append(Ball((x, y), (vx, vy), BALL_RADIUS, color))
    return balls

# ==============================
# Main loop
# ==============================

def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Nested Rotating Hexagons - Bouncing Balls")
    clock = pygame.time.Clock()

    hexes = create_hexagons()
    balls = reset_balls(hexes)

    paused = False
    running = True

    # Substeps for more accurate collisions when FPS is low
    MAX_DT = 1.0 / 60.0
    while running:
        dt = clock.tick(FPS) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_SPACE:
                    paused = not paused
                elif event.key == pygame.K_r:
                    # re-randomize missing walls and reset balls
                    hexes = create_hexagons()
                    balls = reset_balls(hexes)

        if paused:
            # draw only
            screen.fill(BG_COLOR)
            for h in hexes:
                h.draw(screen)
            for b in balls:
                b.draw(screen)
            pygame.display.flip()
            continue

        # Fixed sub-steps
        accumulator = dt
        while accumulator > 0.0:
            step = min(accumulator, MAX_DT)
            accumulator -= step

            # update hexagon rotations
            for h in hexes:
                h.update(step)

            # integrate balls
            for b in balls:
                b.integrate(step)

            # collisions with all hex edges (outer to inner)
            # We process from outermost inward so that if ball penetrates outer, it gets corrected first.
            for h in hexes:
                for (a, b_edge, ei) in h.edges:
                    # simple radius dilation: treat wall as line with thickness ~ line_width
                    # We can extend radius slightly to reduce tunneling through thin edges.
                    collided = collide_ball_with_edge(b, h, a, b_edge, ei, step)
                    # no need to track collided count; multiple edges may respond

            # Keep balls in screen bounds as a safety net (soft walls)
            for b in balls:
                if b.x < BALL_RADIUS:
                    b.x = BALL_RADIUS
                    if b.vx < 0: b.vx = -b.vx * 0.6
                elif b.x > SCREEN_WIDTH - BALL_RADIUS:
                    b.x = SCREEN_WIDTH - BALL_RADIUS
                    if b.vx > 0: b.vx = -b.vx * 0.6
                if b.y < BALL_RADIUS:
                    b.y = BALL_RADIUS
                    if b.vy < 0: b.vy = -b.vy * 0.6
                elif b.y > SCREEN_HEIGHT - BALL_RADIUS:
                    b.y = SCREEN_HEIGHT - BALL_RADIUS
                    if b.vy > 0: b.vy = -b.vy * 0.6

        # draw
        screen.fill(BG_COLOR)
        for h in hexes:
            h.draw(screen)
        for b in balls:
            b.draw(screen)
        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pygame.quit()
        sys.exit()
