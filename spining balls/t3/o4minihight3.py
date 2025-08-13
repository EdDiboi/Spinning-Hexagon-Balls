import pygame
import random
import math

# Adjustable parameters
WIDTH, HEIGHT = 800, 600
CENTER = pygame.math.Vector2(WIDTH / 2, HEIGHT / 2)

GRAVITY = 500.0         # pixels/s²
FRICTION = 0.1          # fractional velocity loss per second
RESTITUTION = 0.9       # bounciness [0–1]

N_HEXAGONS = 4
HEXAGON_RADII = [80, 160, 240, 320]        # from innermost to outermost
ROTATION_SPEEDS = [1.2, -0.8, 0.6, -0.4]   # rad/s, signs give cw/ccw

BALL_COUNT = 5
BALL_RADIUS = 12
BALL_COLORS = [
    (255,  50,  50),
    ( 50, 255,  50),
    ( 50,  50, 255),
    (255, 255,  50),
    (255,  50, 255),
]

class Hexagon:
    def __init__(self, radius, omega, missing_wall):
        self.radius = radius
        self.omega = omega
        self.missing_wall = missing_wall  # None => no wall missing
        self.angle = 0.0
        self.vertices = []
        self._update_vertices()
    def update(self, dt):
        self.angle += self.omega * dt
        self._update_vertices()
    def _update_vertices(self):
        self.vertices = []
        for i in range(6):
            theta = self.angle + math.radians(60 * i)
            x = CENTER.x + self.radius * math.cos(theta)
            y = CENTER.y + self.radius * math.sin(theta)
            self.vertices.append(pygame.math.Vector2(x, y))
    def get_edges(self):
        edges = []
        for i in range(6):
            if self.missing_wall is not None and i == self.missing_wall:
                continue
            p1 = self.vertices[i]
            p2 = self.vertices[(i + 1) % 6]
            edges.append((p1, p2))
        return edges

class Ball:
    def __init__(self, pos, vel, radius, color):
        self.pos = pygame.math.Vector2(pos)
        self.vel = pygame.math.Vector2(vel)
        self.radius = radius
        self.color = color
    def update(self, dt):
        # gravity
        self.vel.y += GRAVITY * dt
        # simple linear friction
        self.vel *= max(0.0, 1 - FRICTION * dt)
        self.pos += self.vel * dt
    def collide_with_hexagons(self, hexagons):
        for hx in hexagons:
            for p1, p2 in hx.get_edges():
                ap = self.pos - p1
                ab = p2 - p1
                ab2 = ab.dot(ab)
                if ab2 == 0:
                    continue
                t = max(0.0, min(1.0, ap.dot(ab) / ab2))
                closest = p1 + ab * t
                diff = self.pos - closest
                dist = diff.length()
                if dist < self.radius and dist > 0:
                    # push out
                    n = diff.normalize()
                    self.pos = closest + n * self.radius
                    # wall velocity v_wall = ω × r
                    r = closest - CENTER
                    v_wall = pygame.math.Vector2(
                        -hx.omega * r.y,
                         hx.omega * r.x
                    )
                    v_rel = self.vel - v_wall
                    # reflect with restitution
                    v_rel_after = (
                        v_rel
                        - (1 + RESTITUTION) * v_rel.dot(n) * n
                    )
                    self.vel = v_rel_after + v_wall

def point_in_polygon(pt, verts):
    # ray‐casting algorithm for convex polygon
    inside = True
    sign = None
    N = len(verts)
    for i in range(N):
        a = verts[i]
        b = verts[(i + 1) % N]
        cross = (b.x - a.x) * (pt.y - a.y) - (b.y - a.y) * (pt.x - a.x)
        if cross != 0:
            this_sign = (cross > 0)
            if sign is None:
                sign = this_sign
            elif sign != this_sign:
                inside = False
                break
    return inside

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Nested Rotating Hexagons with Bouncing Balls")
    clock = pygame.time.Clock()

    # create hexagons
    hexagons = []
    for i in range(N_HEXAGONS):
        missing = None if i == N_HEXAGONS - 1 else random.randrange(6)
        hx = Hexagon(HEXAGON_RADII[i], ROTATION_SPEEDS[i], missing)
        hexagons.append(hx)

    # spawn balls inside innermost hexagon
    balls = []
    inner_verts = hexagons[0].vertices
    while len(balls) < BALL_COUNT:
        # random in bounding circle
        ang = random.random() * 2 * math.pi
        r = random.random() * HEXAGON_RADII[0]
        p = pygame.math.Vector2(
            CENTER.x + r * math.cos(ang),
            CENTER.y + r * math.sin(ang)
        )
        if not point_in_polygon(p, inner_verts):
            continue
        # avoid overlapping initial
        if any((p - b.pos).length() < 2 * BALL_RADIUS for b in balls):
            continue
        vel = pygame.math.Vector2(
            random.uniform(-50, 50),
            random.uniform(-50, 50)
        )
        balls.append(Ball(p, vel, BALL_RADIUS,
                          BALL_COLORS[len(balls)]))

    running = True
    while running:
        dt = clock.tick(60) / 1000.0
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False

        # update
        for hx in hexagons:
            hx.update(dt)
        for b in balls:
            b.update(dt)
            b.collide_with_hexagons(hexagons)

        # draw
        screen.fill((10, 10, 10))
        # hexagon walls
        for hx in hexagons:
            for p1, p2 in hx.get_edges():
                pygame.draw.line(screen, (200, 200, 200),
                                 p1, p2, 3)
        # balls
        for b in balls:
            pygame.draw.circle(screen, b.color,
                               (int(b.pos.x), int(b.pos.y)),
                               b.radius)

        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()