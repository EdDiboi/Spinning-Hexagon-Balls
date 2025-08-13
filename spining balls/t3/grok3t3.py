import pygame
import math
import random
from typing import List, Tuple

# Initialize Pygame
pygame.init()

# Screen dimensions
WIDTH = 800
HEIGHT = 800
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Bouncing Balls in Rotating Hexagons")

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
BALL_COLORS = [
    (255, 0, 0),    # Red
    (0, 255, 0),    # Green
    (0, 0, 255),    # Blue
    (255, 255, 0),  # Yellow
    (255, 0, 255),  # Magenta
]
HEX_COLORS = [
    (128, 128, 128),
    (100, 100, 200),
    (200, 100, 100),
    (100, 200, 100),
]

# Adjustable Parameters
GRAVITY = 0.5              # Gravity strength
FRICTION = 0.98            # Friction coefficient (0-1)
BALL_RADIUS = 10
HEX_SIZES = [300, 220, 140, 60]  # Radii of nested hexagons
ROTATION_SPEEDS = [0.02, 0.03, 0.04, 0.05]  # Radians per frame
RESTITUTION = 0.8          # Coefficient of restitution for bounces

# Center of the screen
CENTER_X = WIDTH // 2
CENTER_Y = HEIGHT // 2

class Ball:
    def __init__(self, x: float, y: float, color: Tuple[int, int, int]):
        self.x = x
        self.y = y
        self.vx = random.uniform(-2, 2)
        self.vy = random.uniform(-2, 2)
        self.color = color
        self.radius = BALL_RADIUS

    def update(self):
        self.vy += GRAVITY
        self.x += self.vx
        self.y += self.vy
        self.vx *= FRICTION
        self.vy *= FRICTION

    def draw(self, surface: pygame.Surface):
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.radius)

class Hexagon:
    def __init__(self, radius: float, rotation_speed: float, missing_wall: int = -1):
        self.radius = radius
        self.rotation_speed = rotation_speed
        self.angle = 0
        self.missing_wall = missing_wall  # -1 means no missing wall
        self.vertices = self._calculate_vertices()
        self.walls = self._calculate_walls()

    def _calculate_vertices(self) -> List[Tuple[float, float]]:
        vertices = []
        for i in range(6):
            angle = self.angle + i * math.pi / 3
            x = CENTER_X + self.radius * math.cos(angle)
            y = CENTER_Y + self.radius * math.sin(angle)
            vertices.append((x, y))
        return vertices

    def _calculate_walls(self) -> List[Tuple[Tuple[float, float], Tuple[float, float]]]:
        walls = []
        for i in range(6):
            if i != self.missing_wall:
                walls.append((self.vertices[i], self.vertices[(i + 1) % 6]))
        return walls

    def update(self):
        self.angle += self.rotation_speed
        self.vertices = self._calculate_vertices()
        self.walls = self._calculate_walls()

    def draw(self, surface: pygame.Surface, color: Tuple[int, int, int]):
        for wall in self.walls:
            pygame.draw.line(surface, color, wall[0], wall[1], 3)

def line_circle_collision(
    ball: Ball, p1: Tuple[float, float], p2: Tuple[float, float]
) -> bool:
    x1, y1 = p1
    x2, y2 = p2
    cx, cy = ball.x, ball.y
    r = ball.radius

    dx = x2 - x1
    dy = y2 - y1
    a = dx * dx + dy * dy
    b = 2 * (dx * (x1 - cx) + dy * (y1 - cy))
    c = cx * cx + cy * cy + x1 * x1 + y1 * y1 - 2 * (cx * x1 + cy * y1) - r * r
    discriminant = b * b - 4 * a * c

    if discriminant < 0:
        return False

    t = (-b - math.sqrt(discriminant)) / (2 * a)
    if 0 <= t <= 1:
        return True

    t = (-b + math.sqrt(discriminant)) / (2 * a)
    return 0 <= t <= 1

def handle_collision(ball: Ball, p1: Tuple[float, float], p2: Tuple[float, float]):
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    length = math.sqrt(dx * dx + dy * dy)
    nx = -dy / length
    ny = dx / length

    dot = ball.vx * nx + ball.vy * ny
    ball.vx = (ball.vx - 2 * dot * nx) * RESTITUTION
    ball.vy = (ball.vy - 2 * dot * ny) * RESTITUTION

    # Adjust position to prevent sticking
    mid_x = (p1[0] + p2[0]) / 2
    mid_y = (p1[1] + p2[1]) / 2
    dist_x = ball.x - mid_x
    dist_y = ball.y - mid_y
    dist = math.sqrt(dist_x * dist_x + dist_y * dist_y)
    if dist < ball.radius:
        scale = ball.radius / dist
        ball.x = mid_x + dist_x * scale
        ball.y = mid_y + dist_y * scale

def main():
    clock = pygame.time.Clock()
    running = True

    # Initialize balls in the innermost hexagon
    innermost_radius = HEX_SIZES[-1] * 0.8
    balls = []
    for i in range(5):
        angle = random.uniform(0, 2 * math.pi)
        r = random.uniform(0, innermost_radius)
        x = CENTER_X + r * math.cos(angle)
        y = CENTER_Y + r * math.sin(angle)
        balls.append(Ball(x, y, BALL_COLORS[i]))

    # Initialize hexagons with missing walls for inner ones
    hexagons = []
    for i in range(len(HEX_SIZES)):
        missing_wall = random.randint(0, 5) if i > 0 else -1
        hexagons.append(Hexagon(HEX_SIZES[i], ROTATION_SPEEDS[i], missing_wall))

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        screen.fill(BLACK)

        # Update hexagons
        for hexagon in hexagons:
            hexagon.update()

        # Update and handle collisions for balls
        for ball in balls:
            ball.update()

            # Check collisions with hexagon walls
            for hexagon in hexagons:
                for wall in hexagon.walls:
                    if line_circle_collision(ball, wall[0], wall[1]):
                        handle_collision(ball, wall[0], wall[1])

            # Keep balls within screen bounds
            if ball.x < ball.radius:
                ball.x = ball.radius
                ball.vx = -ball.vx * RESTITUTION
            if ball.x > WIDTH - ball.radius:
                ball.x = WIDTH - ball.radius
                ball.vx = -ball.vx * RESTITUTION
            if ball.y < ball.radius:
                ball.y = ball.radius
                ball.vy = -ball.vy * RESTITUTION
            if ball.y > HEIGHT - ball.radius:
                ball.y = HEIGHT - ball.radius
                ball.vy = -ball.vy * RESTITUTION

            ball.draw(screen)

        # Draw hexagons
        for i, hexagon in enumerate(hexagons):
            hexagon.draw(screen, HEX_COLORS[i])

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()

if __name__ == "__main__":
    main()