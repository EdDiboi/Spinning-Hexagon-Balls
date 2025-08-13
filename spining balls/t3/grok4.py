import pygame
import math
import random
import sys

# Adjustable parameters
GRAVITY = 980.0  # pixels per second squared
FRICTION = 0.1   # air friction coefficient per second
NUM_HEXAGONS = 3
HEXAGON_RADII = [100, 200, 300]  # radii for nested hexagons
ROTATION_SPEEDS = [0.5, -0.3, 0.7]  # radians per second, can be negative for direction
BALL_RADIUS = 10
BALL_COLORS = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255)]
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600

# Initialize Pygame
pygame.init()
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Bouncing Balls in Rotating Hexagons")
clock = pygame.time.Clock()
center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)

# Initialize angles and missing sides
angles = [0.0] * NUM_HEXAGONS
missing_sides = [random.randint(0, 5) for _ in range(NUM_HEXAGONS - 1)]
missing_sides.append(-1)  # Outermost has no missing side

# Ball class
class Ball:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.vx = 0.0
        self.vy = 0.0
        self.radius = BALL_RADIUS
        self.color = color

# Create balls inside innermost hexagon
balls = []
innermost_radius = HEXAGON_RADII[0] - BALL_RADIUS
for color in BALL_COLORS:
    ang = random.random() * 2 * math.pi
    r = random.random() * innermost_radius
    x = center[0] + r * math.cos(ang)
    y = center[1] + r * math.sin(ang)
    balls.append(Ball(x, y, color))

# Function to get hexagon points
def get_hexagon_points(center, radius, angle):
    points = []
    for i in range(6):
        theta = angle + i * (2 * math.pi / 6)
        px = center[0] + radius * math.cos(theta)
        py = center[1] + radius * math.sin(theta)
        points.append((px, py))
    return points

# Function to get walls for a hexagon
def get_walls(i):
    points = get_hexagon_points(center, HEXAGON_RADII[i], angles[i])
    walls = []
    missing = missing_sides[i]
    for j in range(6):
        if j != missing:
            p1 = points[j]
            p2 = points[(j + 1) % 6]
            walls.append((p1, p2))
    return walls

# Main loop
running = True
while running:
    dt = clock.tick(60) / 1000.0  # Time step in seconds

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # Update hexagon angles
    for i in range(NUM_HEXAGONS):
        angles[i] += ROTATION_SPEEDS[i] * dt

    # Collect all walls with their rotation speeds
    all_walls = []
    for i in range(NUM_HEXAGONS):
        walls = get_walls(i)
        for w in walls:
            all_walls.append((w[0], w[1], ROTATION_SPEEDS[i]))

    # Update balls
    for ball in balls:
        # Apply gravity
        ball.vy += GRAVITY * dt

        # Apply air friction
        speed = math.sqrt(ball.vx**2 + ball.vy**2)
        if speed > 0:
            factor = 1 - FRICTION * dt
            ball.vx *= factor
            ball.vy *= factor

        # Update position
        ball.x += ball.vx * dt
        ball.y += ball.vy * dt

    # Handle collisions
    for ball in balls:
        for wall in all_walls:
            p1, p2, omega = wall
            dx = p2[0] - p1[0]
            dy = p2[1] - p1[1]
            len_sq = dx**2 + dy**2
            if len_sq == 0:
                continue

            # Parameter t for closest point
            t = ((ball.x - p1[0]) * dx + (ball.y - p1[1]) * dy) / len_sq
            t = max(0, min(1, t))

            # Closest point
            cx = p1[0] + t * dx
            cy = p1[1] + t * dy

            # Distance to ball center
            distx = ball.x - cx
            disty = ball.y - cy
            dist_sq = distx**2 + disty**2
            if dist_sq > ball.radius**2 or dist_sq == 0:
                continue
            dist = math.sqrt(dist_sq)

            # Unit normal from closest to ball
            nx = distx / dist
            ny = disty / dist

            # Resolve penetration
            depth = ball.radius - dist
            ball.x += nx * depth
            ball.y += ny * depth

            # Compute wall velocity at contact point
            rx = cx - center[0]
            ry = cy - center[1]
            v_wall_x = -omega * ry
            v_wall_y = omega * rx

            # Relative velocity
            v_rel_x = ball.vx - v_wall_x
            v_rel_y = ball.vy - v_wall_y

            # Dot product with normal
            dot = v_rel_x * nx + v_rel_y * ny

            # Reflect velocity (elastic collision with moving wall)
            ball.vx -= 2 * dot * nx
            ball.vy -= 2 * dot * ny

    # Draw everything
    screen.fill((0, 0, 0))
    # Draw walls
    for wall in all_walls:
        p1, p2, _ = wall
        pygame.draw.line(screen, (255, 255, 255), (int(p1[0]), int(p1[1])), (int(p2[0]), int(p2[1])), 2)
    # Draw balls
    for ball in balls:
        pygame.draw.circle(screen, ball.color, (int(ball.x), int(ball.y)), ball.radius)
    pygame.display.flip()

pygame.quit()
sys.exit()