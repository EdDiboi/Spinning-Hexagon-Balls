import pygame
import random
import math

# Window size
WIDTH, HEIGHT = 800, 600

# Colors
WHITE = (255, 255, 255)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)
PURPLE = (128, 0, 128)

# Adjustable parameters
GRAVITY = 0.1
FRICTION = 0.98
ROTATION_SPEEDS = [0.01, 0.02, 0.03, 0.04, 0.05]
HEXAGON_SIZES = [200, 250, 300, 350, 400]

class Ball:
    def __init__(self, x, y, radius, color, vx, vy):
        self.x = x
        self.y = y
        self.radius = radius
        self.color = color
        self.vx = vx
        self.vy = vy

    def update(self):
        self.vy += GRAVITY
        self.x += self.vx
        self.y += self.vy
        self.vx *= FRICTION
        self.vy *= FRICTION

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
            angle = self.angle + i * math.pi / 3
            px = self.x + math.cos(angle) * self.size
            py = self.y + math.sin(angle) * self.size
            points.append((px, py))
        pygame.draw.lines(screen, WHITE, True, points, 2)

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()

    balls = [
        Ball(WIDTH // 2, HEIGHT // 2, 10, RED, random.uniform(-2, 2), random.uniform(-2, 2)),
        Ball(WIDTH // 2, HEIGHT // 2, 10, GREEN, random.uniform(-2, 2), random.uniform(-2, 2)),
        Ball(WIDTH // 2, HEIGHT // 2, 10, BLUE, random.uniform(-2, 2), random.uniform(-2, 2)),
        Ball(WIDTH // 2, HEIGHT // 2, 10, YELLOW, random.uniform(-2, 2), random.uniform(-2, 2)),
        Ball(WIDTH // 2, HEIGHT // 2, 10, PURPLE, random.uniform(-2, 2), random.uniform(-2, 2)),
    ]

    hexagons = []
    for i in range(len(ROTATION_SPEEDS)):
        missing_wall = random.randint(0, 5)
        hexagons.append(Hexagon(WIDTH // 2, HEIGHT // 2, HEXAGON_SIZES[i], ROTATION_SPEEDS[i], missing_wall))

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

            # Collision with hexagon walls
            for hexagon in hexagons:
                points = []
                for i in range(6):
                    if i == hexagon.missing_wall:
                        continue
                    angle = hexagon.angle + i * math.pi / 3
                    px = hexagon.x + math.cos(angle) * hexagon.size
                    py = hexagon.y + math.sin(angle) * hexagon.size
                    points.append((px, py))
                for i in range(len(points)):
                    p1 = points[i]
                    p2 = points[(i + 1) % len(points)]
                    dx = p2[0] - p1[0]
                    dy = p2[1] - p1[1]
                    dist = math.hypot(dx, dy)
                    t = ((ball.x - p1[0]) * dx + (ball.y - p1[1]) * dy) / (dist ** 2)
                    if 0 <= t <= 1:
                        px = p1[0] + t * dx
                        py = p1[1] + t * dy
                        distance = math.hypot(ball.x - px, ball.y - py)
                        if distance < ball.radius:
                            # Collision detection
                            normal_x = (px - ball.x) / distance
                            normal_y = (py - ball.y) / distance
                            tangent_x = -normal_y
                            tangent_y = normal_x
                            v_normal = ball.vx * normal_x + ball.vy * normal_y
                            v_tangent = ball.vx * tangent_x + ball.vy * tangent_y
                            v_normal = -v_normal * 0.9  # Coefficient of restitution
                            ball.vx = v_normal * normal_x + v_tangent * tangent_x
                            ball.vy = v_normal * normal_y + v_tangent * tangent_y

            # Boundary collision
            if ball.x - ball.radius < 0 or ball.x + ball.radius > WIDTH:
                ball.vx = -ball.vx
            if ball.y - ball.radius < 0 or ball.y + ball.radius > HEIGHT:
                ball.vy = -ball.vy

            ball.draw(screen)

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()

if __name__ == "__main__":
    main()
