import pygame
import random
import math
import time

# Initialize Pygame
pygame.init()

# Screen dimensions
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Nested Rotating Hexagons with Bouncing Balls")
clock = pygame.time.Clock()

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
BALL_COLORS = [
    (255, 0, 0),    # Red
    (0, 255, 0),    # Green
    (0, 0, 255),    # Blue
    (255, 255, 0),  # Yellow
    (255, 0, 255),  # Magenta
]

# Adjustable parameters
GRAVITY = 0.5
FRICTION = 0.98
BALL_RADIUS = 8
HEXAGON_COUNT = 5
CENTER_X = WIDTH // 2
CENTER_Y = HEIGHT // 2

class Vector2:
    def __init__(self, x, y):
        self.x = x
        self.y = y

    def __add__(self, other):
        return Vector2(self.x + other.x, self.y + other.y)

    def __sub__(self, other):
        return Vector2(self.x - other.x, self.y - other.y)

    def __mul__(self, scalar):
        return Vector2(self.x * scalar, self.y * scalar)

    def __truediv__(self, scalar):
        return Vector2(self.x / scalar, self.y / scalar)

    def length(self):
        return math.sqrt(self.x**2 + self.y**2)

    def normalize(self):
        length = self.length()
        if length > 0:
            return Vector2(self.x / length, self.y / length)
        return Vector2(0, 0)

    def dot(self, other):
        return self.x * other.x + self.y * other.y

class Ball:
    def __init__(self, position, color, radius=BALL_RADIUS):
        self.position = position
        self.velocity = Vector2(random.uniform(-3, 3), random.uniform(-3, 3))
        self.color = color
        self.radius = radius
        self.mass = radius * radius * math.pi  # Area-based mass

    def update(self):
        # Apply gravity
        self.velocity.y += GRAVITY

        # Apply friction
        self.velocity = self.velocity * FRICTION

        # Update position
        self.position = self.position + self.velocity

    def draw(self, screen):
        pygame.draw.circle(screen, self.color, (int(self.position.x), int(self.position.y)), self.radius)

class Hexagon:
    def __init__(self, size, rotation_speed, has_missing_wall=True):
        self.size = size
        self.rotation_speed = rotation_speed
        self.rotation = 0
        self.has_missing_wall = has_missing_wall
        self.missing_wall_index = random.randint(0, 5) if has_missing_wall else None
        self.vertices = self.calculate_vertices()

    def calculate_vertices(self):
        vertices = []
        for i in range(6):
            angle = math.radians(60 * i) + self.rotation
            x = CENTER_X + self.size * math.cos(angle)
            y = CENTER_Y + self.size * math.sin(angle)
            vertices.append(Vector2(x, y))
        return vertices

    def update(self):
        self.rotation += self.rotation_speed
        self.vertices = self.calculate_vertices()

    def draw(self, screen):
        # Draw the hexagon walls (except the missing one)
        for i in range(6):
            if self.has_missing_wall and i == self.missing_wall_index:
                continue
            start = self.vertices[i]
            end = self.vertices[(i + 1) % 6]
            pygame.draw.line(screen, WHITE, (start.x, start.y), (end.x, end.y), 2)

    def get_wall_normal(self, wall_index):
        # Get the normal vector for a specific wall
        v1 = self.vertices[wall_index]
        v2 = self.vertices[(wall_index + 1) % 6]

        # Vector from v1 to v2
        wall_vector = v2 - v1

        # Rotate 90 degrees to get normal (pointing inward)
        normal = Vector2(-wall_vector.y, wall_vector.x).normalize()
        return normal

    def is_wall_missing(self, index):
        return self.has_missing_wall and index == self.missing_wall_index

class Simulation:
    def __init__(self):
        self.hexagons = []
        self.balls = []

        # Create nested hexagons
        base_size = 50
        for i in range(HEXAGON_COUNT):
            size = base_size + i * 40
            rotation_speed = (i + 1) * 0.01  # Different speeds for each hexagon
            has_missing_wall = i < HEXAGON_COUNT - 1  # Only inner hexagons have missing walls
            self.hexagons.append(Hexagon(size, rotation_speed, has_missing_wall))

        # Create balls starting in the innermost hexagon
        for i in range(5):
            # Position balls within the innermost hexagon
            angle = random.uniform(0, 2 * math.pi)
            distance = random.uniform(0, base_size * 0.7)
            x = CENTER_X + distance * math.cos(angle)
            y = CENTER_Y + distance * math.sin(angle)
            ball = Ball(Vector2(x, y), BALL_COLORS[i])
            self.balls.append(ball)

    def handle_wall_collision(self, ball, hexagon):
        for i in range(6):
            if hexagon.is_wall_missing(i):
                continue

            # Get wall endpoints
            v1 = hexagon.vertices[i]
            v2 = hexagon.vertices[(i + 1) % 6]

            # Find closest point on wall to ball
            wall_vector = v2 - v1
            ball_to_v1 = ball.position - v1

            # Project ball position onto wall
            t = max(0, min(1, ball_to_v1.dot(wall_vector) / wall_vector.dot(wall_vector)))
            closest_point = v1 + wall_vector * t

            # Check collision
            distance = (ball.position - closest_point).length()
            if distance < ball.radius:
                # Collision detected
                normal = hexagon.get_wall_normal(i)

                # Calculate relative velocity
                wall_velocity = self.get_wall_velocity_at_point(hexagon, closest_point)

                # Calculate impulse
                relative_velocity = ball.velocity - wall_velocity
                normal_velocity = relative_velocity.dot(normal)

                if normal_velocity < 0:
                    # Calculate restitution (bounciness)
                    restitution = 0.8

                    # Calculate impulse scalar
                    impulse_scalar = -(1 + restitution) * normal_velocity
                    impulse_scalar /= (1 / ball.mass)

                    # Apply impulse
                    impulse = normal * impulse_scalar
                    ball.velocity = ball.velocity + impulse / ball.mass

                    # Move ball out of collision
                    overlap = ball.radius - distance
                    ball.position = ball.position + normal * overlap

    def get_wall_velocity_at_point(self, hexagon, point):
        # Calculate velocity of wall at a specific point due to rotation
        center = Vector2(CENTER_X, CENTER_Y)
        radius_vector = point - center

        # Tangential velocity = radius × angular velocity
        tangential_velocity = Vector2(-radius_vector.y, radius_vector.x) * hexagon.rotation_speed
        return tangential_velocity

    def handle_ball_collisions(self):
        for i in range(len(self.balls)):
            for j in range(i + 1, len(self.balls)):
                ball1 = self.balls[i]
                ball2 = self.balls[j]

                # Vector between balls
                delta = ball2.position - ball1.position
                distance = delta.length()

                if distance < ball1.radius + ball2.radius:
                    # Collision detected
                    if distance == 0:
                        continue

                    # Normalize collision vector
                    collision_normal = delta / distance

                    # Calculate relative velocity
                    relative_velocity = ball2.velocity - ball1.velocity
                    normal_velocity = relative_velocity.dot(collision_normal)

                    if normal_velocity < 0:
                        # Calculate restitution
                        restitution = 0.9

                        # Calculate impulse
                        impulse_scalar = -(1 + restitution) * normal_velocity
                        impulse_scalar /= (1 / ball1.mass + 1 / ball2.mass)

                        # Apply impulse
                        impulse = collision_normal * impulse_scalar
                        ball1.velocity = ball1.velocity - impulse / ball1.mass
                        ball2.velocity = ball2.velocity + impulse / ball2.mass

                        # Separate overlapping balls
                        overlap = (ball1.radius + ball2.radius - distance) / 2
                        ball1.position = ball1.position - collision_normal * overlap
                        ball2.position = ball2.position + collision_normal * overlap

    def handle_boundary_collision(self, ball):
        # Bounce off screen boundaries
        if ball.position.x - ball.radius <= 0:
            ball.position.x = ball.radius
            ball.velocity.x = -ball.velocity.x * 0.8
        elif ball.position.x + ball.radius >= WIDTH:
            ball.position.x = WIDTH - ball.radius
            ball.velocity.x = -ball.velocity.x * 0.8

        if ball.position.y - ball.radius <= 0:
            ball.position.y = ball.radius
            ball.velocity.y = -ball.velocity.y * 0.8
        elif ball.position.y + ball.radius >= HEIGHT:
            ball.position.y = HEIGHT - ball.radius
            ball.velocity.y = -ball.velocity.y * 0.8

    def update(self):
        # Update hexagons
        for hexagon in self.hexagons:
            hexagon.update()

        # Update balls
        for ball in self.balls:
            ball.update()
            self.handle_boundary_collision(ball)

        # Handle collisions
        for ball in self.balls:
            for hexagon in self.hexagons:
                self.handle_wall_collision(ball, hexagon)

        self.handle_ball_collisions()

    def draw(self):
        screen.fill(BLACK)

        # Draw hexagons
        for hexagon in self.hexagons:
            hexagon.draw(screen)

        # Draw balls
        for ball in self.balls:
            ball.draw(screen)

        pygame.display.flip()

def main():
    simulation = Simulation()
    running = True
    last_time = time.time()

    while running:
        current_time = time.time()
        dt = current_time - last_time
        last_time = current_time

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r:
                    # Reset simulation
                    simulation = Simulation()

        simulation.update()
        simulation.draw()
        clock.tick(60)

    pygame.quit()

if __name__ == "__main__":
    main()
