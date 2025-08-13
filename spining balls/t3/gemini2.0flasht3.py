import pygame
import random
import math

# Initialize Pygame
pygame.init()

# Screen dimensions
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Rotating Hexagons and Bouncing Balls")

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)
MAGENTA = (255, 0, 255)

BALL_COLORS = [RED, GREEN, BLUE, YELLOW, MAGENTA]

# Adjustable parameters
GRAVITY = 0.1
FRICTION = 0.01
ROTATION_SPEEDS = [0.01, 0.02, 0.03, 0.04, 0.05]  # Radians per frame
HEXAGON_SIZES = [50, 100, 150, 200, 250]
NUMBER_OF_HEXAGONS = len(HEXAGON_SIZES)

# Ball properties
BALL_RADIUS = 10
NUMBER_OF_BALLS = len(BALL_COLORS)


class Ball:

    def __init__(self, x, y, radius, color):
        self.x = x
        self.y = y
        self.radius = radius
        self.color = color
        self.velocity_x = random.uniform(-2, 2)
        self.velocity_y = random.uniform(-2, 2)

    def update(self):
        # Apply gravity
        self.velocity_y += GRAVITY

        # Apply friction
        self.velocity_x *= (1 - FRICTION)
        self.velocity_y *= (1 - FRICTION)

        # Update position
        self.x += self.velocity_x
        self.y += self.velocity_y

    def draw(self, screen):
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)),
                           self.radius)


class Hexagon:

    def __init__(self, x, y, size, rotation_speed):
        self.x = x
        self.y = y
        self.size = size
        self.rotation = 0
        self.rotation_speed = rotation_speed
        self.missing_wall = None

    def rotate(self):
        self.rotation += self.rotation_speed

    def define_points(self):
        points = []
        for i in range(6):
            angle_rad = math.radians(60 * i) + self.rotation
            x = self.x + self.size * math.cos(angle_rad)
            y = self.y + self.size * math.sin(angle_rad)
            points.append((x, y))
        return points

    def draw(self, screen, has_missing_wall=False):
        points = self.define_points()

        for i in range(6):
            if (has_missing_wall and self.missing_wall is not None
                    and i == self.missing_wall):
                continue  # Skip drawing the missing wall

            start_point = points[i]
            end_point = points[(i + 1) % 6]  # Connect to the next point

            pygame.draw.line(screen, WHITE, start_point, end_point, 2)


# Initialize hexagons and balls
hexagons = []
for i in range(NUMBER_OF_HEXAGONS):
    hexagon = Hexagon(WIDTH // 2, HEIGHT // 2, HEXAGON_SIZES[i],
                      ROTATION_SPEEDS[i])
    if i > 0:
        hexagon.missing_wall = random.randint(0, 5)  # Assign a missing wall
    hexagons.append(hexagon)

balls = []
for i in range(NUMBER_OF_BALLS):
    # Start the balls in the center
    ball = Ball(WIDTH // 2 + random.uniform(-10, 10),
                HEIGHT // 2 + random.uniform(-10, 10), BALL_RADIUS,
                BALL_COLORS[i])
    balls.append(ball)


def check_ball_hexagon_collision(ball, hexagon):
    points = hexagon.define_points()
    for i in range(6):
        start_point = points[i]
        end_point = points[(i + 1) % 6]

        # Calculate distance from ball to the line segment
        distance = point_line_distance(ball.x, ball.y, start_point, end_point)

        if distance <= ball.radius:
            # Collision detected! Reflect the ball's velocity
            normal_x = end_point[1] - start_point[1]
            normal_y = start_point[0] - end_point[0]
            normal_length = math.sqrt(normal_x**2 + normal_y**2)
            normal_x /= normal_length
            normal_y /= normal_length

            dot_product = ball.velocity_x * normal_x + ball.velocity_y * normal_y
            ball.velocity_x -= 2 * dot_product * normal_x
            ball.velocity_y -= 2 * dot_product * normal_y
            return


def point_line_distance(x, y, line_point1, line_point2):
    """Calculates the distance from a point to a line segment."""
    x1, y1 = line_point1
    x2, y2 = line_point2

    dx = x2 - x1
    dy = y2 - y1

    if dx == 0 and dy == 0:
        # Line is just a point; return distance to that point
        return math.sqrt((x - x1)**2 + (y - y1)**2)

    t = ((x - x1) * dx + (y - y1) * dy) / (dx**2 + dy**2)

    t = max(0, min(1, t))  # Clamp t to be within the segment

    closest_x = x1 + t * dx
    closest_y = y1 + t * dy

    return math.sqrt((x - closest_x)**2 + (y - closest_y)**2)


# Game loop
running = True
clock = pygame.time.Clock()

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # Update game logic
    for hexagon in hexagons:
        hexagon.rotate()

    for ball in balls:
        ball.update()

        # Check collisions with hexagons, starting from the innermost
        for i, hexagon in enumerate(hexagons):
            check_ball_hexagon_collision(ball, hexagon)

    # Keep balls within the outermost hexagon (crude containment)
    outer_hexagon_size = HEXAGON_SIZES[-1]
    center_x, center_y = WIDTH // 2, HEIGHT // 2
    distance_from_center = math.sqrt(
        (balls[0].x - center_x)**2 + (balls[0].y - center_y)**2)
    if distance_from_center > outer_hexagon_size:
        # Push balls back towards the center by reversing their velocities
        for ball in balls:
            ball.velocity_x *= -0.5  # Damping to prevent infinite bounce
            ball.velocity_y *= -0.5

    # Drawing
    screen.fill(BLACK)  # Clear the screen

    # Draw hexagons (outermost first, so inner ones are on top)
    for i in range(NUMBER_OF_HEXAGONS - 1, -1, -1):
        has_missing_wall = i > 0  # All but the outermost have a missing wall
        hexagons[i].draw(screen, has_missing_wall)

    for ball in balls:
        ball.draw(screen)

    pygame.display.flip()  # Update the display

    clock.tick(60)  # Limit frame rate to 60 FPS

pygame.quit()