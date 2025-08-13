import math
import random
import pygame

# -----------------------------  CONFIGURATION  -----------------------------
SCREEN_W, SCREEN_H = 900, 900
FPS = 120

# Adjustable parameters
GRAVITY = 0.2            # pixels/frame²
FRICTION = 0.995         # per-frame multiplier (0–1)
BALL_RADIUS = 10
HEXAGON_LAYERS = 5       # how many nested hexagons
LAYER_SPACING = 80       # pixels between successive hexagons
ROT_SPEED_MIN = 0.4      # degrees / frame
ROT_SPEED_MAX = 1.4
INITIAL_BALLS = 5

# ---------------------------------------------------------------------------

pygame.init()
screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
clock = pygame.time.Clock()

# ----------------------------  UTILS  --------------------------------------
def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])

def rotate_point(pt, angle_deg, origin=(0, 0)):
    x, y = pt[0] - origin[0], pt[1] - origin[1]
    rad = math.radians(angle_deg)
    cos, sin = math.cos(rad), math.sin(rad)
    rx = cos * x - sin * y
    ry = sin * x + cos * y
    return (rx + origin[0], ry + origin[1])

# -------------------------  BALL  ------------------------------------------
class Ball:
    def __init__(self, x, y, color):
        self.r = BALL_RADIUS
        self.x, self.y = x, y
        self.vx = random.uniform(-2, 2)
        self.vy = random.uniform(-2, 2)
        self.color = color

    def update(self, dt):
        self.vy += GRAVITY * dt
        self.vx *= FRICTION ** dt
        self.vy *= FRICTION ** dt
        self.x += self.vx * dt
        self.y += self.vy * dt

    def draw(self, surface):
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.r)

# ------------------------  HEXAGON LAYER  ----------------------------------
class HexagonLayer:
    def __init__(self, center, size, rotation_speed, missing_wall=None):
        self.cx, self.cy = center
        self.size = size
        self.angle = random.uniform(0, 360)
        self.rot_speed = rotation_speed
        self.missing_wall = missing_wall  # 0-5, or None for outermost
        self.vertices = self._compute_vertices()

    def _compute_vertices(self):
        pts = []
        for i in range(6):
            a = math.radians(self.angle + 60 * i)
            x = self.cx + self.size * math.cos(a)
            y = self.cy + self.size * math.sin(a)
            pts.append((x, y))
        return pts

    def update(self, dt):
        self.angle += self.rot_speed * dt
        self.vertices = self._compute_vertices()

    def draw(self, surface):
        for idx in range(6):
            if idx == self.missing_wall:
                continue
            p1, p2 = self.vertices[idx], self.vertices[(idx + 1) % 6]
            pygame.draw.line(surface, (200, 200, 200), p1, p2, 3)

    def collide_with_ball(self, ball):
        for idx in range(6):
            if idx == self.missing_wall:
                continue
            p1, p2 = self.vertices[idx], self.vertices[(idx + 1) % 6]
            # Treat segment as infinite line for distance
            # Line: (x2-x1)(y-y1) - (y2-y1)(x-x1) = 0
            x1, y1 = p1
            x2, y2 = p2
            # Normal vector (perpendicular)
            nx, ny = y2 - y1, x1 - x2
            length = math.hypot(nx, ny)
            nx, ny = nx / length, ny / length

            # Distance from ball center to line
            dist_to_line = (x2 - x1) * (ball.y - y1) - (y2 - y1) * (ball.x - x1)
            dist_to_line /= math.hypot(x2 - x1, y2 - y1)

            if dist_to_line < 0:
                nx, ny = -nx, -ny  # flip normal
                dist_to_line = -dist_to_line

            overlap = ball.r - dist_to_line
            if overlap > 0:
                # Ensure ball is within endpoints (simple clamp)
                seg_len = math.hypot(x2 - x1, y2 - y1)
                dx, dy = x2 - x1, y2 - y1
                t = ((ball.x - x1) * dx + (ball.y - y1) * dy) / (seg_len * seg_len)
                t = max(0, min(1, t))
                closest_x = x1 + t * dx
                closest_y = y1 + t * dy
                if dist((ball.x, ball.y), (closest_x, closest_y)) < ball.r:
                    # Push out
                    ball.x += nx * overlap
                    ball.y += ny * overlap
                    # Reflect velocity
                    dot = ball.vx * nx + ball.vy * ny
                    ball.vx -= 2 * dot * nx
                    ball.vy -= 2 * dot * ny

# -------------------------  SIMULATION  ------------------------------------
def init_simulation():
    balls = []
    colors = [(255, 100, 100), (100, 255, 100), (100, 100, 255),
              (255, 255, 100), (255, 100, 255)]
    for i in range(INITIAL_BALLS):
        # Start them within the innermost hexagon
        angle = random.uniform(0, 360)
        radius = LAYER_SPACING * 0.35
        x = SCREEN_W / 2 + radius * math.cos(math.radians(angle))
        y = SCREEN_H / 2 + radius * math.sin(math.radians(angle))
        balls.append(Ball(x, y, colors[i % len(colors)]))

    layers = []
    for layer_idx in range(HEXAGON_LAYERS):
        size = (layer_idx + 1) * LAYER_SPACING
        speed = random.uniform(ROT_SPEED_MIN, ROT_SPEED_MAX)
        # Random direction
        if random.random() < 0.5:
            speed = -speed
        missing = None if layer_idx == HEXAGON_LAYERS - 1 else random.randint(0, 5)
        layers.append(HexagonLayer((SCREEN_W / 2, SCREEN_H / 2), size, speed, missing))
    return balls, layers

balls, layers = init_simulation()
dt_scale = 1  # 1 for real-time

# ----------------------------  MAIN LOOP  ----------------------------------
running = True
while running:
    dt = clock.tick(FPS) / 16.666  # normalize to 60 FPS base
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                balls, layers = init_simulation()

    # Update
    for layer in layers:
        layer.update(dt)
    for ball in balls:
        ball.update(dt)
        for layer in layers:
            layer.collide_with_ball(ball)

    # Draw
    screen.fill((20, 20, 30))
    for layer in layers:
        layer.draw(screen)
    for ball in balls:
        ball.draw(screen)

    pygame.display.flip()

pygame.quit()