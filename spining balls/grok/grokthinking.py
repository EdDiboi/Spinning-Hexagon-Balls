import asyncio
import platform
import pygame
import numpy as np
import random
import math

# Adjustable Parameters
FPS = 60
WINDOW_WIDTH = 800
WINDOW_HEIGHT = 600
GRAVITY = 100  # pixels per second squared
FRICTION = 0.1
BALL_RADIUS = 10
NUM_BALLS = 5
NUM_HEXAGONS = 3
HEXAGON_SIZES = [300, 200, 100]  # Sizes from outer to inner
ROTATION_SPEEDS = [0.1, 0.2, 0.3]  # Radians per second, outer to inner

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
BALL_COLORS = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255)]

# Hexagon Class
class Hexagon:
    def __init__(self, center, size, rotation_speed, missing_side=None):
        self.center = np.array(center, dtype=float)
        self.size = size
        self.rotation_speed = rotation_speed
        self.rotation_angle = 0
        self.missing_side = missing_side

    def get_vertices(self):
        vertices = []
        for i in range(6):
            angle = 2 * np.pi * i / 6 + self.rotation_angle
            x = self.center[0] + self.size * np.cos(angle)
            y = self.center[1] + self.size * np.sin(angle)
            vertices.append(np.array([x, y]))
        return vertices

    def get_walls(self):
        vertices = self.get_vertices()
        walls = []
        for i in range(6):
            if i != self.missing_side:
                wall = (vertices[i], vertices[(i + 1) % 6])
                walls.append(wall)
        return walls

    def update(self, dt):
        self.rotation_angle += self.rotation_speed * dt

# Ball Class
class Ball:
    def __init__(self, position, velocity, color, radius):
        self.position = np.array(position, dtype=float)
        self.velocity = np.array(velocity, dtype=float)
        self.color = color
        self.radius = radius

    def update(self, dt, gravity, friction):
        # Apply gravity
        self.velocity[1] += gravity * dt
        # Apply friction
        speed = np.hypot(*self.velocity)
        if speed > 0:
            friction_force = friction * speed
            self.velocity -= (self.velocity / speed) * friction_force * dt
        # Update position
        self.position += self.velocity * dt

# Helper Functions
def closest_point_on_segment(p, a, b):
    ap = p - a
    ab = b - a
    t = np.dot(ap, ab) / np.dot(ab, ab)
    t = max(0, min(1, t))
    return a + t * ab

def check_collision(ball, wall):
    p = ball.position
    a, b = wall
    closest = closest_point_on_segment(p, a, b)
    distance = np.hypot(*(p - closest))
    if distance < ball.radius:
        return True, closest
    return False, None

def handle_collision(ball, wall, hexagon, contact):
    p1, p2 = wall
    wall_vector = p2 - p1
    n = np.array([-wall_vector[1], wall_vector[0]])
    n = n / np.hypot(*n)  # Normalize
    # Ensure normal points inward
    midpoint = (p1 + p2) / 2
    to_center = hexagon.center - midpoint
    if np.dot(to_center, n) < 0:
        n = -n
    # Wall velocity due to rotation
    r = contact - hexagon.center
    w = hexagon.rotation_speed * np.array([-r[1], r[0]])
    v_rel = ball.velocity - w
    v_rel_new = v_rel - 2 * (np.dot(v_rel, n)) * n
    ball.velocity = v_rel_new + w
    # Adjust position to prevent sticking
    penetration = ball.radius - np.hypot(*(ball.position - contact))
    if penetration > 0:
        ball.position += penetration * n

# Initialize Pygame
pygame.init()
screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
clock = pygame.time.Clock()
center = (WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2)

# Create Hexagons
hexagons = []
for i in range(NUM_HEXAGONS):
    size = HEXAGON_SIZES[i]
    rotation_speed = ROTATION_SPEEDS[i]
    missing_side = random.randint(0, 5) if i < NUM_HEXAGONS - 1 else None
    hexagons.append(Hexagon(center, size, rotation_speed, missing_side))

# Create Balls
balls = []
for _ in range(NUM_BALLS):
    r = random.uniform(0, HEXAGON_SIZES[-1] * 0.8)
    theta = random.uniform(0, 2 * np.pi)
    x = center[0] + r * np.cos(theta)
    y = center[1] + r * np.sin(theta)
    vx = random.uniform(-50, 50)
    vy = random.uniform(-50, 50)
    color = BALL_COLORS[_ % len(BALL_COLORS)]
    balls.append(Ball([x, y], [vx, vy], color, BALL_RADIUS))

def setup():
    pygame.display.set_caption("Rotating Hexagons Simulation")

def update_loop():
    dt = clock.tick(FPS) / 1000.0

    # Handle events
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            raise SystemExit

    # Update hexagons
    for hexagon in hexagons:
        hexagon.update(dt)

    # Get all walls
    all_walls = []
    for hexagon in hexagons:
        all_walls.extend(hexagon.get_walls())

    # Update balls
    for ball in balls:
        ball.update(dt, GRAVITY, FRICTION)
        for hexagon in hexagons:
            for wall in hexagon.get_walls():
                collided, contact = check_collision(ball, wall)
                if collided:
                    handle_collision(ball, wall, hexagon, contact)

    # Draw
    screen.fill(BLACK)
    for hexagon in hexagons:
        vertices = hexagon.get_vertices()
        for i in range(6):
            if i != hexagon.missing_side or hexagon.missing_side is None:
                pygame.draw.line(screen, WHITE, vertices[i], vertices[(i + 1) % 6], 2)
    for ball in balls:
        pygame.draw.circle(screen, ball.color, ball.position.astype(int), ball.radius)
    pygame.display.flip()

async def main():
    setup()
    while True:
        update_loop()
        await asyncio.sleep(1.0 / FPS)

if platform.system() == "Emscripten":
    asyncio.ensure_future(main())
else:
    if __name__ == "__main__":
        try:
            asyncio.run(main())
        except SystemExit:
            pygame.quit()