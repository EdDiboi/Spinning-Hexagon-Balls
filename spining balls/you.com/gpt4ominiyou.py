import pygame
import math
import random

# Pygame initialization
pygame.init()

# Constants
WIDTH, HEIGHT = 800, 600
FPS = 60

# Adjustable parameters
gravity_strength = 0.5
friction_level = 0.99
rotation_speeds = [0.5, 1, 1.5, 2, 2.5]  # Different speeds for each hexagon
hexagon_sizes = [100, 80, 60, 40]  # Sizes of the nested hexagons

# Colors
BALL_COLORS = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255)]

# Ball class
class Ball:
    def __init__(self, x, y, radius):
        self.x = x
        self.y = y
        self.radius = radius
        self.color = random.choice(BALL_COLORS)
        self.velocity = [random.uniform(-2, 2), random.uniform(-2, 2)]

    def move(self):
        # Apply gravity
        self.velocity[1] += gravity_strength
        self.x += self.velocity[0]
        self.y += self.velocity[1]

        # Apply friction
        self.velocity[0] *= friction_level
        self.velocity[1] *= friction_level

        # Boundary collision
        if self.x < self.radius or self.x > WIDTH - self.radius:
            self.velocity[0] *= -1
            self.x = max(self.radius, min(self.x, WIDTH - self.radius))
        if self.y < self.radius or self.y > HEIGHT - self.radius:
            self.velocity[1] *= -1
            self.y = max(self.radius, min(self.y, HEIGHT - self.radius))

# Hexagon class
class Hexagon:
    def __init__(self, x, y, radius, rotation_speed):
        self.x = x
        self.y = y
        self.radius = radius
        self.rotation_speed = rotation_speed
        self.angle = 0
        self.wall_missing = random.randint(0, 5)  # Random wall missing

    def rotate(self):
        self.angle += self.rotation_speed
        self.angle %= 360

    def draw(self, surface):
        points = []
        for i in range(6):
            if i != self.wall_missing:
                angle_rad = math.radians(self.angle + i * 60)
                x = self.x + self.radius * math.cos(angle_rad)
                y = self.y + self.radius * math.sin(angle_rad)
                points.append((x, y))
        pygame.draw.polygon(surface, (200, 200, 200), points)

# Main function
def main():
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Bouncing Balls in Rotating Hexagons")
    clock = pygame.time.Clock()

    # Create balls
    balls = [Ball(WIDTH // 2, HEIGHT // 2, 10) for _ in range(5)]

    # Create hexagons
    hexagons = [Hexagon(WIDTH // 2, HEIGHT // 2, size, speed) for size, speed in zip(hexagon_sizes, rotation_speeds)]

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        screen.fill((0, 0, 0))

        # Update and draw hexagons
        for hexagon in hexagons:
            hexagon.rotate()
            hexagon.draw(screen)

        # Update and draw balls
        for ball in balls:
            ball.move()
            pygame.draw.circle(screen, ball.color, (int(ball.x), int(ball.y)), ball.radius)

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()

if __name__ == "__main__":
    main()
