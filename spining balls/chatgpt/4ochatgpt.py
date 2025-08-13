import pygame
import sys
import numpy as np
import random
import math

# Adjustable parameters
NUM_HEXAGONS = 4
HEXAGON_SIZES = [80, 140, 200, 260]  # radii of nested hexagons
ROTATION_SPEEDS = [0.01, -0.008, 0.006, -0.004]  # radians per frame
GRAVITY = 0.2
FRICTION = 0.98
NUM_BALLS = 5
BALL_RADIUS = 8

WIDTH, HEIGHT = 800, 800
CENTER = np.array([WIDTH // 2, HEIGHT // 2])

# Colors
BALL_COLORS = [(255, 0, 0), (0, 255, 0), (0, 128, 255), (255, 255, 0), (255, 0, 255)]
HEX_COLOR = (255, 255, 255)
BG_COLOR = (10, 10, 10)

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()

class Hexagon:
    def __init__(self, radius, speed, missing_wall=None):
        self.radius = radius
        self.speed = speed
        self.angle = 0
        self.missing_wall = missing_wall if missing_wall is not None else random.randint(0, 5)

    def get_points(self):
        points = []
        for i in range(6):
            angle_rad = math.radians(60 * i) + self.angle
            x = CENTER[0] + self.radius * math.cos(angle_rad)
            y = CENTER[1] + self.radius * math.sin(angle_rad)
            points.append(np.array([x, y]))
        return points

    def rotate(self):
        self.angle += self.speed

    def draw(self, surface):
        points = self.get_points()
        for i in range(6):
            if i == self.missing_wall:
                continue
            start = points[i]
            end = points[(i + 1) % 6]
            pygame.draw.line(surface, HEX_COLOR, start, end, 2)

    def collide(self, ball):
        points = self.get_points()
        for i in range(6):
            if i == self.missing_wall:
                continue
            p1 = points[i]
            p2 = points[(i + 1) % 6]
            edge = p2 - p1
            normal = np.array([-edge[1], edge[0]])
            normal = normal / np.linalg.norm(normal)
            to_ball = ball.pos - p1
            distance = np.dot(to_ball, normal)
            if abs(distance) < BALL_RADIUS:
                proj = np.dot(to_ball, edge) / np.dot(edge, edge)
                if 0 <= proj <= 1:
                    ball.pos += normal * (BALL_RADIUS - distance)
                    ball.vel -= 2 * np.dot(ball.vel, normal) * normal
                    ball.vel *= FRICTION

class Ball:
    def __init__(self, pos, color):
        self.pos = np.array(pos, dtype=float)
        self.vel = np.zeros(2)
        self.color = color

    def update(self):
        self.vel[1] += GRAVITY
        self.vel *= FRICTION
        self.pos += self.vel

    def draw(self, surface):
        pygame.draw.circle(surface, self.color, self.pos.astype(int), BALL_RADIUS)

# Initialize hexagons
hexagons = [Hexagon(HEXAGON_SIZES[i], ROTATION_SPEEDS[i], missing_wall=None if i == NUM_HEXAGONS - 1 else random.randint(0, 5)) for i in range(NUM_HEXAGONS)]

# Initialize balls
balls = []
for i in range(NUM_BALLS):
    angle = random.uniform(0, 2 * math.pi)
    r = HEXAGON_SIZES[0] * 0.5 * random.uniform(0.3, 0.8)
    x = CENTER[0] + r * math.cos(angle)
    y = CENTER[1] + r * math.sin(angle)
    balls.append(Ball([x, y], BALL_COLORS[i % len(BALL_COLORS)]))

# Main loop
running = True
while running:
    screen.fill(BG_COLOR)
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    for hexagon in hexagons:
        hexagon.rotate()
        hexagon.draw(screen)

    for ball in balls:
        ball.update()
        for hexagon in hexagons:
            hexagon.collide(ball)
        ball.draw(screen)

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()
