import math
import random
import pygame

# Initialize Pygame
pygame.init()

# --- Simulation Parameters ---
WIDTH, HEIGHT = 800, 600
FPS = 60
GRAVITY = 0.2
FRICTION = 0.98
BALL_RADIUS = 10
NUM_BALLS = 5
NUM_HEXAGONS = 5  # Number of nested hexagons
ROTATION_SPEEDS = [0.005, -0.003, 0.007, -0.002, 0.004]  # Radians per frame
HEXAGON_SIZES = [100, 150, 200, 250, 300]  # Distance from center to vertex
MISSING_WALL_CHANCE = 0.15  # Chance of a wall being missing in inner hexagons


# --- Colors ---
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
COLORS = [
    (255, 0, 0),  # Red
    (0, 255, 0),  # Green
    (0, 0, 255),  # Blue
    (255, 255, 0),  # Yellow
    (255, 0, 255),  # Magenta
]


# --- Helper Functions ---
def rotate_point(x, y, angle):
    """Rotates a point around the origin."""
    rotated_x = x * math.cos(angle) - y * math.sin(angle)
    rotated_y = x * math.sin(angle) + y * math.cos(angle)
    return rotated_x, rotated_y


def hexagon_vertices(size, angle, missing_wall_index=None):
    """Generates vertices of a hexagon, optionally with a missing wall."""
    vertices = []
    for i in range(6):
        if missing_wall_index is not None and i == missing_wall_index:
            continue
        angle_i = angle + i * math.pi / 3
        x = size * math.cos(angle_i)
        y = size * math.sin(angle_i)
        vertices.append((x, y))
    return vertices


def draw_hexagon(screen, center_x, center_y, vertices, color, width=2):
    """Draws a hexagon on the screen."""
    points = [(center_x + x, center_y + y) for x, y in vertices]
    for i in range(len(points)):
        pygame.draw.line(
            screen,
            color,
            points[i],
            points[(i + 1) % len(points)],
            width,
        )


# --- Classes ---
class Ball:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.color = color
        self.radius = BALL_RADIUS
        self.velocity_x = 0
        self.velocity_y = 0

    def update(self):
        self.velocity_y += GRAVITY
        self.x += self.velocity_x
        self.y += self.velocity_y
        self.velocity_x *= FRICTION
        self.velocity_y *= FRICTION

    def draw(self, screen):
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)


class Hexagon:
    def __init__(self, size, rotation_speed, missing_wall_index=None):
        self.size = size
        self.rotation_speed = rotation_speed
        self.angle = 0
        self.missing_wall_index = missing_wall_index

    def update(self):
        self.angle += self.rotation_speed

    def get_vertices(self):
        return hexagon_vertices(self.size, self.angle, self.missing_wall_index)

    def check_collision(self, ball):
        vertices = self.get_vertices()
        center_x, center_y = WIDTH // 2, HEIGHT // 2
        for i in range(len(vertices)):
            v1 = vertices[i]
            v2 = vertices[(i + 1) % len(vertices)]
            x1, y1 = v1[0], v1[1]
            x2, y2 = v2[0], v2[1]
            # Translate to the center of the screen
            x1 += center_x
            y1 += center_y
            x2 += center_x
            y2 += center_y
            # Calculate distance from ball to the line
            dx = x2 - x1
            dy = y2 - y1
            if dx == 0 and dy == 0:
                continue  # Skip if the line has zero length.
            segment_length_squared = dx * dx + dy * dy
            if segment_length_squared == 0:
                continue  # Skip if the line has zero length.
            t = ((ball.x - x1) * dx + (ball.y - y1) * dy) / segment_length_squared
            t = max(0, min(1, t))  # Clamp t to the segment
            closest_x = x1 + t * dx
            closest_y = y1 + t * dy
            distance_x = ball.x - closest_x
            distance_y = ball.y - closest_y
            distance = math.sqrt(distance_x * distance_x + distance_y * distance_y)
            if distance < ball.radius:
                # Collision! Calculate the reflected velocity
                normal_x = ball.x - closest_x
                normal_y = ball.y - closest_y
                normal_length = math.sqrt(normal_x * normal_x + normal_y * normal_y)
                if normal_length == 0:
                    continue  # Skip if the normal is zero (ball is at the line's end)
                normal_x /= normal_length
                normal_y /= normal_length
                dot_product = ball.velocity_x * normal_x + ball.velocity_y * normal_y
                ball.velocity_x -= 2 * dot_product * normal_x
                ball.velocity_y -= 2 * dot_product * normal_y
                # Slight offset to prevent sticking
                ball.x += normal_x * 0.1
                ball.y += normal_y * 0.1
                return True  # Indicate a collision

        return False  # No collision


# --- Initialization ---
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Bouncing Balls in Rotating Hexagons")
clock = pygame.time.Clock()

# Create balls
balls = [
    Ball(WIDTH // 2, HEIGHT // 2, COLORS[i % len(COLORS)]) for i in range(NUM_BALLS)
]

# Create hexagons
hexagons = []
for i in range(NUM_HEXAGONS):
    missing_wall_index = (
        random.randint(0, 5) if i < NUM_HEXAGONS - 1 and random.random() < MISSING_WALL_CHANCE else None
    )
    hexagons.append(
        Hexagon(HEXAGON_SIZES[i], ROTATION_SPEEDS[i], missing_wall_index)
    )


# --- Main Loop ---
running = True
while running:
    # --- Event Handling ---
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # --- Update ---
    for ball in balls:
        ball.update()
        # Handle hexagon collisions
        for hexagon in hexagons:
            hexagon.check_collision(ball)
    for hexagon in hexagons:
        hexagon.update()

    # --- Drawing ---
    screen.fill(BLACK)

    # Draw hexagons
    center_x, center_y = WIDTH // 2, HEIGHT // 2
    for hexagon in hexagons:
        vertices = hexagon.get_vertices()
        draw_hexagon(screen, center_x, center_y, vertices, WHITE)

    # Draw balls
    for ball in balls:
        ball.draw(screen)

    # --- Display Update ---
    pygame.display.flip()
    clock.tick(FPS)

# --- Quit ---
pygame.quit()