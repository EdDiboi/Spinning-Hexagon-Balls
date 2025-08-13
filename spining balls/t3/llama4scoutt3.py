import pygame
import random
import math

# Window dimensions
WIDTH, HEIGHT = 800, 600

# Colors
WHITE = (255, 255, 255)

# Hexagon properties
HEXAGON_COLORS = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255)]

class Ball:
    def __init__(self, x, y, radius, color):
        self.x = x
        self.y = y
        self.radius = radius
        self.color = color
        self.velocity_x = random.uniform(-2, 2)
        self.velocity_y = random.uniform(-2, 2)

    def update(self, gravity_strength):
        self.velocity_y += gravity_strength / 60
        self.x += self.velocity_x
        self.y += self.velocity_y

        if self.x - self.radius < 0 or self.x + self.radius > WIDTH:
            self.velocity_x *= -1
        if self.y - self.radius < 0 or self.y + self.radius > HEIGHT:
            self.velocity_y *= -0.9  # friction

    def draw(self, screen):
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)

class Hexagon:
    def __init__(self, x, y, size, rotation_speed, missing_wall):
        self.x = x
        self.y = y
        self.size = size
        self.rotation_speed = rotation_speed
        self.missing_wall = missing_wall
        self.angle = 0

    def update(self):
        self.angle += self.rotation_speed

    def draw(self, screen):
        points = []
        for i in range(6):
            if i == self.missing_wall:
                continue
            angle = math.radians(60 * i + self.angle)
            px = self.x + math.cos(angle) * self.size
            py = self.y + math.sin(angle) * self.size
            points.append((px, py))
        pygame.draw.polygon(screen, WHITE, points)

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()

    gravity_strength = 0.1
    friction_level = 0.9
    rotation_speeds = [1, 2, 3, 4, 5]
    hexagon_sizes = [100, 80, 60, 40, 20]

    balls = [
        Ball(WIDTH // 2, HEIGHT // 2, 10, (255, 0, 0)),
        Ball(WIDTH // 2, HEIGHT // 2, 10, (0, 255, 0)),
        Ball(WIDTH // 2, HEIGHT // 2, 10, (0, 0, 255)),
        Ball(WIDTH // 2, HEIGHT // 2, 10, (255, 255, 0)),
        Ball(WIDTH // 2, HEIGHT // 2, 10, (255, 0, 255)),
    ]

    hexagons = []
    for i in range(len(rotation_speeds)):
        missing_wall = random.randint(0, 5)
        hexagons.append(
            Hexagon(
                WIDTH // 2,
                HEIGHT // 2,
                hexagon_sizes[i],
                rotation_speeds[i],
                missing_wall,
            )
        )

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        screen.fill((0, 0, 0))

        for hexagon in hexagons:
            hexagon.update()
            hexagon.draw(screen)

        for ball in balls:
            ball.update(gravity_strength)

            # Collision with hexagons
            for hexagon in hexagons:
                distance = math.hypot(ball.x - hexagon.x, ball.y - hexagon.y)
                if distance < hexagon.size + ball.radius:
                    # Calculate normal vector
                    normal_x = ball.x - hexagon.x
                    normal_y = ball.y - hexagon.y
                    normal_length = math.hypot(normal_x, normal_y)
                    normal_x /= normal_length
                    normal_y /= normal_length

                    # Calculate tangent vector
                    tangent_x = -normal_y
                    tangent_y = normal_x

                    # Project velocity onto tangent and normal vectors
                    v_normal = ball.velocity_x * normal_x + ball.velocity_y * normal_y
                    v_tangent = ball.velocity_x * tangent_x + ball.velocity_y * tangent_y

                    # Reflect velocity
                    v_normal *= -1

                    # Convert back to Cartesian coordinates
                    ball.velocity_x = v_normal * normal_x + v_tangent * tangent_x
                    ball.velocity_y = v_normal * normal_y + v_tangent * tangent_y

                    # Apply friction
                    ball.velocity_x *= friction_level
                    ball.velocity_y *= friction_level

            ball.draw(screen)

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()

if __name__ == "__main__":
    main()