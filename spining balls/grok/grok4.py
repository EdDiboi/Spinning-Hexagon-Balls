import pygame
from pygame.locals import *
import math
import random

# Adjustable parameters
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 800
CENTER = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
GRAVITY = 500  # Gravity strength (pixels/s^2)
FRICTION = 0.5  # Friction coefficient
NUM_HEXAGONS = 3
HEX_SIZES = [100, 200, 300]  # Hexagon radii (distance from center to vertex)
ROT_SPEEDS = [0.5, -0.3, 0.2]  # Rotation speeds (radians/second, can be negative for opposite direction)
BALL_RADIUS = 10
BALL_COLORS = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255)]
NUM_BALLS = 5

# Randomly select missing walls for inner hexagons
missing_sides = [random.randint(0, 5) for _ in range(NUM_HEXAGONS - 1)]

class Ball:
    def __init__(self, pos, color):
        self.pos = pygame.Vector2(pos)
        self.vel = pygame.Vector2(0, 0)
        self.color = color
        self.radius = BALL_RADIUS

def generate_hex_vertices(radius, angle):
    vertices = []
    for i in range(6):
        theta = angle + i * math.pi / 3
        x = CENTER[0] + radius * math.cos(theta)
        y = CENTER[1] + radius * math.sin(theta)
        vertices.append((x, y))
    return vertices

def handle_collision(ball, p1, p2, omega):
    a = pygame.Vector2(p1)
    b = pygame.Vector2(p2)
    c = ball.pos
    ab = b - a
    len_ab = ab.length()
    if len_ab == 0:
        return False
    ab_unit = ab / len_ab
    ac = c - a
    t = ac.dot(ab_unit)
    t = max(0, min(len_ab, t))
    closest = a + t * ab_unit
    cc = c - closest
    dist = cc.length()
    if dist >= ball.radius or dist == 0:
        return False
    penetration = ball.radius - dist
    n = cc / dist  # Unit normal towards ball
    # Resolve penetration
    ball.pos += n * penetration
    # Compute wall velocity
    center = pygame.Vector2(CENTER)
    r_vec = closest - center
    v_wall = pygame.Vector2(-omega * r_vec.y, omega * r_vec.x)
    v_ball = ball.vel
    rel_v = v_ball - v_wall
    rel_n = rel_v.dot(n)
    if rel_n >= 0:
        return True  # Penetrated but separating
    # Normal elastic response
    ball.vel -= 2 * rel_n * n
    # Friction
    rel_t = rel_v - rel_n * n
    rel_t_mag = rel_t.length()
    if rel_t_mag > 1e-6:
        unit_t = rel_t / rel_t_mag
        impact_speed = -rel_n
        max_fric = FRICTION * 2 * impact_speed
        fric_mag = min(rel_t_mag, max_fric)
        ball.vel -= fric_mag * unit_t
    return True

# Initialize Pygame
pygame.init()
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Bouncing Balls in Rotating Hexagons")
clock = pygame.time.Clock()

# Create balls inside the innermost hexagon
balls = []
innermost_radius = HEX_SIZES[0] - BALL_RADIUS - 10  # Approximate safe radius
for i in range(NUM_BALLS):
    angle = random.uniform(0, 2 * math.pi)
    r = random.uniform(0, innermost_radius)
    x = CENTER[0] + r * math.cos(angle)
    y = CENTER[1] + r * math.sin(angle)
    balls.append(Ball((x, y), BALL_COLORS[i]))

angles = [0.0 for _ in range(NUM_HEXAGONS)]
running = True

while running:
    dt = clock.tick(60) / 1000.0
    for event in pygame.event.get():
        if event.type == QUIT:
            running = False

    # Update hexagon rotation angles
    for i in range(NUM_HEXAGONS):
        angles[i] += ROT_SPEEDS[i] * dt

    # Update balls
    for ball in balls:
        # Apply gravity
        ball.vel.y += GRAVITY * dt
        # Move ball
        ball.pos += ball.vel * dt
        # Check collisions with all walls
        for i in range(NUM_HEXAGONS):
            verts = generate_hex_vertices(HEX_SIZES[i], angles[i])
            miss = missing_sides[i] if i < NUM_HEXAGONS - 1 else -1
            for j in range(6):
                if j == miss:
                    continue
                p1 = verts[j]
                p2 = verts[(j + 1) % 6]
                handle_collision(ball, p1, p2, ROT_SPEEDS[i])

    # Draw everything
    screen.fill((0, 0, 0))
    # Draw hexagon walls
    for i in range(NUM_HEXAGONS):
        verts = generate_hex_vertices(HEX_SIZES[i], angles[i])
        miss = missing_sides[i] if i < NUM_HEXAGONS - 1 else -1
        for j in range(6):
            if j == miss:
                continue
            p1 = verts[j]
            p2 = verts[(j + 1) % 6]
            pygame.draw.line(screen, (255, 255, 255), p1, p2, 2)
    # Draw balls
    for ball in balls:
        pygame.draw.circle(screen, ball.color, (int(ball.pos.x), int(ball.pos.y)), ball.radius)
    pygame.display.flip()

pygame.quit()