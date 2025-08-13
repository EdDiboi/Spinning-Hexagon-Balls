import pygame
import sys
import math
import random

pygame.init()

# Adjustable parameters
GRAVITY = 0.2
FRICTION = 0.99
WIDTH, HEIGHT = 800, 800
BALL_COUNT = 5
HEXAGON_COUNT = 4
HEXAGON_GAP = 70
BALL_RADIUS = 8

# Setup display
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Rotating Nested Hexagons with Bouncing Balls")
clock = pygame.time.Clock()

class Ball:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.color = color
        self.vx = random.uniform(-2, 2)
        self.vy = random.uniform(-2, 2)

    def move(self):
        self.vy += GRAVITY
        self.x += self.vx
        self.y += self.vy
        self.vx *= FRICTION
        self.vy *= FRICTION

    def draw(self):
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), BALL_RADIUS)

class Hexagon:
    def __init__(self, radius, rotation_speed, missing_wall=None):
        self.radius = radius
        self.rotation_speed = rotation_speed
        self.angle = 0
        self.missing_wall = missing_wall

    def get_walls(self):
        points = []
        angle_step = math.pi / 3
        for i in range(6):
            angle = self.angle + i * angle_step
            x = WIDTH / 2 + self.radius * math.cos(angle)
            y = HEIGHT / 2 + self.radius * math.sin(angle)
            points.append((x, y))

        walls = []
        for i in range(6):
            if i != self.missing_wall:
                start = points[i]
                end = points[(i + 1) % 6]
                walls.append((start, end))

        return walls

    def update(self):
        self.angle += self.rotation_speed

    def draw(self):
        walls = self.get_walls()
        for wall in walls:
            pygame.draw.line(screen, (255, 255, 255), wall[0], wall[1], 2)

def collision_with_wall(ball, wall_start, wall_end):
    x1, y1 = wall_start
    x2, y2 = wall_end
    px, py = ball.x, ball.y

    wall_dx, wall_dy = x2 - x1, y2 - y1
    length_squared = wall_dx ** 2 + wall_dy ** 2

    t = ((px - x1) * wall_dx + (py - y1) * wall_dy) / length_squared
    t = max(0, min(1, t))

    closest_x = x1 + t * wall_dx
    closest_y = y1 + t * wall_dy

    distance = math.hypot(px - closest_x, py - closest_y)

    if distance < BALL_RADIUS:
        angle = math.atan2(wall_dy, wall_dx)
        normal_angle = angle + math.pi / 2
        ball.vx, ball.vy = -ball.vx, -ball.vy
        ball.x += math.cos(normal_angle) * (BALL_RADIUS - distance)
        ball.y += math.sin(normal_angle) * (BALL_RADIUS - distance)

# Initialize hexagons
hexagons = []
for i in range(HEXAGON_COUNT):
    missing_wall = None if i == 0 else random.randint(0, 5)
    hexagons.append(Hexagon(radius=(HEXAGON_COUNT - i) * HEXAGON_GAP, rotation_speed=0.01 * (i + 1), missing_wall=missing_wall))

# Initialize balls
colors = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255)]
balls = [Ball(WIDTH / 2, HEIGHT / 2, colors[i]) for i in range(BALL_COUNT)]

# Main loop
while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

    screen.fill((0, 0, 0))

    # Update and draw hexagons
    for hexagon in hexagons:
        hexagon.update()
        hexagon.draw()

    # Move and draw balls
    for ball in balls:
        ball.move()
        for hexagon in hexagons:
            for wall in hexagon.get_walls():
                collision_with_wall(ball, wall[0], wall[1])
        ball.draw()

    pygame.display.flip()
    clock.tick(60)
