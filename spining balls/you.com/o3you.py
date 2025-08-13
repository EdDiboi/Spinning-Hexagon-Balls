"""
Nested, spinning hexagon arena with gravity-driven balls.
Python 3.x    Requires:  pygame>=2.0
----------------------------------------------------------
pip install pygame
"""
import random, math, sys, pygame
from pygame.math import Vector2 as Vec

# ---------------- Simulation tuning -------------
SCREEN_SIZE      = 900, 900          # pixels
FPS              = 60                # target frame-rate
GRAVITY          = 550               # px / s²      (y positive is downward)
AIR_FRICTION     = 0.995             # 1 → vacuum, <1 → damping
BOUNCE_LOSS      = 0.98              # 1 → perfectly elastic
BALL_RADIUS      = 12
BALL_MASS        = 1.0

HEX_RADII        = [120, 200, 290, 380]   # inner → outer (px)
HEX_SPEEDS       = [150, -80,  55, -30]   # °/second  (CW is positive)
LINE_WIDTH       = 4
# -------------------------------------------------

CENTER  = Vec(SCREEN_SIZE[0] / 2, SCREEN_SIZE[1] / 2)
DT      = 1 / FPS

# -------------------------------------------------
class RotatingHexagon:
    """Regular hexagon that can spin and optionally miss one edge."""
    SIDES = 6

    def __init__(self, radius, deg_per_sec, missing_edge=None, color=(230, 230, 230)):
        self.radius       = radius
        self.ang_speed    = math.radians(deg_per_sec)
        self.angle        = 0.0
        self.color        = color
        # choose which wall (0-5) is absent – only for non-outer walls
        self.missing      = missing_edge
        # will hold world-space line segments [(p1,p2), …]
        self.edges        = []

    # -------------------------------------------------
    def update(self, dt):
        self.angle += self.ang_speed * dt
        self.angle %= (math.tau)
        self._rebuild_edges()

    # -------------------------------------------------
    def _rebuild_edges(self):
        """Recalculate end-points of the walls in world coordinates"""
        verts = []
        for i in range(self.SIDES):
            a = self.angle + i * math.tau / self.SIDES
            verts.append(CENTER + Vec(math.cos(a), math.sin(a)) * self.radius)

        self.edges.clear()
        for i in range(self.SIDES):
            if i == self.missing:          # skip missing wall
                continue
            p1 = verts[i]
            p2 = verts[(i+1) % self.SIDES]
            self.edges.append((p1, p2))

    # -------------------------------------------------
    def draw(self, surface):
        for p1, p2 in self.edges:
            pygame.draw.line(surface, self.color, p1, p2, LINE_WIDTH)

# -------------------------------------------------
class Ball:
    COLORS = [(250,  60,  60),
              ( 60, 200,  70),
              ( 60, 160, 245),
              (240, 220,  60),
              (180,  70, 220)]

    def __init__(self, pos, vel, col):
        self.pos = Vec(pos)
        self.vel = Vec(vel)
        self.color = col

    # -------------------------------------------------
    def update(self, dt):
        # Apply gravity
        self.vel.y += GRAVITY * dt
        # Air friction / drag
        self.vel *= AIR_FRICTION
        # Integrate position
        self.pos += self.vel * dt

    # -------------------------------------------------
    def collide_walls(self, hexagons):
        """Check every edge from inner → outer. Bounce off first we hit."""
        for hx in hexagons:            # front-to-back for realism
            for p1, p2 in hx.edges:
                edge_vec = p2 - p1
                edge_normal = Vec(-edge_vec.y, edge_vec.x).normalize()  # outward pointing
                # decide which side is "inside": dot must be <= 0 to be within cage
                dist = (self.pos - p1).dot(edge_normal)
                # penetration test
                if dist > BALL_RADIUS:
                    continue

                # Check if ball is moving toward the wall
                rel_speed = self.vel.dot(edge_normal)
                if rel_speed >= 0:   # traveling away or parallel
                    continue

                # Project the ball onto the infinite line, then onto the segment
                # Clamp closest point to within segment
                t = (self.pos - p1).dot(edge_vec) / edge_vec.length_squared()
                t = max(0.0, min(1.0, t))
                closest = p1 + edge_vec * t
                # radial distance to segment
                if (self.pos - closest).length_squared() > BALL_RADIUS**2:
                    continue

                # --- Collision response: reflect velocity across wall normal
                self.pos += (BALL_RADIUS - dist) * edge_normal  # push out
                self.vel -= (1 + BOUNCE_LOSS) * rel_speed * edge_normal
                return   # only deal with one wall per frame for stability

    # -------------------------------------------------
    def draw(self, surface):
        pygame.draw.circle(surface, self.color, self.pos, BALL_RADIUS)

# -------------------------------------------------
def build_hexagons():
    """Create nested hexagon list (inner first) with missing walls until outermost."""
    hexes = []
    for i, (r, w) in enumerate(zip(HEX_RADII, HEX_SPEEDS)):
        missing = None
        if i < len(HEX_RADII) - 1:
            missing = random.randrange(6)
        hx = RotatingHexagon(radius=r,
                             deg_per_sec=w,
                             missing_edge=missing,
                             color=(200, 200, 200))
        hx._rebuild_edges()         # initialize
        hexes.append(hx)
    return hexes

# -------------------------------------------------
def build_balls():
    inner_r = HEX_RADII[0] - BALL_RADIUS*2
    balls = []
    for i in range(5):
        # random polar coordinate inside a circle for starting point
        phi = random.random() * math.tau
        rad = random.random() * inner_r * 0.5
        pos = CENTER + Vec(math.cos(phi), math.sin(phi)) * rad
        vel = Vec(random.uniform(-80, 80), random.uniform(-80, 80))
        balls.append(Ball(pos, vel, Ball.COLORS[i]))
    return balls

# -------------------------------------------------
def main():
    pygame.init()
    screen = pygame.display.set_mode(SCREEN_SIZE)
    clock  = pygame.time.Clock()
    pygame.display.set_caption("Nested Rotating Hexagon Bounce")

    hexagons = build_hexagons()
    balls    = build_balls()

    while True:
        # ------------ events -------------
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                pygame.quit()
                sys.exit()

        # ------------ update -------------
        for hx in hexagons:
            hx.update(DT)

        for b in balls:
            b.update(DT)
            b.collide_walls(hexagons)

        # ------------ draw ---------------
        screen.fill((25, 25, 30))
        for hx in reversed(hexagons):    # draw outer first (fainter)
            hx.draw(screen)
        for b in balls:
            b.draw(screen)

        pygame.display.flip()
        clock.tick(FPS)

# -------------------------------------------------
if __name__ == "__main__":
    main()
