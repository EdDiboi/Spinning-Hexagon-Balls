# simulation.py
import pygame
import math
import random

# Adjustable parameters
NUM_HEXAGONS = 3  # Total number of hexagons (at least 2 for nesting)
HEXAGON_SIZES = [200, 150, 100]  # Radii of hexagons (outermost to innermost)
ROTATION_SPEEDS = [0.01, 0.02, 0.03]  # Rotation speeds in radians per frame
GRAVITY_STRENGTH = 0.1  # Downward acceleration
FRICTION_LEVEL = 0.99  # Velocity damping factor (0.9-1.0 for sliding friction)
BALL_RADIUS = 10  # Radius of each ball
NUM_BALLS = 5  # Number of balls
BALL_COLORS = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255)]  # Colors for balls

# Initialize Pygame
pygame.init()
WIDTH, HEIGHT = 800, 600  # Window size
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Bouncing Balls in Rotating Hexagons")
clock = pygame.time.Clock()
FPS = 60

class Hexagon:
    def __init__(self, radius, rotation_speed, has_missing_wall=False):
        self.radius = radius
        self.rotation_speed = rotation_speed
        self.angle = 0  # Initial rotation angle
        self.has_missing_wall = has_missing_wall
        self.missing_side = random.randint(0, 5) if has_missing_wall else None
        self.center = (WIDTH // 2, HEIGHT // 2)  # Center of screen

    def get_points(self):
        points = []
        for i in range(6):  # Hexagon has 6 sides
            if self.has_missing_wall and i == self.missing_side:
                continue  # Skip the missing side
            angle = self.angle + i * (2 * math.pi / 6)
            x = self.center[0] + self.radius * math.cos(angle)
            y = self.center[1] + self.radius * math.sin(angle)
            points.append((x, y))
        return points

    def update(self):
        self.angle += self.rotation_speed

    def draw(self, screen):
        points = self.get_points()
        if len(points) >= 3:  # Only draw if we have at least a triangle
            pygame.draw.polygon(screen, (255, 255, 255), points, 1)  # White outline

class Ball:
    def __init__(self, color, initial_pos):
        self.pos = initial_pos  # (x, y)
        self.vel = [random.uniform(-2, 2), random.uniform(-2, 2)]  # Initial velocity
        self.acc = [0, GRAVITY_STRENGTH]  # Acceleration (x: 0, y: gravity)
        self.angular_vel = 0  # Initial angular velocity
        self.color = color
        self.radius = BALL_RADIUS

    def update(self):
        # Apply gravity and friction
        self.vel[0] *= FRICTION_LEVEL  # Friction on x-axis
        self.vel[1] *= FRICTION_LEVEL  # Friction on y-axis
        self.vel[0] += self.acc[0]
        self.vel[1] += self.acc[1]
        self.pos[0] += self.vel[0]
        self.pos[1] += self.vel[1]

        # Boundary checks (screen edges)
        if self.pos[0] - self.radius < 0:
            self.pos[0] = self.radius
            self.vel[0] *= -0.8  # Bounce with energy loss
            self.angular_vel += 1  # Add angular momentum
        elif self.pos[0] + self.radius > WIDTH:
            self.pos[0] = WIDTH - self.radius
            self.vel[0] *= -0.8
            self.angular_vel -= 1

        if self.pos[1] - self.radius < 0:
            self.pos[1] = self.radius
            self.vel[1] *= -0.8
            self.angular_vel += 1
        elif self.pos[1] + self.radius > HEIGHT:
            self.pos[1] = HEIGHT - self.radius
            self.vel[1] *= -0.8
            self.angular_vel -= 1

    def draw(self, screen):
        pygame.draw.circle(screen, self.color, (int(self.pos[0]), int(self.pos[1])), self.radius)

    def check_collision(self, hexagon):
        points = hexagon.get_points()
        for i in range(len(points)):
            next_i = (i + 1) % len(points)  # Wrap around
            line_start = points[i]
            line_end = points[next_i]

            # Line-circle collision detection
            dx = line_end[0] - line_start[0]
            dy = line_end[1] - line_start[1]
            fx = self.pos[0] - line_start[0]
            fy = self.pos[1] - line_start[1]
            a = dx * dx + dy * dy
            b = 2 * (fx * dx + fy * dy)
            c = fx * fx + fy * fy - self.radius * self.radius

            discriminant = b * b - 4 * a * c
            if discriminant >= 0:
                # Collision possible; resolve it
                distance = math.sqrt((self.pos[0] - line_start[0])**2 + (self.pos[1] - line_start[1])**2)
                if distance < self.radius + hexagon.radius:  # Approximate overlap
                    # Simple reflection based on normal of the line
                    normal = [-(line_end[1] - line_start[1]), line_end[0] - line_start[0]]
                    norm_len = math.sqrt(normal[0]**2 + normal[1]**2)
                    normal = [normal[0] / norm_len, normal[1] / norm_len]

                    # Reflect velocity
                    dot_prod = self.vel[0] * normal[0] + self.vel[1] * normal[1]
                    self.vel[0] -= 2 * dot_prod * normal[0]
                    self.vel[1] -= 2 * dot_prod * normal[1]

                    # Add angular momentum based on collision angle and hexagon rotation
                    self.angular_vel += hexagon.rotation_speed * 5  # Arbitrary factor for effect

# Create hexagons and balls
hexagons = []
for i in range(NUM_HEXAGONS):
    has_missing_wall = i < NUM_HEXAGONS - 1  # All except outermost
    hexagons.append(Hexagon(HEXAGON_SIZES[i], ROTATION_SPEEDS[i], has_missing_wall))

# Place balls in innermost hexagon
innermost_center = hexagons[-1].center
balls = []
for i in range(NUM_BALLS):
    # Random position inside innermost hexagon
    angle = random.uniform(0, 2 * math.pi)
    distance = random.uniform(0, hexagons[-1].radius * 0.5)  # Start near center
    x = innermost_center[0] + distance * math.cos(angle)
    y = innermost_center[1] + distance * math.sin(angle)
    balls.append(Ball(BALL_COLORS[i], [x, y]))

# Main loop
running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # Update
    for hexagon in hexagons:
        hexagon.update()

    for ball in balls:
        ball.update()
        for hexagon in hexagons:
            ball.check_collision(hexagon)

    # Draw
    screen.fill((0, 0, 0))  # Black background
    for hexagon in hexagons:
        hexagon.draw(screen)
    for ball in balls:
        ball.draw(screen)

    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()