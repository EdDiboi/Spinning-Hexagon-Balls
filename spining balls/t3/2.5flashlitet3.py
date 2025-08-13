import pygame
import random
import math

# Initialize Pygame
pygame.init()

# --- Adjustable Parameters ---
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
GRAVITY = 0.2  # Strength of gravity
FRICTION = 0.99  # Friction factor (0 to 1)
ROTATION_SPEEDS = [0.005, -0.01, 0.015, -0.008, 0.012]  # Radians per frame
NUM_BALLS = 5
BALL_RADIUS = 10
BALL_COLORS = [
    (255, 0, 0),  # Red
    (0, 255, 0),  # Green
    (0, 0, 255),  # Blue
    (255, 255, 0),  # Yellow
    (255, 0, 255),  # Magenta
]

HEXAGON_SIZES = [60, 120, 180, 240, 300]  # Radii of the hexagons
HEXAGON_COLORS = [
    (200, 200, 200),
    (150, 150, 150),
    (100, 100, 100),
    (50, 50, 50),
    (25, 25, 25),
]
HEXAGON_LINE_WIDTH = 2

# --- Game Objects ---

class Ball:
    def __init__(self, x, y, radius, color):
        self.x = x
        self.y = y
        self.radius = radius
        self.color = color
        self.velocity_x = random.uniform(-2, 2)
        self.velocity_y = random.uniform(-2, 2)
        self.angular_momentum = random.uniform(-0.05, 0.05) # Initial angular momentum

    def update(self):
        # Apply gravity
        self.velocity_y += GRAVITY
        self.velocity_y *= FRICTION

        # Update position
        self.x += self.velocity_x
        self.y += self.velocity_y

        # Apply angular momentum to velocity (simplified)
        # This simulates a slight push based on rotation
        # More complex physics would involve torque and angular acceleration
        angle = math.atan2(self.velocity_y, self.velocity_x)
        momentum_force = self.angular_momentum * 10 # Scale for noticeable effect
        self.velocity_x += momentum_force * math.cos(angle + math.pi/2)
        self.velocity_y += momentum_force * math.sin(angle + math.pi/2)


    def draw(self, screen):
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)

class Hexagon:
    def __init__(self, center_x, center_y, radius, color, rotation_speed, missing_wall=None):
        self.center_x = center_x
        self.center_y = center_y
        self.radius = radius
        self.color = color
        self.rotation_speed = rotation_speed
        self.rotation_angle = 0
        self.missing_wall = missing_wall  # Index of the missing wall (0-5)

        self.vertices = []
        for i in range(6):
            angle = math.pi / 3 * i + math.pi / 6  # Start at top and offset for flat top
            x = center_x + radius * math.cos(angle)
            y = center_y + radius * math.sin(angle)
            self.vertices.append((x, y))

    def update(self):
        self.rotation_angle += self.rotation_speed
        if self.rotation_angle > 2 * math.pi:
            self.rotation_angle -= 2 * math.pi
        elif self.rotation_angle < 0:
            self.rotation_angle += 2 * math.pi

        new_vertices = []
        for i in range(6):
            angle = math.pi / 3 * i + math.pi / 6 + self.rotation_angle
            x = self.center_x + self.radius * math.cos(angle)
            y = self.center_y + self.radius * math.sin(angle)
            new_vertices.append((x, y))
        self.vertices = new_vertices

    def draw(self, screen):
        for i in range(6):
            if i != self.missing_wall:
                start_vertex = self.vertices[i]
                end_vertex = self.vertices[(i + 1) % 6]
                pygame.draw.line(screen, self.color, start_vertex, end_vertex, HEXAGON_LINE_WIDTH)

    def is_point_inside(self, x, y):
        # Check if a point is inside the hexagon (simplified, assumes convex)
        for i in range(6):
            p1 = self.vertices[i]
            p2 = self.vertices[(i + 1) % 6]
            # Cross product to determine if point is on the "inside" of the edge
            # For a hexagon, this means the point should be to the "left" of each directed edge
            # when traversing counter-clockwise
            cross_product = (p2[0] - p1[0]) * (y - p1[1]) - (p2[1] - p1[1]) * (x - p1[0])
            if cross_product < 0:  # If point is outside any edge
                return False
        return True

# --- Game Initialization ---
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Nested Rotating Hexagons Simulation")
clock = pygame.time.Clock()

# Create hexagons
hexagons = []
for i in range(len(HEXAGON_SIZES)):
    missing_wall = None
    if i > 0:  # All except the outermost have a missing wall
        missing_wall = random.randint(0, 5)
    hexagons.append(Hexagon(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2, HEXAGON_SIZES[i], HEXAGON_COLORS[i], ROTATION_SPEEDS[i], missing_wall))

# Create balls
balls = []
# Distribute balls within the innermost hexagon
inner_hexagon_radius = HEXAGON_SIZES[0]
for i in range(NUM_BALLS):
    angle = random.uniform(0, 2 * math.pi)
    distance = random.uniform(0, inner_hexagon_radius * 0.8) # Start a bit away from the center
    x = SCREEN_WIDTH // 2 + distance * math.cos(angle)
    y = SCREEN_HEIGHT // 2 + distance * math.sin(angle)
    balls.append(Ball(x, y, BALL_RADIUS, BALL_COLORS[i % len(BALL_COLORS)]))

# --- Game Loop ---
running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # --- Update ---
    for hexagon in hexagons:
        hexagon.update()

    for ball in balls:
        ball.update()

        # Boundary collision with screen (simple reflection)
        if ball.x - ball.radius < 0 or ball.x + ball.radius > SCREEN_WIDTH:
            ball.velocity_x *= -1
            ball.x = max(ball.radius, min(ball.x, SCREEN_WIDTH - ball.radius)) # Clamp position
            ball.angular_momentum *= FRICTION # Dampen angular momentum on wall hit

        if ball.y - ball.radius < 0 or ball.y + ball.radius > SCREEN_HEIGHT:
            ball.velocity_y *= -1
            ball.y = max(ball.radius, min(ball.y, SCREEN_HEIGHT - ball.radius)) # Clamp position
            ball.angular_momentum *= FRICTION # Dampen angular momentum on wall hit


        # Collision with hexagons
        for i, hexagon in enumerate(hexagons):
            # Check collision with hexagon walls
            for wall_idx in range(6):
                if wall_idx != hexagon.missing_wall:
                    p1 = hexagon.vertices[wall_idx]
                    p2 = hexagon.vertices[(wall_idx + 1) % 6]

                    # Simplified collision detection and response with a line segment
                    # This is a complex topic in physics engines.
                    # A common approach involves calculating the closest point on the line
                    # to the ball's center and checking the distance.

                    # Vector from p1 to p2
                    wall_vector = (p2[0] - p1[0], p2[1] - p1[1])
                    # Vector from p1 to ball center
                    p1_to_ball = (ball.x - p1[0], ball.y - p1[1])

                    # Project p1_to_ball onto wall_vector
                    dot_product = p1_to_ball[0] * wall_vector[0] + p1_to_ball[1] * wall_vector[1]
                    wall_length_sq = wall_vector[0]**2 + wall_vector[1]**2

                    if wall_length_sq > 0: # Avoid division by zero for zero-length vectors
                        t = dot_product / wall_length_sq

                        # Clamp t to the segment
                        t = max(0, min(1, t))

                        # Closest point on the line segment to the ball center
                        closest_x = p1[0] + t * wall_vector[0]
                        closest_y = p1[1] + t * wall_vector[1]

                        # Distance from ball center to closest point on segment
                        dist_x = ball.x - closest_x
                        dist_y = ball.y - closest_y
                        distance_to_wall = math.sqrt(dist_x**2 + dist_y**2)

                        if distance_to_wall < ball.radius:
                            # Collision detected!

                            # Calculate reflection vector
                            normal_x = -(p2[1] - p1[1]) # Perpendicular to wall
                            normal_y = (p2[0] - p1[0])
                            normal_length = math.sqrt(normal_x**2 + normal_y**2)
                            if normal_length > 0:
                                normal_x /= normal_length
                                normal_y /= normal_length

                            # Velocity vector
                            velocity_vector = (ball.velocity_x, ball.velocity_y)
                            velocity_length = math.sqrt(velocity_vector[0]**2 + velocity_vector[1]**2)

                            # Calculate reflection (simplified elastic collision)
                            dot_vel_normal = velocity_vector[0] * normal_x + velocity_vector[1] * normal_y
                            reflected_vx = ball.velocity_x - 2 * dot_vel_normal * normal_x
                            reflected_vy = ball.velocity_y - 2 * dot_vel_normal * normal_y

                            # Apply reflection
                            ball.velocity_x = reflected_vx
                            ball.velocity_y = reflected_vy

                            # Adjust position to prevent sticking
                            overlap = ball.radius - distance_to_wall
                            ball.x += normal_x * overlap
                            ball.y += normal_y * overlap

                            # Apply friction to angular momentum on collision
                            ball.angular_momentum *= FRICTION

            # Check if ball passed through a missing wall
            if i > 0 and hexagon.missing_wall is not None:
                if hexagon.is_point_inside(ball.x, ball.y):
                    # Ball is inside the current hexagon, check if it can exit to the next outer one
                    outer_hexagon = hexagons[i - 1]
                    if not outer_hexagon.is_point_inside(ball.x, ball.y):
                        # Ball is inside this hexagon but outside the next outer one,
                        # and this hexagon has a missing wall.
                        # The logic here is tricky to ensure it only passes *if* it hits the missing wall.
                        # For simplicity, we'll assume it can pass if it's inside and the outer is also not fully containing it.

                        # Determine which wall the ball *would have* hit if it wasn't missing
                        # This requires more precise intersection calculations.
                        # For now, we'll just allow passage if it's inside the current but not the outer.
                        pass # The ball can effectively pass through

                elif not hexagon.is_point_inside(ball.x, ball.y):
                    # Ball is outside the current hexagon, check if it can enter from the outer one
                    if i < len(hexagons) - 1: # Not the innermost hexagon
                        inner_hexagon = hexagons[i + 1]
                        if inner_hexagon.is_point_inside(ball.x, ball.y):
                             # Ball is outside this hexagon, but inside the next inner one.
                             # This means it must have passed through the missing wall of this hexagon.
                            pass # Ball entered the inner hexagon

    # --- Drawing ---
    screen.fill((0, 0, 0))  # Black background

    # Draw hexagons from outermost to innermost
    for hexagon in reversed(hexagons):
        hexagon.draw(screen)

    # Draw balls
    for ball in balls:
        ball.draw(screen)

    # Update display
    pygame.display.flip()

    # Cap the frame rate
    clock.tick(60)

pygame.quit()