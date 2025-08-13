import pygame
import random
import math
from pygame.math import Vector2

# ==== Adjustable Parameters ====
GRAVITY = 500.0            # pixels/sec^2 downward
FRICTION = 0.2             # drag coefficient (per second)
RESTITUTION = 0.9          # bounce elasticity 0..1
NUM_HEX = 4                # total nested hexagons
HEX_RADII = [80, 160, 240, 320]   # radii of hexagons (smallest→largest)
ROTATION_SPEEDS = [ 1.2, -0.7, 1.7, -1.0 ]  # rad/s for each hexagon
NUM_BALLS = 5
BALL_RADIUS = 10
BALL_COLORS = [
    (255,  80,  80),
    ( 80, 255,  80),
    ( 80,  80, 255),
    (255, 255,  80),
    (255,  80, 255),
]
FPS = 60
# ===============================

# Compute a suitably large window to contain the outermost hexagon
WINDOW_SIZE = int(HEX_RADII[-1]*2 + 100)
CENTER = Vector2(WINDOW_SIZE//2, WINDOW_SIZE//2)

class Ball:
    def __init__(self, pos, vel, color):
        self.pos = Vector2(pos)
        self.vel = Vector2(vel)
        self.color = color
        self.radius = BALL_RADIUS

    def update(self, dt):
        # gravity
        self.vel.y += GRAVITY * dt
        # simple drag/friction
        self.vel *= max(0.0, 1.0 - FRICTION * dt)
        # move
        self.pos += self.vel * dt

    def draw(self, surf):
        pygame.draw.circle(surf, self.color,
                           (int(self.pos.x), int(self.pos.y)), self.radius)

def compute_hex_segments(radii, angles, missing):
    """
    For each hexagon:
      - radii[i]: distance to vertices
      - angles[i]: current rotation angle
      - missing[i]: index of missing wall (0..5) or None
    Returns list of tuples (p1, p2, hex_index).
    """
    all_segments = []
    for i, R in enumerate(radii):
        # compute 6 vertices
        verts = []
        for j in range(6):
            theta = angles[i] + j * math.tau/6  # 60°
            verts.append(CENTER + Vector2(math.cos(theta), math.sin(theta)) * R)
        # build segments, skipping the missing one
        miss = missing[i]
        for j in range(6):
            if miss is not None and j == miss:
                continue
            p1 = verts[j]
            p2 = verts[(j+1) % 6]
            all_segments.append((p1, p2, i))
    return all_segments

def handle_collision(ball, seg, hex_idx, angles):
    """
    Collide ball with one rotating wall segment.
    seg: (p1, p2)
    hex_idx: which hexagon → to get its rotation speed & center
    """
    p1, p2 = seg
    # closest point on segment to ball
    seg_vec = p2 - p1
    t = (ball.pos - p1).dot(seg_vec) / seg_vec.length_squared()
    t = max(0.0, min(1.0, t))
    closest = p1 + seg_vec * t
    diff = ball.pos - closest
    dist = diff.length()
    if dist == 0.0:
        return
    # only collide if overlapping
    if dist < ball.radius:
        # normal pointing out from wall
        normal = diff.normalize()
        # penetration resolve
        overlap = ball.radius - dist
        ball.pos += normal * overlap
        # compute wall point velocity: v_wall = ω × r
        # r = closest - CENTER
        r = closest - CENTER
        ω = ROTATION_SPEEDS[hex_idx]
        # in 2D, cross((0,0,ω), (r.x,r.y,0)) → (-ω*r.y, ω*r.x)
        v_wall = Vector2(-ω * r.y, ω * r.x)
        # relative velocity
        v_rel = ball.vel - v_wall
        # decompose
        v_n = normal * v_rel.dot(normal)
        tangent = Vector2(-normal.y, normal.x)
        v_t = tangent * v_rel.dot(tangent)
        # reflect
        v_n_post = -v_n * RESTITUTION
        v_t_post = v_t * (1.0 - FRICTION)
        # new absolute velocity
        ball.vel = v_n_post + v_t_post + v_wall

def main():
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_SIZE, WINDOW_SIZE))
    clock = pygame.time.Clock()
    pygame.display.set_caption("Bouncing Balls in Rotating Nested Hexagons")

    # initialize balls inside innermost hexagon
    balls = []
    R0 = HEX_RADII[0] - BALL_RADIUS*2
    for i in range(NUM_BALLS):
        # random polar inside inner circle
        angle = random.random() * math.tau
        rad = random.random() * R0
        pos = CENTER + Vector2(math.cos(angle), math.sin(angle)) * rad
        vel = Vector2(random.uniform(-200,200), random.uniform(-200,200))
        balls.append(Ball(pos, vel, BALL_COLORS[i % len(BALL_COLORS)]))

    # random missing wall indices for all except the outermost
    missing = [random.randrange(6) for _ in range(NUM_HEX - 1)]
    missing.append(None)  # no missing wall on outermost

    # starting rotation angles
    angles = [random.random() * math.tau for _ in range(NUM_HEX)]

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        for evt in pygame.event.get():
            if evt.type == pygame.QUIT:
                running = False

        # update hexagon angles
        for i in range(NUM_HEX):
            angles[i] += ROTATION_SPEEDS[i] * dt

        # compute all wall segments once per frame
        segments = compute_hex_segments(HEX_RADII, angles, missing)

        # update balls & handle collisions
        for ball in balls:
            ball.update(dt)
            # check against each wall
            for p1, p2, hi in segments:
                handle_collision(ball, (p1, p2), hi, angles)

        # ---- drawing ----
        screen.fill((30, 30, 30))

        # draw hexagon walls
        for p1, p2, _ in segments:
            pygame.draw.line(screen, (200,200,200),
                             (int(p1.x), int(p1.y)),
                             (int(p2.x), int(p2.y)), 2)

        # draw balls on top
        for ball in balls:
            ball.draw(screen)

        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()
