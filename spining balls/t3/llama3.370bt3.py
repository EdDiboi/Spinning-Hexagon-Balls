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
CYAN = (0, 255, 255)

# Adjustable parameters
GRAVITY = 0.1
FRICTION = 0.98
ROTATION_SPEEDS = [0.01, 0.02, 0.03, 0.04, 0.05]
HEXAGON_SIZES = [200, 250, 300, 350, 400]

class Ball:
    def __init__(self, x, y, color, radius):
        self.x = x
        self.y = y
        self.color = color
        self.radius = radius
        self.vx = random.uniform(-2, 2)
        self.vy = random.uniform(-2, 2)

    def update(self):
        self.vx *= FRICTION
        self.vy *= FRICTION
        self.vy += GRAVITY
        self.x += self.vx
        self.y += self.vy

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
        Ball(WIDTH / 2, HEIGHT / 2, RED, 10),
        Ball(WIDTH / 2, HEIGHT / 2, GREEN, 10),
        Ball(WIDTH / 2, HEIGHT / 2, BLUE, 10),
        Ball(WIDTH / 2, HEIGHT / 2, YELLOW, 10),
        Ball(WIDTH / 2, HEIGHT / 2, CYAN, 10),
    ]

    hexagons = []
    for i in range(5):
        missing_wall = random.randint(0, 5)
        hexagon = Hexagon(WIDTH / 2, HEIGHT / 2, HEXAGON_SIZES[i], ROTATION_SPEEDS[i], missing_wall)
        hexagons.append(hexagon)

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
                    if is_collision(ball, p1, p2):
                        ball.vx = -ball.vx
                        ball.vy = -ball.vy

            # Collision with window edges
            if ball.x - ball.radius < 0 or ball.x + ball.radius > WIDTH:
                ball.vx = -ball.vx
            if ball.y - ball.radius < 0 or ball.y + ball.radius > HEIGHT:
                ball.vy = -ball.vy

            ball.draw(screen)

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()

def is_collision(ball, p1, p2):
    # Calculate distance from ball to line segment
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    length = math.hypot(dx, dy)
    if length == 0:
        return math.hypot(ball.x - p1[0], ball.y - p1[1]) < ball.radius
    t = ((ball.x - p1[0]) * dx + (ball.y - p1[1]) * dy) / (length * length)
    if t < 0:
        return math.hypot(ball.x - p1[0], ball.y - p1[1]) < ball.radius
    elif t > 1:
        return math.hypot(ball.x - p2[0], ball.y - p2[1]) < ball.radius
    else:
        nearest_x = p1[0] + t * dx
        nearest_y = p1[1] + t * dy
        return math.hypot(ball.x - nearest_x, ball.y - nearest_y) < ball.radius

if __name__ == "__main__":
    main()