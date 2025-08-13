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
GRAVITY = 0.1  # Adjustable gravity strength

# Hexagon properties
HEXAGON_SIZES = [200, 150, 100, 50]  # Adjustable hexagon sizes
ROTATION_SPEEDS = [0.01, 0.02, 0.03, 0.04]  # Adjustable rotation speeds
FRICTION = 0.99  # Adjustable friction level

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
        self.vx *= FRICTION
        self.vy *= FRICTION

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

    def get_walls(self):
        walls = []
        for i in range(6):
            if i != self.missing_wall:
                angle = self.angle + i * math.pi / 3
                x1 = self.x + self.size * math.cos(angle)
                y1 = self.y + self.size * math.sin(angle)
                angle = self.angle + (i + 1) * math.pi / 3
                x2 = self.x + self.size * math.cos(angle)
                y2 = self.y + self.size * math.sin(angle)
                walls.append((x1, y1, x2, y2))
        return walls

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

        screen.fill(WHITE)

        for hexagon in hexagons:
            hexagon.update()
            walls = hexagon.get_walls()
            for wall in walls:
                pygame.draw.line(screen, (0, 0, 0), (wall[0], wall[1]), (wall[2], wall[3]), 2)

        for ball in balls:
            ball.update()
            pygame.draw.circle(screen, ball.color, (int(ball.x), int(ball.y)), BALL_RADIUS)

            for hexagon in hexagons:
                walls = hexagon.get_walls()
                for wall in walls:
                    x1, y1, x2, y2 = wall
                    distance = abs((x2 - x1) * (y1 - ball.y) - (x1 - ball.x) * (y2 - y1)) / math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
                    if distance < BALL_RADIUS:
                        normal_x = (y2 - y1) / math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
                        normal_y = -(x2 - x1) / math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
                        tangent_x = -normal_y
                        tangent_y = normal_x
                        v_normal = ball.vx * normal_x + ball.vy * normal_y
                        v_tangent = ball.vx * tangent_x + ball.vy * tangent_y
                        v_normal = -v_normal * 0.9  # Adjustable restitution coefficient
                        v_tangent *= FRICTION
                        ball.vx = v_normal * normal_x + v_tangent * tangent_x + hexagon.rotation_speed * (ball.y - hexagon.y) * normal_x
                        ball.vy = v_normal * normal_y + v_tangent * tangent_y - hexagon.rotation_speed * (ball.x - hexagon.x) * normal_x

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()

if __name__ == "__main__":
    main()
