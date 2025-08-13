import pygame
import math
import random

# Initialize Pygame
pygame.init()

# Screen parameters
WIDTH, HEIGHT = 800, 800
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Bouncing Balls within Rotating Hexagons")

# Adjustable parameters
GRAVITY = 0.2
FRICTION = 0.98
HEX_SIZE = 100
NUM_HEXAGONS = 5
ROTATION_SPEEDS = [0.01 * (i+1) for i in range(NUM_HEXAGONS)]  # Different speeds
HEX_SIZES = [HEX_SIZE * (i+1) for i in range(NUM_HEXAGONS)]
BALL_COUNT = 5
BALL_RADIUS = 8

# Colors for balls
BALL_COLORS = [
    (255, 0, 0),
    (0, 255, 0),
    (0, 0, 255),
    (255, 255, 0),
    (255, 0, 255)
]

# Hexagon class
class Hexagon:
    def __init__(self, center, size, rotation_speed, parent=None):
        self.center = center
        self.size = size
        self.rotation_speed = rotation_speed
        self.angle = 0
        self.parent = parent
        self.missing_wall = random.randint(0, 5)  # 0 to 5, one wall missing
        self.children = []

        # Calculate vertices
        self.vertices = self.calculate_vertices()

    def calculate_vertices(self):
        vertices = []
        for i in range(6):
            angle_deg = 60 * i + self.angle
            angle_rad = math.radians(angle_deg)
            x = self.center[0] + self.size * math.cos(angle_rad)
            y = self.center[1] + self.size * math.sin(angle_rad)
            vertices.append((x, y))
        return vertices

    def update(self):
        self.angle += self.rotation_speed
        self.vertices = self.calculate_vertices()

    def draw(self, surface):
        # Draw hexagon with one missing wall
        for i in range(6):
            if i == self.missing_wall:
                continue
            start_idx = i
            end_idx = (i + 1) % 6
            if end_idx == self.missing_wall:
                continue
            pygame.draw.line(surface, (200, 200, 200),
                             self.vertices[start_idx],
                             self.vertices[end_idx], 2)

# Ball class
class Ball:
    def __init__(self, position, velocity, color):
        self.position = list(position)
        self.velocity = list(velocity)
        self.color = color

    def update(self):
        # Apply gravity
        self.velocity[1] += GRAVITY
        # Update position
        self.position[0] += self.velocity[0]
        self.position[1] += self.velocity[1]

    def draw(self, surface):
        pygame.draw.circle(surface, self.color,
                           (int(self.position[0]), int(self.position[1])),
                           BALL_RADIUS)

    def handle_collision_with_wall(self, wall_start, wall_end):
        # Check collision with a wall segment
        px, py = self.position
        vx, vy = self.velocity

        # Wall vector
        wx, wy = wall_end[0] - wall_start[0], wall_end[1] - wall_start[1]
        wall_length = math.hypot(wx, wy)
        if wall_length == 0:
            return

        # Project point onto wall
        t = ((px - wall_start[0]) * wx + (py - wall_start[1]) * wy) / (wall_length ** 2)
        t = max(0, min(1, t))
        closest_x = wall_start[0] + t * wx
        closest_y = wall_start[1] + t * wy

        # Distance to closest point
        dist = math.hypot(px - closest_x, py - closest_y)

        if dist <= BALL_RADIUS:
            # Reflect velocity
            # Normal vector
            nx = px - closest_x
            ny = py - closest_y
            norm = math.hypot(nx, ny)
            if norm == 0:
                return
            nx /= norm
            ny /= norm

            # Reflect velocity
            dot = vx * nx + vy * ny
            self.velocity[0] = (vx - 2 * dot * nx) * FRICTION
            self.velocity[1] = (vy - 2 * dot * ny) * FRICTION

            # Move ball out of collision
            overlap = BALL_RADIUS - dist
            self.position[0] += nx * overlap
            self.position[1] += ny * overlap

# Initialize hexagons
hexagons = []

# Center of the outermost hexagon
center_point = (WIDTH // 2, HEIGHT // 2)

# Create nested hexagons
for i in range(NUM_HEXAGONS):
    size = HEX_SIZES[i]
    rotation_speed = ROTATION_SPEEDS[i]
    parent = hexagons[i - 1] if i > 0 else None
    hexagon = Hexagon(center_point, size, rotation_speed, parent)
    hexagons.append(hexagon)

# Generate nested structure
for i in range(1, NUM_HEXAGONS):
    hexagons[i].parent = hexagons[i - 1]
    # For inner hexagons, set missing wall
    hexagons[i].missing_wall = random.randint(0, 5)

# Initialize balls inside the innermost hexagon
balls = []
inner_hex = hexagons[0]
for i in range(BALL_COUNT):
    # Start inside the innermost hexagon
    # Random position near center
    angle = random.uniform(0, 2 * math.pi)
    radius = random.uniform(0, inner_hex.size * 0.5)
    x = inner_hex.center[0] + radius * math.cos(angle)
    y = inner_hex.center[1] + radius * math.sin(angle)
    # Initial velocity
    vx = random.uniform(-2, 2)
    vy = random.uniform(-2, 2)
    ball = Ball((x, y), (vx, vy), BALL_COLORS[i])
    balls.append(ball)

clock = pygame.time.Clock()

# Main loop
running = True
while running:
    clock.tick(60)
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # Update hexagons
    for hexagon in hexagons:
        hexagon.update()

    # Clear screen
    screen.fill((30, 30, 30))

    # Draw hexagons
    for hexagon in hexagons:
        hexagon.draw(screen)

    # Update and draw balls
    for ball in balls:
        ball.update()

        # Check collision with all walls of all hexagons
        for hexagon in hexagons:
            vertices = hexagon.vertices
            for i in range(6):
                if i == hexagon.missing_wall:
                    continue
                start = vertices[i]
                end = vertices[(i + 1) % 6]
                ball.handle_collision_with_wall(start, end)

        # Keep balls within the outer boundary (optional)
        # For simplicity, allow balls to pass through missing walls
        # and stay within the window bounds
        if ball.position[0] < 0 + BALL_RADIUS:
            ball.position[0] = BALL_RADIUS
            ball.velocity[0] *= -1
        elif ball.position[0] > WIDTH - BALL_RADIUS:
            ball.position[0] = WIDTH - BALL_RADIUS
            ball.velocity[0] *= -1
        if ball.position[1] < 0 + BALL_RADIUS:
            ball.position[1] = BALL_RADIUS
            ball.velocity[1] *= -1
        elif ball.position[1] > HEIGHT - BALL_RADIUS:
            ball.position[1] = HEIGHT - BALL_RADIUS
            ball.velocity[1] *= -1

        # Draw ball
        ball.draw(screen)

    pygame.display.flip()

pygame.quit()