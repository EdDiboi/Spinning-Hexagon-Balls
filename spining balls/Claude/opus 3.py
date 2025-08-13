import pygame
import math
import random

# Initialize Pygame
pygame.init()

# Set up the display
width, height = 800, 600
screen = pygame.display.set_mode((width, height))
pygame.display.set_caption("Bouncing Balls in Rotating Hexagons")

# Colors
WHITE = (255, 255, 255)
COLORS = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255)]

# Simulation parameters
num_balls = 5
gravity = 0.5
friction = 0.01
hexagon_sizes = [200, 150, 100]
hexagon_speeds = [0.01, -0.015, 0.02]

# Ball class
class Ball:
    def __init__(self, x, y, radius, color):
        self.x = x
        self.y = y
        self.radius = radius
        self.color = color
        self.vx = 0
        self.vy = 0

    def update(self):
        self.vy += gravity
        self.x += self.vx
        self.y += self.vy
        self.vx *= 1 - friction
        self.vy *= 1 - friction

    def draw(self):
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)

# Hexagon class
class Hexagon:
    def __init__(self, x, y, size, speed, missing_wall=None):
        self.x = x
        self.y = y
        self.size = size
        self.speed = speed
        self.angle = 0
        self.missing_wall = missing_wall

    def update(self):
        self.angle += self.speed

    def draw(self):
        points = []
        for i in range(6):
            if i != self.missing_wall:
                angle_deg = 60 * i + math.degrees(self.angle)
                angle_rad = math.radians(angle_deg)
                x = self.x + self.size * math.cos(angle_rad)
                y = self.y + self.size * math.sin(angle_rad)
                points.append((int(x), int(y)))

        if len(points) > 1:
            pygame.draw.polygon(screen, WHITE, points, 2)

# Create balls
balls = []
for _ in range(num_balls):
    x = width // 2
    y = height // 2
    radius = 10
    color = random.choice(COLORS)
    ball = Ball(x, y, radius, color)
    balls.append(ball)

# Create hexagons
hexagons = []
for i, size in enumerate(hexagon_sizes):
    x = width // 2
    y = height // 2
    speed = hexagon_speeds[i]
    missing_wall = random.randint(0, 5) if i < len(hexagon_sizes) - 1 else None
    hexagon = Hexagon(x, y, size, speed, missing_wall)
    hexagons.append(hexagon)

# Simulation loop
running = True
clock = pygame.time.Clock()

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    screen.fill((0, 0, 0))

    for hexagon in hexagons:
        hexagon.update()
        hexagon.draw()

    for ball in balls:
        ball.update()
        ball.draw()

        for hexagon in hexagons:
            # Check collision with hexagon walls
            for i in range(6):
                if i != hexagon.missing_wall:
                    angle_deg = 60 * i + math.degrees(hexagon.angle)
                    angle_rad = math.radians(angle_deg)
                    x1 = hexagon.x + hexagon.size * math.cos(angle_rad)
                    y1 = hexagon.y + hexagon.size * math.sin(angle_rad)
                    x2 = hexagon.x + hexagon.size * math.cos(angle_rad + math.radians(60))
                    y2 = hexagon.y + hexagon.size * math.sin(angle_rad + math.radians(60))

                    # Calculate distance between ball and wall
                    dx = x2 - x1
                    dy = y2 - y1
                    distance = abs(dy * ball.x - dx * ball.y + x2 * y1 - y2 * x1) / math.sqrt(dx ** 2 + dy ** 2)

                    if distance <= ball.radius:
                        # Calculate reflection vector
                        normal_x = dy
                        normal_y = -dx
                        dot_product = ball.vx * normal_x + ball.vy * normal_y
                        ball.vx -= 2 * dot_product * normal_x
                        ball.vy -= 2 * dot_product * normal_y

    pygame.display.flip()
    clock.tick(60)

# Quit Pygame
pygame.quit()