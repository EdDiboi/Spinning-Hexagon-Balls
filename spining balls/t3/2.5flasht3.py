import pygame
import math
import random

# --- Simulation Parameters ---
WIDTH, HEIGHT = 800, 800
FPS = 60

# Physics parameters
GRAVITY_STRENGTH = 0.5  # px/frame^2
FRICTION_LEVEL = 0.99   # Multiplier for velocity (0.99 means 1% velocity loss per frame)
BOUNCE_COEFFICIENT = 0.8 # How much energy is retained after a bounce (1.0 is perfectly elastic)

# Hexagon parameters
NUM_HEXAGONS = 4        # Number of nested hexagons
HEXAGON_BASE_RADIUS = 70 # Radius of the innermost hexagon
HEXAGON_SPACING = 60    # Distance between hexagon layers
ROTATION_SPEEDS = [0.005, -0.008, 0.003, -0.006] # Radians per frame for each hexagon (outer to inner)

# Ball parameters
NUM_BALLS = 5
BALL_RADIUS = 10
BALL_COLORS = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (0, 255, 255)]
INITIAL_BALL_SPEED_MAGNITUDE = 5

# Missing wall parameters (simplified)
# Instead of a 'missing wall', we'll define angular segments where balls can pass.
# For simplicity, let's say the 'gap' is always at a specific angle for each inner hexagon.
# Angle is in radians, relative to positive X-axis.
GAP_ANGLES = [0, math.pi / 3, 2 * math.pi / 3] # Example gap angles for inner hexagons

# --- Colors ---
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (50, 50, 50)
HEX_COLORS = [(100, 100, 100), (120, 120, 120), (140, 140, 140), (160, 160, 160)]


# --- Helper Functions ---
def rotate_point(point, origin, angle):
    """Rotates a point around an origin by a given angle."""
    ox, oy = origin
    px, py = point
    qx = ox + math.cos(angle) * (px - ox) - math.sin(angle) * (py - oy)
    qy = oy + math.sin(angle) * (px - ox) + math.cos(angle) * (py - oy)
    return qx, qy

def get_hexagon_vertices(center, radius, rotation_angle):
    """Generates the vertices of a hexagon."""
    vertices = []
    for i in range(6):
        angle = math.pi / 3 * i + rotation_angle # Start point aligned with flat top/bottom
        x = center[0] + radius * math.cos(angle)
        y = center[1] + radius * math.sin(angle)
        vertices.append((x, y))
    return vertices

def get_line_equation(p1, p2):
    """Returns A, B, C for line Ax + By + C = 0."""
    x1, y1 = p1
    x2, y2 = p2
    A = y2 - y1
    B = x1 - x2
    C = -A * x1 - B * y1
    return A, B, C

def point_line_distance(point, line_p1, line_p2):
    """Calculates the shortest distance from a point to a line segment."""
    x0, y0 = point
    x1, y1 = line_p1
    x2, y2 = line_p2

    A, B, C = get_line_equation(line_p1, line_p2)

    # Distance from point to infinite line
    dist_to_line = abs(A * x0 + B * y0 + C) / math.sqrt(A**2 + B**2)

    # Check if the projection of the point lies within the line segment
    dot_product1 = (x0 - x1) * (x2 - x1) + (y0 - y1) * (y2 - y1)
    dot_product2 = (x0 - x2) * (x1 - x2) + (y0 - y2) * (y1 - y2)

    if dot_product1 < 0: # Point projects outside segment (closer to p1)
        return math.sqrt((x0 - x1)**2 + (y0 - y1)**2)
    elif dot_product2 < 0: # Point projects outside segment (closer to p2)
        return math.sqrt((x0 - x2)**2 + (y0 - y2)**2)
    else: # Point projects inside segment
        return dist_to_line

def get_closest_point_on_segment(p, a, b):
    """Finds the closest point on segment AB to point P."""
    ap = (p[0] - a[0], p[1] - a[1])
    ab = (b[0] - a[0], b[1] - a[1])
    ab_len_sq = ab[0]**2 + ab[1]**2
    if ab_len_sq == 0:
        return a # Segment is a point

    t = (ap[0] * ab[0] + ap[1] * ab[1]) / ab_len_sq
    t = max(0, min(1, t)) # Clamp t to [0, 1]

    closest_x = a[0] + t * ab[0]
    closest_y = a[1] + t * ab[1]
    return closest_x, closest_y


# --- Classes ---
class Ball:
    def __init__(self, x, y, radius, color, initial_vx, initial_vy):
        self.pos = pygame.Vector2(x, y)
        self.vel = pygame.Vector2(initial_vx, initial_vy)
        self.radius = radius
        self.color = color
        self.mass = math.pi * radius**2 # Simplified mass (proportional to area)

    def update(self, dt):
        self.vel.y += GRAVITY_STRENGTH * dt # Apply gravity
        self.vel *= FRICTION_LEVEL           # Apply friction
        self.pos += self.vel * dt

    def draw(self, screen):
        pygame.draw.circle(screen, self.color, (int(self.pos.x), int(self.pos.y)), self.radius)
        pygame.draw.circle(screen, WHITE, (int(self.pos.x), int(self.pos.y)), self.radius, 1) # Outline


class Hexagon:
    def __init__(self, center, base_radius, spacing, layer_index, rotation_speed):
        self.center = pygame.Vector2(center)
        self.layer_index = layer_index # 0 is outermost, increasing inwards
        self.radius = base_radius + layer_index * spacing
        self.current_rotation = 0.0
        self.rotation_speed = rotation_speed

        # For inner hexagons, determine which wall is 'missing'
        self.missing_wall_index = -1
        if layer_index > 0: # Not the outermost hexagon
            self.missing_wall_index = random.randint(0, 5) # 0 to 5 for the 6 sides

    def update(self, dt):
        self.current_rotation += self.rotation_speed * dt

    def get_walls(self):
        vertices = get_hexagon_vertices(self.center, self.radius, self.current_rotation)
        walls = []
        for i in range(6):
            if i == self.missing_wall_index:
                continue # Skip drawing and collision for this "missing" wall
            p1 = vertices[i]
            p2 = vertices[(i + 1) % 6]
            walls.append((p1, p2, i)) # Store wall segment and its original index
        return walls

    def draw(self, screen, color):
        vertices = get_hexagon_vertices(self.center, self.radius, self.current_rotation)
        for i in range(6):
            if i == self.missing_wall_index:
                # Optionally draw a visual indicator for the missing wall
                # mid_point = ((vertices[i][0] + vertices[(i + 1) % 6][0]) / 2,
                #              (vertices[i][1] + vertices[(i + 1) % 6][1]) / 2)
                # pygame.draw.circle(screen, (255, 200, 0), mid_point, 5) # Yellow dot
                continue
            pygame.draw.line(screen, color, vertices[i], vertices[(i + 1) % 6], 3)


def handle_ball_wall_collision(ball, hexagon):
    ball_pos_vec = ball.pos
    walls = hexagon.get_walls()

    for wall_p1, wall_p2, wall_index in walls:
        closest_point = get_closest_point_on_segment(ball_pos_vec, wall_p1, wall_p2)
        dist_sq = (ball_pos_vec.x - closest_point[0])**2 + (ball_pos_vec.y - closest_point[1])**2

        if dist_sq < ball.radius**2:
            # Collision detected
            distance = math.sqrt(dist_sq)
            overlap = ball.radius - distance

            # Normal vector of the wall
            wall_vec = pygame.Vector2(wall_p2[0] - wall_p1[0], wall_p2[1] - wall_p1[1])
            normal = pygame.Vector2(-wall_vec.y, wall_vec.x).normalize() # Perpendicular to wall

            # Ensure normal points outwards from the hexagon
            center_to_ball = ball_pos_vec - hexagon.center
            if normal.dot(center_to_ball) < 0:
                normal *= -1 # Invert normal if it points inwards

            # Resolve penetration: push ball out of the wall
            ball.pos += normal * overlap * 1.01 # Slightly more than overlap to prevent re-collision

            # Calculate relative velocity
            # Tangential velocity of the wall at collision point due to rotation
            # This is a simplification; a full calculation involves angular velocity cross radius vector.
            # Here, we approximate the tangential velocity based on distance from center.
            # dist_from_hex_center = ball_pos_vec.distance_to(hexagon.center)
            # wall_tangential_speed = hexagon.rotation_speed * dist_from_hex_center # Simplified
            # wall_tangential_vel = pygame.Vector2(-normal.y, normal.x).normalize() * wall_tangential_speed
            # relative_vel = ball.vel - wall_tangential_vel

            # For simplicity, we'll only use the ball's velocity and reflect.
            # To properly account for rotating walls, you need to calculate the wall's velocity at the contact
            # point and use that in the relative velocity calculation for impulse.
            # Simplified approach: reflect velocity
            dot_product = ball.vel.dot(normal)
            if dot_product < 0: # Only reflect if moving towards the wall
                reflection = ball.vel - 2 * dot_product * normal
                ball.vel = reflection * BOUNCE_COEFFICIENT


def handle_ball_hexagon_layer_transition(ball, inner_hexagon, outer_hexagon):
    # This function determines if a ball passes through a 'missing wall' and transitions layers.
    # We define a 'missing wall' by its index. When a ball is near the center of that segment,
    # and outside the current hexagon, it can move to the next.

    if inner_hexagon.missing_wall_index == -1: # No missing wall for outermost
        return

    # Get the vertices for the inner hexagon to locate the missing wall
    inner_vertices = get_hexagon_vertices(inner_hexagon.center, inner_hexagon.radius, inner_hexagon.current_rotation)
    wall_p1 = inner_vertices[inner_hexagon.missing_wall_index]
    wall_p2 = inner_vertices[(inner_hexagon.missing_wall_index + 1) % 6]

    # Calculate the mid-point of the missing wall
    mid_wall_x = (wall_p1[0] + wall_p2[0]) / 2
    mid_wall_y = (wall_p1[1] + wall_p2[1]) / 2
    mid_wall_point = pygame.Vector2(mid_wall_x, mid_wall_y)

    # Check if the ball is "aligned" with the missing wall and is within its radius
    # AND is outside the current hexagon's radius (meaning it's trying to exit)
    # OR is inside the next hexagon's radius (meaning it's trying to enter)

    dist_from_center_to_ball = ball.pos.distance_to(inner_hexagon.center)
    ball_angle = math.atan2(ball.pos.y - inner_hexagon.center.y, ball.pos.x - inner_hexagon.center.x)
    
    # Normalize angle to be positive
    if ball_angle < 0:
        ball_angle += 2 * math.pi

    # Angle of the missing wall's midpoint
    # This is an approximation. A more robust check would involve the segment itself.
    mid_wall_angle = math.atan2(mid_wall_y - inner_hexagon.center.y, mid_wall_x - inner_hexagon.center.x)
    if mid_wall_angle < 0:
        mid_wall_angle += 2 * math.pi

    # Check if the ball's angle is roughly aligned with the missing wall's angle
    angle_tolerance = math.pi / 10 # Adjust this value as needed (e.g., 18 degrees)
    if abs(ball_angle - mid_wall_angle) < angle_tolerance or \
       abs(ball_angle - mid_wall_angle - 2 * math.pi) < angle_tolerance or \
       abs(ball_angle - mid_wall_angle + 2 * math.pi) < angle_tolerance:

        # If the ball passes the radius threshold for transition:
        # Example: if ball is inside the inner_hexagon radius AND wants to go out.
        # Or if ball is outside the inner_hexagon radius and inside the outer_hexagon radius
        # (meaning it is between layers) and aligns with the gap, it can pass.
        
        # Simple transition: if ball is sufficiently outside the inner_hexagon's boundary,
        # but within the next layer's potential boundaries, allow it to pass if aligned.
        
        # A more precise method would involve checking the distance to the specific segment.
        # For simplicity, if the ball is beyond the inner hex boundary but within the outer hex boundary,
        # and aligned with the gap, we allow passage.

        if dist_from_center_to_ball > inner_hexagon.radius - BALL_RADIUS: # Ball is trying to go out of inner
            # This simplified logic assumes the 'gap' is an angular slice.
            # If a ball aligns with the gap and is outside the inner hex, it can pass to the outer hex.
            # Push it slightly into the next region to ensure it doesn't get stuck.
            target_radius_outer = outer_hexagon.radius - ball.radius # Target radius for outer hex
            # if dist_from_center_to_ball < target_radius_outer + BALL_RADIUS * 2: # Prevent overshooting too far
            #    ball.pos = inner_hexagon.center + (ball.pos - inner_hexagon.center).normalize() * (target_radius_outer - 5)
            # This teleportation is tricky to make seamless without complex boundary checks.

            # A very simple hack: if it's near the gap and outside its current boundary, let it pass.
            # This will require the collision detection to *not* trigger for that wall.
            # The current setup handles this by skipping drawing/collision for missing_wall_index.

            # The current approach (missing_wall_index) means collision isn't checked for that wall.
            # The ball will naturally pass if its trajectory takes it there.
            pass # No action needed here because collision detection already skips the wall


# --- Pygame Setup ---
pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Nested Bouncing Hexagons")
clock = pygame.time.Clock()

# --- Initialize Game Objects ---
center_x, center_y = WIDTH // 2, HEIGHT // 2

hexagons = []
for i in range(NUM_HEXAGONS):
    # Outer hexagon is layer 0, inner is NUM_HEXAGONS-1
    layer_index = NUM_HEXAGONS - 1 - i # So Hexagon object layer_index 0 is innermost
    hex_radius = HEXAGON_BASE_RADIUS + (NUM_HEXAGONS - 1 - layer_index) * HEXAGON_SPACING
    speed = ROTATION_SPEEDS[i]
    hexagons.append(Hexagon((center_x, center_y), hex_radius, 0, layer_index, speed)) # Spacing is handled by hex_radius directly

# Sort hexagons from outermost to innermost for consistent drawing/collision logic
hexagons.sort(key=lambda h: h.radius, reverse=True)


balls = []
# Balls start in the innermost hexagon
innermost_hex = hexagons[-1]
initial_ball_min_x = innermost_hex.center.x - innermost_hex.radius / 2
initial_ball_max_x = innermost_hex.center.x + innermost_hex.radius / 2
initial_ball_min_y = innermost_hex.center.y - innermost_hex.radius / 2
initial_ball_max_y = innermost_hex.center.y + innermost_hex.radius / 2


for i in range(NUM_BALLS):
    # Place balls randomly within the innermost hexagon
    start_x = random.uniform(innermost_hex.center.x - innermost_hex.radius * 0.4,
                             innermost_hex.center.x + innermost_hex.radius * 0.4)
    start_y = random.uniform(innermost_hex.center.y - innermost_hex.radius * 0.4,
                             innermost_hex.center.y + innermost_hex.radius * 0.4)

    angle = random.uniform(0, 2 * math.pi)
    initial_vx = INITIAL_BALL_SPEED_MAGNITUDE * math.cos(angle)
    initial_vy = INITIAL_BALL_SPEED_MAGNITUDE * math.sin(angle)
    balls.append(Ball(start_x, start_y, BALL_RADIUS, BALL_COLORS[i], initial_vx, initial_vy))


# --- Game Loop ---
running = True
dt = 1 # Delta time for physics updates (1 means updates run at FPS rate)

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # --- Update ---
    for hex_obj in hexagons:
        hex_obj.update(dt)

    for ball in balls:
        ball.update(dt)

        # Collision with hexagon walls
        for hex_obj in hexagons:
            handle_ball_wall_collision(ball, hex_obj)

        # Boundary checks for balls going completely outside the outermost hexagon
        # If a ball goes too far out, reset it to the center (or innermost hex)
        if ball.pos.distance_to(hexagons[0].center) > hexagons[0].radius + ball.radius * 2:
            ball.pos = pygame.Vector2(center_x, center_y)
            ball.vel = pygame.Vector2(random.uniform(-INITIAL_BALL_SPEED_MAGNITUDE, INITIAL_BALL_SPEED_MAGNITUDE),
                                      random.uniform(-INITIAL_BALL_SPEED_MAGNITUDE, INITIAL_BALL_SPEED_MAGNITUDE))


    # --- Draw ---
    screen.fill(BLACK)

    # Draw hexagons from outer to inner to ensure correct layering
    for i, hex_obj in enumerate(hexagons):
        # Assign a different color for each layer for visual distinction
        pygame.draw.circle(screen, GRAY, (int(hex_obj.center.x), int(hex_obj.center.y)), int(hex_obj.radius), 1) # Full circle outline for visual aid
        hex_obj.draw(screen, HEX_COLORS[i % len(HEX_COLORS)])


    for ball in balls:
        ball.draw(screen)

    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()