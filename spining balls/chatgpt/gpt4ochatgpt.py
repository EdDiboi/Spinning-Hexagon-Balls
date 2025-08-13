import pygame
import math
import random

# ---------------------- CONFIGURABLE PARAMETERS ----------------------
WIDTH, HEIGHT = 800, 800
NUM_HEXAGONS = 4
HEXAGON_SIZES = [80, 160, 240, 320]  # radii of nested hexagons
ROTATION_SPEEDS = [0.01, -0.015, 0.02, -0.025]  # radians per frame
GRAVITY = 0.2
FRICTION = 0.99
BALL_RADIUS = 10
NUM_BALLS = 5
BALL_COLORS = [(255, 0, 0), (0, 255, 0), (0, 100, 255), (255, 255, 0), (255, 0, 255)]
# ---------------------------------------------------------------------

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()
CENTER = (WIDTH // 2, HEIGHT // 2)

class Ball:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.vx = random.uniform(-2, 2)
        self.vy = random.uniform(-2, 2)
        self.color = color

    def update(self):
        self.vy += GRAVITY
        self.vx *= FRICTION
        self.vy *= FRICTION
        self.x += self.vx
        self.y += self.vy

    def draw(self, surface):
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), BALL_RADIUS)

class RotatingHexagon:
    def __init__(self, radius, rotation_speed, skip_wall=None):
        self.radius = radius
        self.angle = 0
        self.rotation_speed = rotation_speed
        self.skip_wall = skip_wall if skip_wall is not None else random.randint(0, 5)

    def update(self):
        self.angle += self.rotation_speed

    def get_walls(self):
        points = []
        for i in range(6):
            theta = self.angle + math.radians(60 * i)
            x = CENTER[0] + self.radius * math.cos(theta)
            y = CENTER[1] + self.radius * math.sin(theta)
            points.append((x, y))
        walls = []
        for i in range(6):
            if i == self.skip_wall:
                continue
            start = points[i]
            end = points[(i + 1) % 6]
            walls.append((start, end))
        return walls

    def draw(self, surface):
        for start, end in self.get_walls():
            pygame.draw.line(surface, (200, 200, 200), start, end, 2)

    def collide(self, ball):
        for start, end in self.get_walls():
            # Vector projection method
            sx, sy = start
            ex, ey = end
            dx = ex - sx
            dy = ey - sy
            length_sq = dx**2 + dy**2
            if length_sq == 0:
                continue

            t = max(0, min(1, ((ball.x - sx) * dx + (ball.y - sy) * dy) / length_sq))
            px = sx + t * dx
            py = sy + t * dy

            dist = math.hypot(ball.x - px, ball.y - py)
            if dist <= BALL_RADIUS:
                nx = ball.x - px
                ny = ball.y - py
                norm = math.hypot(nx, ny)
                if norm == 0:
                    continue
                nx /= norm
                ny /= norm
                dot = ball.vx * nx + ball.vy * ny
                ball.vx -= 2 * dot * nx
                ball.vy -= 2 * dot * ny
                overlap = BALL_RADIUS - dist
                ball.x += nx * overlap
                ball.y += ny * overlap

# Initialize hexagons
hexagons = [RotatingHexagon(HEXAGON_SIZES[i], ROTATION_SPEEDS[i]) for i in range(NUM_HEXAGONS)]
hexagons[-1].skip_wall = None  # outermost hexagon is closed

# Initialize balls in innermost hexagon
balls = []
inner_radius = HEXAGON_SIZES[0] * 0.6
for i in range(NUM_BALLS):
    angle = random.uniform(0, 2 * math.pi)
    r = random.uniform(0, inner_radius)
    x = CENTER[0] + r * math.cos(angle)
    y = CENTER[1] + r * math.sin(angle)
    balls.append(Ball(x, y, BALL_COLORS[i % len(BALL_COLORS)]))

running = True
while running:
    screen.fill((10, 10, 10))
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # Update and draw hexagons
    for hexagon in hexagons:
        hexagon.update()
        hexagon.draw(screen)

    # Update and draw balls
    for ball in balls:
        ball.update()
        for hexagon in hexagons:
            hexagon.collide(ball)
        ball.draw(screen)

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
