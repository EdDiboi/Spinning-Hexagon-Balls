import pygame
import math
import random
import sys # For sys.exit()

# --- Parameters (Adjustable) ---
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 900
FPS = 60

# Physics parameters
# Scaled for visual effect in a pixel-based simulation
GRAVITY_STRENGTH = 9.81 * 80  # Pixels per second squared
FRICTION_COEFFICIENT = 0.05   # Damping applied to tangential velocity on collision (0-1)
RESTITUTION = 0.8             # Bounciness (0 = no bounce, 1 = perfect bounce)
WALL_THICKNESS = 5

# Hexagon parameters
NUM_HEXAGONS = 4 # Includes the outermost
HEXAGON_BASE_RADIUS = 80 # Innermost hexagon radius
HEXAGON_RADIUS_STEP = 80 # How much larger each outer hexagon is
HEXAGON_ROTATION_SPEEDS = [
    math.radians(0.5),  # Innermost (radians per frame)
    math.radians(-0.3), # Next
    math.radians(0.2),  # Next
    math.radians(-0.1)  # Outermost
]
HEXAGON_COLORS = [
    (150, 200, 255), # Light Blue
    (255, 150, 200), # Light Pink
    (200, 255, 150), # Light Green
    (255, 200, 150)  # Light Orange
]

# Ball parameters
NUM_BALLS = 5
BALL_RADIUS = 15
BALL_MASS = 1.0 # Used for more realistic physics, though simplified here
BALL_COLORS = [
    (255, 0, 0),    # Red
    (0, 255, 0),    # Green
    (0, 0, 255),    # Blue
    (255, 255, 0),  # Yellow
    (255, 0, 255)   # Magenta
]

# --- Pygame Initialization ---
pygame.init()
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Nested Bouncing Hexagons")
clock = pygame.time.Clock()

# --- Helper Functions ---
def rotate_point(point, center, angle):
    """Rotates a point around a center by a given angle (radians)."""
    ox, oy = center
    px, py = point

    qx = ox + math.cos(angle) * (px - ox) - math.sin(angle) * (py - oy)
    qy = oy + math.sin(angle) * (px - ox) + math.cos(angle) * (py - oy)
    return pygame.math.Vector2(qx, qy)

def dist_point_to_segment(p, a, b):
    """
    Calculates the shortest distance from a point p to a line segment ab.
    Also returns the closest point on the segment and the projection ratio.
    """
    ab = b - a
    if ab.length_squared() == 0: # Handle zero-length segment (a == b)
        return (p - a).length(), a, 0.0

    t = (p - a).dot(ab) / ab.length_squared()
    t = max(0.0, min(1.0, t)) # Clamp t to [0, 1] for segment
    closest_point = a + t * ab
    return (p - closest_point).length(), closest_point, t

# --- Classes ---

class Hexagon:
    def __init__(self, center, radius, color, rotation_speed, index):
        self.center = pygame.math.Vector2(center)
        self.radius = radius
        self.color = color
        self.rotation_speed = rotation_speed # Radians per frame
        self.current_angle = 0.0 # Radians
        self.index = index # For debugging / identification

        # For inner hexagons, choose one missing wall
        self.missing_wall_index = -1
        if index < NUM_HEXAGONS - 1: # All except the outermost
            self.missing_wall_index = random.randint(0, 5)

        # Store vertices, which will be updated each frame based on rotation
        self.rotated_vertices = []
        self._calculate_current_rotated_vertices() # Initial calculation

    def update(self):
        self.current_angle += self.rotation_speed
        self._calculate_current_rotated_vertices()

    def _calculate_current_rotated_vertices(self):
        """Calculates the current vertices based on the rotation."""
        self.rotated_vertices = []
        for i in range(6):
            # Calculate vertex position relative to center, then rotate
            angle_rad = math.radians(60 * i) + self.current_angle
            x = self.center.x + self.radius * math.cos(angle_rad)
            y = self.center.y + self.radius * math.sin(angle_rad)
            self.rotated_vertices.append(pygame.math.Vector2(x, y))

    def get_sides(self):
        """Returns a list of (start_vertex, end_vertex, wall_index) for all sides."""
        sides = []
        for i in range(6):
            start_vertex = self.rotated_vertices[i]
            end_vertex = self.rotated_vertices[(i + 1) % 6]
            sides.append((start_vertex, end_vertex, i)) # Add index of the wall
        return sides

    def draw(self, surface):
        """Draws the hexagon, skipping the missing wall if applicable."""
        if not self.rotated_vertices: # Ensure vertices are calculated
            self._calculate_current_rotated_vertices()
        
        for i in range(6):
            if i == self.missing_wall_index:
                continue # Skip drawing the missing wall

            p1 = self.rotated_vertices[i]
            p2 = self.rotated_vertices[(i + 1) % 6]
            pygame.draw.line(surface, self.color, p1, p2, WALL_THICKNESS)

class Ball:
    def __init__(self, position, radius, color, mass):
        self.position = pygame.math.Vector2(position)
        self.velocity = pygame.math.Vector2(0, 0)
        self.radius = radius
        self.color = color
        self.mass = mass

    def update(self, dt):
        """Applies gravity and updates position based on velocity."""
        # Apply gravity
        self.velocity.y += GRAVITY_STRENGTH * dt
        # Update position
        self.position += self.velocity * dt

    def collide_with_wall(self, wall_start, wall_end, wall_index, dt, hexagon):
        """
        Handles collision with a single wall segment.
        wall_start, wall_end: define the line segment.
        wall_index: index of the wall in the hexagon (for missing wall check).
        dt: time step for physics calculations.
        hexagon: the hexagon object this wall belongs to (for rotation info).
        """
        # Skip collision if this is the missing wall
        if hexagon.missing_wall_index == wall_index:
            return False, None

        # Calculate closest point on the wall segment to the ball's center
        dist, closest_point_on_wall, t = dist_point_to_segment(
            self.position, wall_start, wall_end
        )

        # Check for collision
        if dist < self.radius:
            # Collision detected!
            # Calculate overlap and push ball out of wall
            overlap = self.radius - dist
            # Normal vector from wall towards ball
            if dist == 0: # Avoid division by zero if ball center is exactly on the line
                wall_vec = wall_end - wall_start
                if wall_vec.length_squared() == 0: # If wall is a point
                    wall_normal = pygame.math.Vector2(1, 0) # Arbitrary normal
                else:
                    # Perpendicular to wall, pointing away from center (hacky for points)
                    wall_normal = pygame.math.Vector2(-wall_vec.y, wall_vec.x).normalize()
                    if wall_normal.dot(self.position - hexagon.center) < 0:
                        wall_normal *= -1
            else:
                wall_normal = (self.position - closest_point_on_wall).normalize()
            
            self.position += wall_normal * overlap # Resolve penetration

            # Calculate wall's tangential velocity at the collision point
            # Velocity = omega x r, where r is vector from center of rotation to collision point
            r_vec = closest_point_on_wall - hexagon.center
            # For 2D, tangential velocity is perpendicular to r_vec
            wall_tangential_velocity = pygame.math.Vector2(
                -r_vec.y, r_vec.x
            ).normalize() * (hexagon.rotation_speed / dt) * r_vec.length()
            # Note: (hexagon.rotation_speed / dt) converts rad/frame to rad/second for consistency

            # Resolve collision with moving wall
            # Relative velocity before collision
            v_rel = self.velocity - wall_tangential_velocity

            # Split relative velocity into normal and tangential components
            v_normal = v_rel.dot(wall_normal)
            v_tangent = v_rel - v_normal * wall_normal

            # Apply restitution to normal component and friction to tangential component
            # New normal velocity relative to wall
            v_normal_after = -v_normal * RESTITUTION
            # New tangential velocity relative to wall (apply friction)
            v_tangent_after = v_tangent * (1.0 - FRICTION_COEFFICIENT)

            # Combine back into new relative velocity
            v_rel_after = v_normal_after * wall_normal + v_tangent_after

            # Convert back to absolute velocity of the ball
            self.velocity = v_rel_after + wall_tangential_velocity
            
            return True, closest_point_on_wall
        return False, None

    def draw(self, surface):
        """Draws the ball on the surface."""
        pygame.draw.circle(surface, self.color, (int(self.position.x), int(self.position.y)), self.radius)

# --- Simulation Initialization ---
hexagons = []
balls = []
center = pygame.math.Vector2(SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)

# Create nested hexagons
for i in range(NUM_HEXAGONS):
    radius = HEXAGON_BASE_RADIUS + i * HEXAGON_RADIUS_STEP
    rotation_speed = HEXAGON_ROTATION_SPEEDS[i] if i < len(HEXAGON_ROTATION_SPEEDS) else 0 # Default to 0 if not defined
    color = HEXAGON_COLORS[i] if i < len(HEXAGON_COLORS) else (255, 255, 255)

    hexagon = Hexagon(center, radius, color, rotation_speed, i)
    hexagons.append(hexagon)

# Place balls initially in the innermost hexagon
innermost_hexagon_radius = HEXAGON_BASE_RADIUS
# Spawn balls slightly inside the innermost hexagon
spawn_area_radius = innermost_hexagon_radius * 0.7
for i in range(NUM_BALLS):
    # Random position within a circle at the center of the innermost hexagon
    angle = random.uniform(0, 2 * math.pi)
    distance_from_center = random.uniform(0, spawn_area_radius)
    
    x = center.x + distance_from_center * math.cos(angle)
    y = center.y + distance_from_center * math.sin(angle)

    ball = Ball((x, y), BALL_RADIUS, BALL_COLORS[i], BALL_MASS)
    balls.append(ball)

# --- Main Game Loop ---
running = True
while running:
    dt = clock.tick(FPS) / 1000.0  # Time step in seconds

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # Update hexagons
    for hex_obj in hexagons:
        hex_obj.update()

    # Update balls and handle collisions
    for ball in balls:
        ball.update(dt)

        # Check collision with all walls of all hexagons
        for hex_obj in hexagons:
            for wall_start, wall_end, wall_index in hex_obj.get_sides():
                # Pass the hexagon object itself to the collision function
                ball.collide_with_wall(wall_start, wall_end, wall_index, dt, hex_obj)

    # Drawing
    screen.fill((0, 0, 0)) # Clear screen

    for hex_obj in hexagons:
        hex_obj.draw(screen)

    for ball in balls:
        ball.draw(screen)

    pygame.display.flip() # Update the full display Surface to the screen

pygame.quit()
sys.exit()