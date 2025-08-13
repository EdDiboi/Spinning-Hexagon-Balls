import pygame
import math
import random

# Window dimensions
WIDTH, HEIGHT = 800, 600

# Colors
WHITE = (255, 255, 255)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)
CYAN = (0, 255, 255)

# Ball properties
BALL_RADIUS = 10
GRAVITY = 0.1

# Hexagon properties
HEXAGON_SIZES = [200, 150, 100, 50]
ROTATION_SPEEDS = [0.01, 0.02, 0.03, 0.04]

class Ball:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.color = color
        self.vx = random.uniform(-2, 2)
        self.vy = random.uniform(-2, 2)

    def update(self):
        self.vy += GRAVITY
        self.x += self.vx
        self.y += self.vy

    def draw(self, screen):
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), BALL_RADIUS)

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
            if i == self.missing_wall and self.size != HEXAGON_SIZES[0]:
                continue
            angle = self.angle + i * math.pi / 3
            px = self.x + self.size * math.cos(angle)
            py = self.y + self.size * math.sin(angle)
            points.append((px, py))
        if len(points) > 1:
            pygame.draw.polygon(screen, WHITE, points, 2)

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()

    balls = [Ball(WIDTH // 2, HEIGHT // 2, color) for color in [RED, GREEN, BLUE, YELLOW, CYAN]]
    hexagons = [Hexagon(WIDTH // 2, HEIGHT // 2, size, rotation_speed) for size, rotation_speed in zip(HEXAGON_SIZES, ROTATION_SPEEDS)]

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
            ball.update()
            ball.draw(screen)

            # Collision with hexagons
            for hexagon in hexagons:
                distance = math.hypot(ball.x - hexagon.x, ball.y - hexagon.y)
                if distance < hexagon.size + BALL_RADIUS:
                    # Calculate normal vector
                    angle = math.atan2(ball.y - hexagon.y, ball.x - hexagon.x)
                    normal_x = math.cos(angle)
                    normal_y = math.sin(angle)

                    # Calculate tangent vector
                    tangent_x = -normal_y
                    tangent_y = normal_x

                    # Project velocity onto tangent and normal vectors
                    v_tangent = ball.vx * tangent_x + ball.vy * tangent_y
                    v_normal = ball.vx * normal_x + ball.vy * normal_y

                    # Update velocity after collision
                    v_normal = -v_normal * 0.9  # Friction and elasticity
                    ball.vx = v_tangent * tangent_x + v_normal * normal_x
                    ball.vy = v_tangent * tangent_y + v_normal * normal_y

                    # Move ball to the edge of the hexagon
                    ball.x = hexagon.x + (hexagon.size + BALL_RADIUS) * normal_x
                    ball.y = hexagon.y + (hexagon.size + BALL_RADIUS) * normal_y

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()

if __name__ == "__main__":
    main()