import pygame
import math
import random
from typing import List, Tuple
import time

# Initialize Pygame
pygame.init()

# Constants and Parameters
WINDOW_WIDTH = 800
WINDOW_HEIGHT = 800
FPS = 60

# Colors
BLACK = (0, 0, 0)
BALL_COLORS = [
    (255, 0, 0),    # Red
    (0, 255, 0),    # Green
    (0, 0, 255),    # Blue
    (255, 255, 0),  # Yellow
    (255, 0, 255)   # Magenta
]

# Simulation parameters (adjustable)
GRAVITY = 0.5
FRICTION = 0.99
BALL_RADIUS = 10
ELASTICITY = 0.8
NUM_HEXAGONS = 3
BASE_ROTATION_SPEED = 0.02

class Ball:
    def __init__(self, x: float, y: float, color: Tuple[int, int, int]):
        self.x = x
        self.y = y
        self.vx = random.uniform(-2, 2)
        self.vy = random.uniform(-2, 2)
        self.color = color
        self.radius = BALL_RADIUS

    def update(self):
        # Apply gravity
        self.vy += GRAVITY
        
        # Apply friction
        self.vx *= FRICTION
        self.vy *= FRICTION
        
        # Update position
        self.x += self.vx
        self.y += self.vy

    def draw(self, screen):
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)

class Hexagon:
    def __init__(self, center_x: float, center_y: float, size: float, rotation_speed: float):
        self.center_x = center_x
        self.center_y = center_y
        self.size = size
        self.rotation_speed = rotation_speed
        self.angle = 0
        self.missing_wall = random.randint(0, 5)  # Randomly select missing wall
        
    def get_vertices(self) -> List[Tuple[float, float]]:
        vertices = []
        for i in range(6):
            angle = self.angle + (i * math.pi / 3)
            x = self.center_x + self.size * math.cos(angle)
            y = self.center_y + self.size * math.sin(angle)
            vertices.append((x, y))
        return vertices

    def draw(self, screen):
        vertices = self.get_vertices()
        for i in range(6):
            if i != self.missing_wall or self.size == max([h.size for h in hexagons]):
                start = vertices[i]
                end = vertices[(i + 1) % 6]
                pygame.draw.line(screen, (255, 255, 255), start, end, 2)

    def update(self):
        self.angle += self.rotation_speed

def check_collision(ball: Ball, hexagon: Hexagon) -> bool:
    vertices = hexagon.get_vertices()
    for i in range(6):
        if i == hexagon.missing_wall and hexagon.size != max([h.size for h in hexagons]):
            continue
            
        start = vertices[i]
        end = vertices[(i + 1) % 6]
        
        # Calculate closest point on line segment to ball
        line_vec = (end[0] - start[0], end[1] - start[1])
        ball_to_start = (ball.x - start[0], ball.y - start[1])
        
        line_length = math.sqrt(line_vec[0]**2 + line_vec[1]**2)
        unit_line = (line_vec[0] / line_length, line_vec[1] / line_length)
        
        projection_length = max(0, min(line_length,
            ball_to_start[0] * unit_line[0] + ball_to_start[1] * unit_line[1]))
        
        closest_point = (
            start[0] + unit_line[0] * projection_length,
            start[1] + unit_line[1] * projection_length
        )
        
        # Check distance between ball and closest point
        distance = math.sqrt(
            (ball.x - closest_point[0])**2 + (ball.y - closest_point[1])**2)
        
        if distance <= ball.radius:
            # Calculate reflection vector
            normal = (
                (ball.x - closest_point[0]) / distance,
                (ball.y - closest_point[1]) / distance
            )
            
            # Update ball velocity with reflection and elasticity
            dot_product = (ball.vx * normal[0] + ball.vy * normal[1])
            ball.vx = ELASTICITY * (ball.vx - 2 * dot_product * normal[0])
            ball.vy = ELASTICITY * (ball.vy - 2 * dot_product * normal[1])
            return True
    return False

# Setup display
screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
pygame.display.set_caption("Rotating Hexagons with Bouncing Balls")
clock = pygame.time.Clock()

# Create hexagons
hexagons = []
for i in range(NUM_HEXAGONS):
    size = 150 - i * 40
    rotation_speed = BASE_ROTATION_SPEED * (i + 1)
    hexagon = Hexagon(WINDOW_WIDTH//2, WINDOW_HEIGHT//2, size, rotation_speed)
    hexagons.append(hexagon)

# Create balls
balls = []
for i in range(5):
    ball = Ball(WINDOW_WIDTH//2, WINDOW_HEIGHT//2, BALL_COLORS[i])
    balls.append(ball)

# Main game loop
running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    screen.fill(BLACK)

    # Update and draw hexagons
    for hexagon in hexagons:
        hexagon.update()
        hexagon.draw(screen)

    # Update and draw balls
    for ball in balls:
        ball.update()
        
        # Check collisions with all hexagons
        for hexagon in hexagons:
            check_collision(ball, hexagon)
            
        ball.draw(screen)

    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()
