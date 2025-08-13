import pygame
import math
import random
from pygame.locals import *

# Initialize Pygame
pygame.init()

# Screen dimensions
WIDTH, HEIGHT = 800, 800
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Bouncing Balls in Rotating Hexagons")

# Clock for controlling frame rate
clock = pygame.time.Clock()

# Adjustable parameters
GRAVITY = 0.2
FRICTION = 0.99
HEXAGON_ROTATION_SPEEDS = [0.5, -0.7, 1.2, -1.5]  # Rotation speeds for hexagons
HEXAGON_SIZES = [200, 300, 400, 500]  # Sizes of the nested hexagons
BALL_RADIUS = 10
BALL_COLORS = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255)]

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
        # Update position
        self.x += self.vx
        self.y += self.vy
        # Apply friction
        self.vx *= FRICTION
        self.vy *= FRICTION

    def draw(self):
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), BALL_RADIUS)

# Hexagon class
class Hexagon:
    def __init__(self, x, y, size, speed):
        self.x = x
        self.y = y
        self.size = size
        self.speed = speed
        self.angle = 0
        self.missing_wall = random.randint(0, 5)  # Randomly select one wall to remove

    def update(self):
        # Rotate the hexagon
        self.angle += self.speed

    def draw(self):
        points = []
        for i in range(6):
            if i == self.missing_wall:
                continue  # Skip the missing wall
            angle = math.radians(self.angle + i * 60)
            px = self.x + self.size * math.cos(angle)
            py = self.y + self.size * math.sin(angle)
            points.append((px, py))
        for i in range(len(points)):
            pygame.draw.line(screen, (255, 255, 255), points[i], points[(i + 1) % len(points)], 2)

    def get_walls(self):
        walls = []
        for i in range(6):
            if i == self.missing_wall:
                continue
            angle1 = math.radians(self.angle + i * 60)
            angle2 = math.radians(self.angle + (i + 1) * 60)
            x1, y1 = self.x + self.size * math.cos(angle1), self.y + self.size * math.sin(angle1)
            x2, y2 = self.x + self.size * math.cos(angle2), self.y + self.size * math.sin(angle2)
            walls.append(((x1, y1), (x2, y2)))
        return walls

# Collision detection between a ball and a line segment
def ball_line_collision(ball, line):
    x1, y1 = line[0]
    x2, y2 = line[1]
    px, py = ball.x, ball.y

    # Line segment vector
    line_dx = x2 - x1
    line_dy = y2 - y1

    # Vector from line start to ball
    dx = px - x1
    dy = py - y1

    # Project ball position onto the line
    dot = (dx * line_dx + dy * line_dy) / (line_dx**2 + line_dy**2)
    closest_x = x1 + dot * line_dx
    closest_y = y1 + dot * line_dy

    # Check if the closest point is on the segment
    if dot < 0:
        closest_x, closest_y = x1, y1
    elif dot > 1:
        closest_x, closest_y = x2, y2

    # Distance from ball to the closest point
    dist = math.sqrt((px - closest_x)**2 + (py - closest_y)**2)

    # Check if the ball is colliding
    if dist <= BALL_RADIUS:
        # Reflect the ball
        normal_dx = px - closest_x
        normal_dy = py - closest_y
        normal_length = math.sqrt(normal_dx**2 + normal_dy**2)
        normal_dx /= normal_length
        normal_dy /= normal_length

        # Velocity dot product with normal
        vel_dot = ball.vx * normal_dx + ball.vy * normal_dy

        # Reflect velocity
        ball.vx -= 2 * vel_dot * normal_dx
        ball.vy -= 2 * vel_dot * normal_dy

# Initialize balls and hexagons
balls = [Ball(WIDTH // 2, HEIGHT // 2, random.choice(BALL_COLORS)) for _ in range(5)]
hexagons = [Hexagon(WIDTH // 2, HEIGHT // 2, size, speed) for size, speed in zip(HEXAGON_SIZES, HEXAGON_ROTATION_SPEEDS)]

# Main loop
running = True
while running:
    screen.fill((0, 0, 0))

    for event in pygame.event.get():
        if event.type == QUIT:
            running = False

    # Update hexagons
    for hexagon in hexagons:
        hexagon.update()
        hexagon.draw()

    # Update balls
    for ball in balls:
        ball.update()
        for hexagon in hexagons:
            walls = hexagon.get_walls()
            for wall in walls:
                ball_line_collision(ball, wall)
        ball.draw()

    # Refresh the screen
    pygame.display.flip()
    clock.tick(60)

pygame.quit()
