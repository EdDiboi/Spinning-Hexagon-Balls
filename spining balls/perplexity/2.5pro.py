import pygame
import math
import random

# --- Adjustable Parameters ---

# Screen dimensions
SCREEN_WIDTH = 900
SCREEN_HEIGHT = 900

# Physics settings
GRAVITY = 98.1          # A bit of gravity to pull balls down
FRICTION = 0.999        # Damps velocity over time (0.99 is high friction, 1.0 is no friction)
ELASTICITY = 0.85       # Bounciness of collisions (0.0 to 1.0)

# Ball settings
NUM_BALLS = 5
BALL_RADIUS = 10
BALL_COLORS = [
    (255, 87, 34),   # Deep Orange
    (3, 169, 244),   # Light Blue
    (255, 235, 59),  # Yellow
    (76, 175, 80),   # Green
    (233, 30, 99)    # Pink
]

# Hexagon settings
# Sizes from innermost to outermost
HEXAGON_SIZES = [100, 200, 300, 420] 
# Rotation speeds in radians per second (can be positive or negative)
ROTATION_SPEEDS = [0.8, -0.5, 0.3, -0.15] 

# --- End of Parameters ---


# A custom Vector2D class to handle math without numpy
class Vector2D:
    """A simple 2D vector class for position, velocity, and forces."""
    def __init__(self, x, y):
        self.x = x
        self.y = y

    def __add__(self, other):
        return Vector2D(self.x + other.x, self.y + other.y)

    def __sub__(self, other):
        return Vector2D(self.x - other.x, self.y - other.y)

    def __mul__(self, scalar):
        return Vector2D(self.x * scalar, self.y * scalar)

    def dot(self, other):
        return self.x * other.x + self.y * other.y

    def magnitude(self):
        return math.sqrt(self.x**2 + self.y**2)

    def normalize(self):
        mag = self.magnitude()
        if mag == 0:
            return Vector2D(0, 0)
        return Vector2D(self.x / mag, self.y / mag)

    def to_tuple(self):
        return (self.x, self.y)

class Ball:
    """Represents a single bouncing ball."""
    def __init__(self, position, radius, color):
        self.position = position
        self.velocity = Vector2D(0, 0)
        self.radius = radius
        self.color = color
        self.mass = radius**2 # Mass proportional to area

    def update(self, dt):
        # Apply gravity
        self.velocity.y += GRAVITY * dt
        # Apply friction
        self.velocity = self.velocity * FRICTION
        # Update position
        self.position += self.velocity * dt

    def draw(self, screen):
        pygame.draw.circle(screen, self.color, 
                           (int(self.position.x), int(self.position.y)), 
                           self.radius)

class Hexagon:
    """Represents a single rotating hexagon container."""
    def __init__(self, center, size, rotation_speed, is_outermost=False):
        self.center = center
        self.size = size
        self.rotation_speed = rotation_speed
        self.angle = random.uniform(0, 2 * math.pi) # Start at a random angle
        # The outermost hexagon has no missing wall
        self.missing_wall_index = None if is_outermost else random.randint(0, 5)

    def update(self, dt):
        self.angle += self.rotation_speed * dt

    def get_vertices(self):
        """Calculates the 6 vertices of the hexagon based on its current angle."""
        vertices = []
        for i in range(6):
            angle = self.angle + (i * math.pi / 3)
            x = self.center.x + self.size * math.cos(angle)
            y = self.center.y + self.size * math.sin(angle)
            vertices.append(Vector2D(x, y))
        return vertices

    def get_walls(self):
        """Returns a list of walls (start_point, end_point), skipping the missing one."""
        vertices = self.get_vertices()
        walls = []
        for i in range(6):
            if i != self.missing_wall_index:
                start_point = vertices[i]
                end_point = vertices[(i + 1) % 6]
                walls.append((start_point, end_point))
        return walls

    def draw(self, screen):
        walls = self.get_walls()
        for wall in walls:
            pygame.draw.line(screen, (200, 200, 220), wall[0].to_tuple(), wall[1].to_tuple(), 3)

def handle_collisions(ball, hexagons):
    """Detects and resolves collisions between a ball and all hexagon walls."""
    for hexagon in hexagons:
        for p1, p2 in hexagon.get_walls():
            # --- Collision Detection ---
            line_vec = p2 - p1
            point_vec = ball.position - p1
            
            # Project ball's position onto the wall segment
            t = line_vec.dot(point_vec) / line_vec.dot(line_vec)
            t = max(0, min(1, t)) # Clamp to the segment
            
            closest_point = p1 + line_vec * t
            dist_vec = ball.position - closest_point
            distance = dist_vec.magnitude()

            if distance < ball.radius:
                # --- Collision Response ---
                # 1. Correct position to prevent sinking
                penetration_depth = ball.radius - distance
                normal = dist_vec.normalize()
                ball.position += normal * penetration_depth

                # 2. Calculate wall velocity at point of contact (Angular Momentum)
                # v_wall = omega x r
                r = closest_point - hexagon.center
                wall_velocity = Vector2D(-r.y, r.x) * hexagon.rotation_speed

                # 3. Calculate relative velocity
                relative_velocity = ball.velocity - wall_velocity

                # 4. Reflect ball's velocity along the normal
                impulse = relative_velocity.dot(normal)
                if impulse < 0: # Only reflect if moving towards the wall
                    new_velocity = ball.velocity - normal * (1 + ELASTICITY) * impulse
                    ball.velocity = new_velocity

def main():
    """Main function to run the simulation."""
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Mesmerizing Hexagon Bouncer")
    clock = pygame.time.Clock()
    
    center = Vector2D(SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)

    # Create hexagons
    hexagons = []
    for i, size in enumerate(HEXAGON_SIZES):
        is_outermost = (i == len(HEXAGON_SIZES) - 1)
        hexagons.append(Hexagon(center, size, ROTATION_SPEEDS[i], is_outermost))

    # Create balls inside the innermost hexagon
    balls = []
    for i in range(NUM_BALLS):
        # Place balls randomly near the center
        pos = center + Vector2D(random.uniform(-20, 20), random.uniform(-20, 20))
        balls.append(Ball(pos, BALL_RADIUS, BALL_COLORS[i]))

    running = True
    while running:
        dt = clock.tick(60) / 1000.0 # Delta time in seconds

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # --- Update ---
        for hexagon in hexagons:
            hexagon.update(dt)

        for ball in balls:
            ball.update(dt)
            handle_collisions(ball, hexagons)

        # --- Draw ---
        screen.fill((10, 20, 40)) # Dark blue background

        for hexagon in hexagons:
            hexagon.draw(screen)

        for ball in balls:
            ball.draw(screen)
            
        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()
