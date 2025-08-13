import pygame
import random
import math

# Constants
WIDTH, HEIGHT = 800, 600
NUM_BALLS = 5
HEXAGON_COUNT = 5
GRAVITY = 0.1
FRICTION = 0.99
FPS = 60

# Colors
COLORS = [
    (255, 0, 0),   # Red
    (0, 255, 0),   # Green
    (0, 0, 255),   # Blue
    (255, 255, 0), # Yellow
    (255, 0, 255)  # Magenta
]

# Ball class
class Ball:
    def __init__(self, x, y, radius, color):
        self.x = x
        self.y = y
        self.radius = radius
        self.color = color
        self.vx = random.uniform(-2, 2)
        self.vy = random.uniform(-2, 2)

    def update(self):
        self.vy += GRAVITY
        self.x += self.vx
        self.y += self.vy
        self.vx *= FRICTION
        self.vy *= FRICTION

        # Bounce off walls
        if self.x - self.radius < 0 or self.x + self.radius > WIDTH:
            self.vx = -self.vx
        if self.y - self.radius < 0 or self.y + self.radius > HEIGHT:
            self.vy = -self.vy

    def draw(self, screen):
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)

# Hexagon class
class Hexagon:
    def __init__(self, x, y, size, rotation_speed):
        self.x = x
        self.y = y
        self.size = size
        self.rotation_speed = rotation_speed
        self.angle = 0
        self.missing_wall = random.randint(0, 5)

    def update(self):
        self.angle += self.rotation_speed

    def draw(self, screen):
        points = []
        for i in range(6):
            if i != self.missing_wall:
                angle = self.angle + (math.pi / 3) * i
                x = self.x + self.size * math.cos(angle)
                y = self.y + self.size * math.sin(angle)
                points.append((x, y))
        if points:
            pygame.draw.polygon(screen, (255, 255, 255), points, 2)

# Main function
def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Bouncing Balls in Rotating Hexagons")
    clock = pygame.time.Clock()

    # Create balls
    balls = [Ball(WIDTH // 2, HEIGHT // 2, 15, random.choice(COLORS)) for _ in range(NUM_BALLS)]
    
    # Create hexagons
    hexagons = [Hexagon(WIDTH // 2, HEIGHT // 2, 100 + i * 50, random.uniform(-0.01, 0.01)) for i in range(HEXAGON_COUNT)]

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        screen.fill((0, 0, 0))

        # Update and draw hexagons
        for hexagon in hexagons:
            hexagon.update()
            hexagon.draw(screen)

        # Update and draw balls
        for ball in balls:
            ball.update()
            ball.draw(screen)

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()

if __name__ == "__main__":
    main()