import pygame
import math
import random

# Initialize Pygame
pygame.init()

# --- Simulation Parameters (Adjustable) ---
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 800
FPS = 60  # Frames per second

GRAVITY_STRENGTH = 9.81 * 50  # Pixels per second squared (scaled for visual effect)
FRICTION_COEFFICIENT = 0.8  # Reduction factor for tangential velocity on collision
RESTITUTION = 0.7  # Bounciness factor (0 = no bounce, 1 = perfect bounce)

NUM_BALLS = 5
BALL_RADIUS = 15
BALL_MASS = 1  # For simplicity, all balls have same mass

# Hexagon parameters (from innermost to outermost)
HEXAGON_SETTINGS = [
    {"radius": 80, "speed": math.radians(50)},  # Innermost
    {"radius": 150, "speed": math.radians(30)},
    {"radius": 250, "speed": math.radians(-20)},
    {"radius": 350, "speed": math.radians(10)},
    {"radius": 450, "speed": math.radians(-5)}, # Outermost
]
HEXAGON_LINE_WIDTH = 3
HEXAGON_CENTER = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (50, 50, 50)
BALL_COLORS = [
    (255, 0, 0),    # Red
    (0, 255, 0),    # Green
    (0, 0, 255),    # Blue
    (255, 255, 0),  # Yellow
    (255, 0, 255),  # Magenta
    (0, 255, 255)   # Cyan (if more balls are added)
]

# Set up the display
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Bouncing Hexagons Simulation")
clock = pygame.time.Clock()

# --- Utility Functions ---

def dist_point_to_segment(px, py, x1, y1, x2, y2):
    """
    Calculates the shortest distance from a point (px, py) to a line segment (x1, y1)-(x2, y2).
    Returns distance and the closest point on the segment.
    """
    line_dx = x2 - x1
    line_dy = y2 - y1
    line_length_sq = line_dx**2 + line_dy**2

    if line_length_sq == 0:  # Segment is a point
        return math.hypot(px - x1, py - y1), (x1, y1)

    t = ((px - x1) * line_dx + (py - y1) * line_dy) / line_length_sq
    t = max(0, min(1, t))  # Clamp t to [0, 1]

    closest_x = x1 + t * line_dx
    closest_y = y1 + t * line_dy

    distance = math.hypot(px - closest_x, py - closest_y)
    return distance, (closest_x, closest_y)

def normalize_vector(vx, vy):
    """Normalizes a 2D vector."""
    length = math.hypot(vx, vy)
    if length == 0:
        return 0, 0
    return vx / length, vy / length

def dot_product(v1x, v1y, v2x, v2y):
    """Calculates the dot product of two 2D vectors."""
    return v1x * v2x + v1y * v2y

# --- Classes ---

class Ball:
    def __init__(self, x, y, radius, color, mass):
        self.x = x
        self.y = y
        self.vx = 0
        self.vy = 0
        self.radius = radius
        self.color = color
        self.mass = mass

    def update(self, dt):
        """Update ball position and apply gravity."""
        self.vy += GRAVITY_STRENGTH * dt
        self.x += self.vx * dt
        self.y += self.vy * dt

    def draw(self, screen):
        """Draw the ball on the screen."""
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), int(self.radius))

class Hexagon:
    def __init__(self, center_x, center_y, outer_radius, rotation_speed, is_outermost=False):
        self.center_x = center_x
        self.center_y = center_y
        self.outer_radius = outer_radius
        self.rotation_speed = rotation_speed  # Radians per second
        self.current_angle = 0  # Current rotation angle in radians
        self.num_sides = 6
        self.is_outermost = is_outermost

        # If not the outermost hexagon, choose a random wall to be missing
        self.missing_wall_index = -1
        if not self.is_outermost:
            self.missing_wall_index = random.randint(0, self.num_sides - 1)

    def update(self, dt):
        """Update the hexagon's rotation angle."""
        self.current_angle += self.rotation_speed * dt
        self.current_angle %= (2 * math.pi) # Keep angle within 0 to 2*PI

    def get_vertices(self):
        """Calculate and return the current vertices of the hexagon."""
        vertices = []
        for i in range(self.num_sides):
            angle = self.current_angle + i * (2 * math.pi / self.num_sides)
            x = self.center_x + self.outer_radius * math.cos(angle)
            y = self.center_y + self.outer_radius * math.sin(angle)
            vertices.append((x, y))
        return vertices

    def get_walls(self):
        """
        Returns a list of wall segments. Each segment is (p1, p2, normal_vector).
        'p1' and 'p2' are (x, y) tuples. 'normal_vector' is normalized (nx, ny).
        Missing wall is excluded.
        """
        walls = []
        vertices = self.get_vertices()
        for i in range(self.num_sides):
            if i == self.missing_wall_index:
                continue # Skip the missing wall

            p1 = vertices[i]
            p2 = vertices[(i + 1) % self.num_sides]

            # Calculate normal vector (pointing outwards)
            dx = p2[0] - p1[0]
            dy = p2[1] - p1[1]
            # Perpendicular vector: (-dy, dx) or (dy, -dx)
            # We want the normal pointing *outwards* from the polygon
            # For counter-clockwise vertices, normal is (-dy, dx)
            # To ensure it's outwards, we can check a test point (e.g., center)
            # However, for a convex polygon, if vertices are CCW, (-dy, dx) is the outward normal.
            normal_x = -dy
            normal_y = dx
            normal_x, normal_y = normalize_vector(normal_x, normal_y)

            # A simple check to ensure normal points outwards from the center
            # Vector from center to midpoint of wall
            mid_x = (p1[0] + p2[0]) / 2
            mid_y = (p1[1] + p2[1]) / 2
            vec_to_mid_x = mid_x - self.center_x
            vec_to_mid_y = mid_y - self.center_y

            # If dot product of normal and vector_to_mid is negative, normal points inwards, flip it
            if dot_product(normal_x, normal_y, vec_to_mid_x, vec_to_mid_y) < 0:
                normal_x *= -1
                normal_y *= -1

            walls.append((p1, p2, (normal_x, normal_y)))
        return walls

    def draw(self, screen):
        """Draw the hexagon walls."""
        vertices = self.get_vertices()
        for i in range(self.num_sides):
            if i == self.missing_wall_index:
                continue # Skip drawing the missing wall

            p1 = vertices[i]
            p2 = vertices[(i + 1) % self.num_sides]
            pygame.draw.line(screen, GRAY, (int(p1[0]), int(p1[1])), (int(p2[0]), int(p2[1])), HEXAGON_LINE_WIDTH)

# --- Collision Logic ---

def resolve_ball_wall_collision(ball, wall_p1, wall_p2, wall_normal, hexagon):
    """
    Resolves collision between a ball and a single wall, accounting for wall rotation.
    """
    # 1. Get closest point on wall to ball center
    dist, closest_point = dist_point_to_segment(ball.x, ball.y, wall_p1[0], wall_p1[1], wall_p2[0], wall_p2[1])

    if dist < ball.radius:
        # Penetration depth
        penetration = ball.radius - dist

        # Position correction: Move ball out of the wall
        ball.x += wall_normal[0] * penetration
        ball.y += wall_normal[1] * penetration

        # Calculate tangential velocity of the wall at the point of collision
        # Vector from hexagon center to collision point
        r_to_collision_x = closest_point[0] - hexagon.center_x
        r_to_collision_y = closest_point[1] - hexagon.center_y

        # Tangential velocity of wall: perpendicular to r_to_collision, magnitude |omega| * |r_to_collision|
        # (omega_z * -r_y, omega_z * r_x) for 2D, assuming omega is around Z axis
        wall_tangent_vx = -hexagon.rotation_speed * r_to_collision_y
        wall_tangent_vy = hexagon.rotation_speed * r_to_collision_x

        # Relative velocity of the ball with respect to the wall
        v_rel_x = ball.vx - wall_tangent_vx
        v_rel_y = ball.vy - wall_tangent_vy

        # Component of relative velocity along the normal (collision direction)
        normal_speed = dot_product(v_rel_x, v_rel_y, wall_normal[0], wall_normal[1])

        # If already moving away from the wall, do not apply impulse
        if normal_speed > 0:
            return

        # Calculate impulse magnitude along the normal
        # Simplified impulse calculation assuming infinite wall mass
        impulse_magnitude_n = -(1 + RESTITUTION) * normal_speed

        # Apply normal impulse to ball's velocity
        ball.vx += impulse_magnitude_n * wall_normal[0]
        ball.vy += impulse_magnitude_n * wall_normal[1]

        # Calculate tangential component of relative velocity
        v_tangent_x = v_rel_x - normal_speed * wall_normal[0]
        v_tangent_y = v_rel_y - normal_speed * wall_normal[1]

        # Apply friction along the tangential component
        tangent_speed = math.hypot(v_tangent_x, v_tangent_y)
        if tangent_speed > 0:
            friction_force = -FRICTION_COEFFICIENT * impulse_magnitude_n # Coulomb friction model
            if abs(friction_force) > tangent_speed: # Ensure friction doesn't reverse tangential motion
                friction_force = -tangent_speed

            friction_unit_x = v_tangent_x / tangent_speed
            friction_unit_y = v_tangent_y / tangent_speed

            ball.vx += friction_force * friction_unit_x
            ball.vy += friction_force * friction_unit_y

# --- Main Simulation Setup ---

# Create hexagons
hexagons = []
for i, setting in enumerate(HEXAGON_SETTINGS):
    is_outermost = (i == len(HEXAGON_SETTINGS) - 1)
    hexagons.append(Hexagon(HEXAGON_CENTER[0], HEXAGON_CENTER[1],
                            setting["radius"], setting["speed"], is_outermost))

# Create balls
balls = []
# Place balls randomly within the innermost hexagon's approximate bounds
innermost_hex_radius = HEXAGON_SETTINGS[0]["radius"]
for i in range(NUM_BALLS):
    # Random position within a circle to approximate innermost hexagon
    angle = random.uniform(0, 2 * math.pi)
    dist = random.uniform(0, innermost_hex_radius - BALL_RADIUS)
    start_x = HEXAGON_CENTER[0] + dist * math.cos(angle)
    start_y = HEXAGON_CENTER[1] + dist * math.sin(angle)

    balls.append(Ball(start_x, start_y, BALL_RADIUS, BALL_COLORS[i % len(BALL_COLORS)], BALL_MASS))

# --- Game Loop ---
running = True
while running:
    dt = clock.tick(FPS) / 1000.0  # Time since last frame in seconds

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # Update physics
    for ball in balls:
        ball.update(dt)

    for hexagon in hexagons:
        hexagon.update(dt)
        walls = hexagon.get_walls()
        for wall_p1, wall_p2, wall_normal in walls:
            resolve_ball_wall_collision(ball, wall_p1, wall_p2, wall_normal, hexagon)


    # Drawing
    screen.fill(BLACK) # Clear screen

    for hexagon in hexagons:
        hexagon.draw(screen)

    for ball in balls:
        ball.draw(screen)

    pygame.display.flip() # Update the full display Surface to the screen

pygame.quit()
