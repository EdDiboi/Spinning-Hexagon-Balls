import pygame
import math
import random

# Initialize pygame
pygame.init()

# Screen dimensions
WIDTH, HEIGHT = 800, 800
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Bouncing Balls in Rotating Hexagons")

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
BALL_COLORS = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255)]

# Adjustable parameters
GRAVITY = 0.2
FRICTION = 0.98
ROTATION_SPEEDS = [0.5, -0.4, 0.3, -0.2, 0.1]  # Speeds for each hexagon
HEXAGON_SIZES = [50, 100, 150, 200, 250]  # Radii of hexagons
BALL_RADIUS = 10
NUM_BALLS = 5

# Ball class
class Ball:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.vx = random.uniform(-2, 2)
        self.vy = random.uniform(-2, 2)
        self.color = color

    def update(self):
        # Apply gravity
        self.vy += GRAVITY
        # Apply friction
        self.vx *= FRICTION
        self.vy *= FRICTION
        # Update position
        self.x += self.vx
        self.y += self.vy

    def draw(self):
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), BALL_RADIUS)

# Hexagon class
class Hexagon:
    def __init__(self, x, y, radius, rotation_speed, missing_wall_index):
        self.x = x
        self.y = y
        self.radius = radius
        self.rotation_speed = rotation_speed
        self.angle = 0
        self.missing_wall_index = missing_wall_index

    def update(self):
        self.angle += self.rotation_speed

    def draw(self):
        points = []
        for i in range(6):
            if i == self.missing_wall_index:
                continue  # Skip the missing wall
            angle = math.radians(self.angle + i * 60)
            x = self.x + self.radius * math.cos(angle)
            y = self.y + self.radius * math.sin(angle)
            points.append((x, y))
        # Draw the hexagon walls
        for i in range(len(points)):
            pygame.draw.line(screen, WHITE, points[i], points[(i + 1) % len(points)], 2)

    def get_walls(self):
        walls = []
        for i in range(6):
            if i == self.missing_wall_index:
                continue
            angle1 = math.radians(self.angle + i * 60)
            angle2 = math.radians(self.angle + (i + 1) * 60)
            x1 = self.x + self.radius * math.cos(angle1)
            y1 = self.y + self.radius * math.sin(angle1)
            x2 = self.x + self.radius * math.cos(angle2)
            y2 = self.y + self.radius * math.sin(angle2)
            walls.append(((x1, y1), (x2, y2)))
        return walls

# Initialize balls
balls = [
    Ball(WIDTH // 2, HEIGHT // 2, random.choice(BALL_COLORS)) for _ in range(NUM_BALLS)
]

# Initialize hexagons
hexagons = [
    Hexagon(WIDTH // 2, HEIGHT // 2, HEXAGON_SIZES[i], ROTATION_SPEEDS[i], random.randint(0, 5))
    for i in range(len(HEXAGON_SIZES))
]

# Collision detection between ball and walls
def ball_wall_collision(ball, walls):
    for wall in walls:
        (x1, y1), (x2, y2) = wall
        # Line segment equation
        dx, dy = x2 - x1, y2 - y1
        length = math.sqrt(dx**2 + dy**2)
        if length == 0:
            continue
        nx, ny = -dy / length, dx / length  # Normal vector
        px, py = ball.x - x1, ball.y - y1
        dot = px * nx + py * ny
        if 0 <= dot <= length:
            # Check distance from ball to wall
            dist = abs(px * ny - py * nx)
            if dist <= BALL_RADIUS:
                # Reflect ball velocity
                ball.vx, ball.vy = (
                    ball.vx - 2 * (ball.vx * nx + ball.vy * ny) * nx,
                    ball.vy - 2 * (ball.vx * nx + ball.vy * ny) * ny,
                )
                return

# Main loop
clock = pygame.time.Clock()
running = True
while running:
    screen.fill(BLACK)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # Update and draw hexagons
    for hexagon in hexagons:
        hexagon.update()
        hexagon.draw()

    # Update and draw balls
    for ball in balls:
        ball.update()
        # Check collisions with hexagon walls
        for hexagon in hexagons:
            ball_wall_collision(ball, hexagon.get_walls())
        ball.draw()

    pygame.display.flip()
    clock.tick(60)

pygame.quit()